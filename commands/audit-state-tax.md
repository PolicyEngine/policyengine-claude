---
description: Audit a state income tax PR, or a state's current parameters, against the official tax form instructions (read-only, no code changes)
---

# Auditing state income tax: $ARGUMENTS

**Read-only.** This command compares the state income tax values the model uses with the state's official sources and reports the differences. It never edits repository files and never switches the branch of the current checkout.

**Scope: one tax year.** The audit answers whether the model is right for this state and this tax year. Its core findings are the ones the tax year's update must fix, and each is verified before it is reported:
- a value that is wrong for the tax year, whether the error is new or has been there for years;
- a change announced for the tax year that the model lacks, including a credit, deduction or subtraction that first applies in the tax year.

A gap that predates the tax year is an older gap: a rule the formula has never enforced, a provision that existed before the tax year and was never modeled, a missing entry for an earlier year. Audit agents report the older gaps they meet while checking values and do not search for more. The audit then verifies every one of them against the law (Phase 6b), so each reaches the report with a verdict. Confirmed older gaps go into the tax year's update PR, because every state gets one update PR and older fixes belong there too. An unverified gap never goes into a PR.

**Statute over form.** Where enacted law and a form, its instructions or an agency publication disagree, the law governs and the form fills gaps where the law is silent. The audit reports such a case as a source conflict, not as a mismatch, so the update can record it among the repository's source conflicts.

## Arguments

`$ARGUMENTS` contains:
- **Target** (required), one of:
  - **PR number**, e.g. `7130`: audit the PR's head commit. Add a state (`9894 ca`) when the PR changes several states, and a year (`9894 ca 2024`) when it changes several tax years.
  - **State and tax year** with no PR number, e.g. `or 2026`: audit the default branch. Use it to find what a new tax year changed before any PR exists.

  One run audits one state and one tax year.
- **PDF URL** (optional): the state's instruction booklet or tax guide. Without it, source agents find the official documents in Phase 2. Either way, a source agent looks for the forms and schedules that single credits and deductions have of their own, and audit agents look up further official sources themselves when a value needs one.
- **Options**:
  - `--full`: audit every implemented income tax parameter for the state, not only the PR's changes. A state target always audits in full.
  - `--local`: show findings locally and skip the GitHub comment. A state target is always local.
  - `--out DIR`: also copy the finished report to `DIR`. Without it the report sits in temporary storage.
  - `--keep` and `--reuse RUN_DIR`: share one snapshot and one model values file between runs. See "Auditing many states".

**Examples:**
```
/audit-state-tax 7130
/audit-state-tax 7130 --full
/audit-state-tax 7130 --local
/audit-state-tax 7130 https://oregon.gov/.../form-or-40-inst_2025.pdf
/audit-state-tax 9894 ca
/audit-state-tax or 2026 --out output/state-tax-2026
```

---

## Phase 0: Parse arguments and set up

```
Parse $ARGUMENTS:
- PR_NUMBER: the first integer, unless the arguments start with a state (may be empty)
- ST: a two-letter state abbreviation, lower case (required without a PR number)
- TAX_YEAR: a four-digit year after the state (required without a PR number)
- PDF_URL: first URL argument (may be empty)
- LOCAL_ONLY: true for --local or when there is no PR number
- FULL_AUDIT: true for --full or when there is no PR number
- OUT_DIR, KEEP, REUSE_DIR: from --out, --keep and --reuse
```

Run from a policyengine-us checkout. Each run gets a new directory, so re-runs and parallel runs never read each other's files:

```bash
set -eu
PREFIX=audit-or-2026        # PR target: audit-pr-7130, audit-pr-9894-ca, audit-pr-9894-ca-2024
BASE_REPO=PolicyEngine/policyengine-us
WORKTREE_ROOT=$(git rev-parse --show-toplevel)
test -d "$WORKTREE_ROOT/policyengine_us/parameters/gov/states" || { echo "not a policyengine-us checkout" >&2; exit 1; }
WORKTREE_ID=$(printf '%s' "$WORKTREE_ROOT" | git hash-object --stdin | cut -c1-12)
RUN_ROOT="/tmp/policyengine-command-runs/$WORKTREE_ID"
mkdir -p "$RUN_ROOT"
RUN_DIR=$(mktemp -d "$RUN_ROOT/$PREFIX.XXXXXX")
mkdir -p "$RUN_DIR/sources"
printf 'BASE_REPO=%q\nWORKTREE_ROOT=%q\nRUN_DIR=%q\nSTARTED=%q\n' "$BASE_REPO" "$WORKTREE_ROOT" "$RUN_DIR" "$(date +%s)" > "$RUN_DIR/run.env"
cat "$RUN_DIR/run.env"
```

If the session provides its own scratch directory, use it as the parent instead of `/tmp`. Everything this run creates goes in `RUN_DIR`.

Shell variables do not persist between tool calls. Start every later shell call with `set -eu` and `. <the run.env path printed above>`, and append each new value in the call that creates it, as the blocks below do. Give agents concrete paths, never variable names.

### Time budget

A run should finish within 50 minutes. Three waits set the pace, the source search, the audit agents and the older-gap checks, so each runs as several agents in parallel and every agent gets a time limit:

| Step | Minutes |
|---|---|
| Set up, snapshot and model values | 3 |
| Source search, up to three agents in parallel | 10 |
| Validate the booklet, split the files, write the brief | 3 |
| Audit agents, all in parallel | 12 |
| Reconcile and verify mismatches, while the older-gap agents run in parallel | 12 |
| Check the older-gap verdicts, write the report | 8 |

An agent that reaches its limit reports what it has and lists what is left. Send what is left to one follow-up agent only while the run is under 25 minutes old; after that it goes under "Not checked". Check the clock when each wait ends:

```bash
echo "elapsed: $(( ($(date +%s) - STARTED) / 60 )) minutes"
```

The limits come from a two-state pilot, where a single source agent took 15 minutes and an audit agent with 58 files took 18.

### Posting mode

- **State target or `--local`**: local only, no prompt.
- **PR target without `--local`**: use `AskUserQuestion`:
  ```
  Question: "Post audit findings to GitHub when complete?"
  Options:
    - "Yes, post to GitHub" (default)
    - "No, show locally only"
  ```
  If the session cannot ask, as in a background or scripted run, stay local.

---

## Phase 1: Capture the commit to audit

Agents must read the audited commit, not whatever branch happens to be checked out. The blocks take commit ids from `git ls-remote`, because parallel runs in one checkout share `FETCH_HEAD`.

**PR target:**
```bash
BASE_REPO_URL="https://github.com/$BASE_REPO"
PR_URL="$BASE_REPO_URL/pull/$PR_NUMBER"
gh pr view "$PR_URL" --json title,body,author,baseRefName,headRefName > "$RUN_DIR/pr.json"
BASE_BRANCH=$(gh pr view "$PR_URL" --json baseRefName --jq '.baseRefName')
BASE_SHA=$(git ls-remote "$BASE_REPO_URL" "refs/heads/$BASE_BRANCH" | cut -f1)
AUDIT_SHA=$(git ls-remote "$BASE_REPO_URL" "refs/pull/$PR_NUMBER/head" | cut -f1)
: "${BASE_SHA:?base branch not found}" "${AUDIT_SHA:?PR head not found}"
git -C "$WORKTREE_ROOT" fetch "$BASE_REPO_URL" "$BASE_BRANCH" "pull/$PR_NUMBER/head"
git -C "$WORKTREE_ROOT" cat-file -e "$BASE_SHA^{commit}"
git -C "$WORKTREE_ROOT" cat-file -e "$AUDIT_SHA^{commit}"
MERGE_BASE=$(git -C "$WORKTREE_ROOT" merge-base "$BASE_SHA" "$AUDIT_SHA")
git -C "$WORKTREE_ROOT" diff "$MERGE_BASE".."$AUDIT_SHA" > "$RUN_DIR/diff.txt"
printf 'BASE_REPO_URL=%q\nPR_URL=%q\nAUDIT_SHA=%q\n' "$BASE_REPO_URL" "$PR_URL" "$AUDIT_SHA" >> "$RUN_DIR/run.env"
```

**State target:**
```bash
BASE_REPO_URL="https://github.com/$BASE_REPO"
BASE_BRANCH=$(gh repo view "$BASE_REPO" --json defaultBranchRef --jq '.defaultBranchRef.name')
AUDIT_SHA=$(git ls-remote "$BASE_REPO_URL" "refs/heads/$BASE_BRANCH" | cut -f1)
: "${AUDIT_SHA:?default branch not found}"
git -C "$WORKTREE_ROOT" fetch "$BASE_REPO_URL" "$BASE_BRANCH"
git -C "$WORKTREE_ROOT" cat-file -e "$AUDIT_SHA^{commit}"
printf 'BASE_REPO_URL=%q\nAUDIT_SHA=%q\n' "$BASE_REPO_URL" "$AUDIT_SHA" >> "$RUN_DIR/run.env"
```

**Materialize the files** in a detached snapshot. This leaves the current checkout untouched:
```bash
SNAPSHOT="$RUN_DIR/snapshot"
git -C "$WORKTREE_ROOT" worktree add --detach "$SNAPSHOT" "$AUDIT_SHA"
printf 'SNAPSHOT=%q\n' "$SNAPSHOT" >> "$RUN_DIR/run.env"
```

With `--reuse RUN_DIR`, skip the state target block and the snapshot: set `SNAPSHOT` to that run's `snapshot` folder and `AUDIT_SHA` to `git -C "$SNAPSHOT" rev-parse HEAD`.

Every repository read in later phases uses `SNAPSHOT`.

For a PR target, identify from the diff:
- **State** (e.g., `or`, `md`). If the PR changes income tax files for several states and the arguments name none, list the states and ask which one to audit.
- **Tax year**: the year of the dated entries the PR adds or changes. If it changes several years and the arguments name none, audit the latest and list the others under "Not checked".
- **Files changed** for that state: parameter YAMLs, variable Python files, tests
- **Topics covered**: rates, deductions, credits, exemptions, etc.

```bash
# States whose income tax files the PR changes, with a file count each
grep -oE '^\+\+\+ b/policyengine_us/(parameters|variables)/gov/(states|local)/[a-z]{2}/' "$RUN_DIR/diff.txt" | grep -oE '[a-z]{2}/$' | sort | uniq -c || true
```

Append `ST` and `TAX_YEAR` to `run.env`. Stop if `SNAPSHOT` has no `policyengine_us/parameters/gov/states/{st}/tax/income` directory: the model has no income tax for that state.

### Find open PRs, issues and the state's update issue

Run these now, so the agents know which values are already in flight. If a query fails, say so in the report and go on:

```bash
# Open PRs, drafts included, that change this state's income tax parameters, variables or tests
gh pr list --repo "$BASE_REPO" --state open --limit 600 --json number,title,isDraft,author,files \
  --jq '.[] | select(any(.files[]; .path | test("(parameters|variables|tests/policy/baseline)/gov/(states|local)/'"$ST"'/.*tax/income"))) | "\(.number)\t\(if .isDraft then "draft" else "ready" end)\t\(.author.login)\t\(.title)\t\([.files[].path | select(test("/gov/(states|local)/'"$ST"'/"))] | join(" "))"' \
  > "$RUN_DIR/open-prs.tsv" || true
# Open issues whose title names the state and a tax term
gh issue list --repo "$BASE_REPO" --state open --search "{State name} in:title" --limit 200 --json number,title \
  --jq '.[] | select(.title | test("tax|deduct|credit|subtract|exempt|bracket|rate"; "i")) | "\(.number)\t\(.title)"' > "$RUN_DIR/open-issues.tsv" || true
# The issue that tracks this state's update for the tax year
gh issue list --repo "$BASE_REPO" --state all --search "\"Update {State name}\" $TAX_YEAR in:title" --limit 20 --json number,title,state \
  --jq '.[] | select(.title | test("^Update {State name} .*'"$TAX_YEAR"'")) | "\(.number)\t\(.state)\t\(.title)"'
```

`gh` lists only the first 100 files of each PR, so a PR that changes more can slip through the first filter. Append the update issue's number to `run.env` as `STATE_ISSUE`, or leave it empty when there is none. The report names it, and the update PR links it.

---

## Phase 2: Find and prepare the sources

The audit finds its own official sources. A PDF URL from the user names the main booklet. It does not limit what agents may look up.

**If the user provided a PDF URL**, download it in Step 3, and skip the leads in Step 1 and the first source agent in Step 2. The law agent and the forms agent still run, because the URL names the booklet and not the laws and forms beside it. Without the law agent, every audit agent fetches the same session law on its own.

### Step 1: Collect leads and the form list from the repo

```bash
# PR target: links in the PR description
gh pr view "$PR_URL" --json body --jq '.body' | grep -oE 'https?://[^ )]+' || true

# Either target: documents the state's parameters cite for this tax year or the one before
grep -rhE -A1 "title:.*($TAX_YEAR|$((TAX_YEAR - 1)))" "$SNAPSHOT/policyengine_us/parameters/gov/states/$ST/tax/income" \
  | grep -oE 'https?://[^ "#]+' | sort | uniq -c | sort -rn | head -15 || true
```

The parameters usually cite last year's booklet, and its URL pattern often gives this year's. A URL whose path contains `current` serves whichever year is current, so its year must be confirmed on page 1. A link on a non-official host only names a document. Pass the links to the source agents as leads.

**The form list.** A credit, deduction or subtraction often has a form or schedule of its own, and that form's instructions hold amounts the main booklet leaves out. This command calls such a document a **program form**. The leads above keep only the most-cited links, so a form that one credit cites can drop out of them. List every document the state's files cite:

```bash
python3 -I - "$SNAPSHOT/policyengine_us" "$ST" > "$RUN_DIR/cited.tsv" <<'EOF'
import re
import sys
from pathlib import Path

root, st = Path(sys.argv[1]), sys.argv[2]
URL = re.compile(r"https?://[^\s\"'<>)]+")
TITLE = re.compile(r"title:\s*(.+)")
YEAR = re.compile(r"(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])")
documents = {}
for kind in ("parameters", "variables"):
    gov = root / kind / "gov"
    for folder in (gov / "states" / st / "tax" / "income", gov / "local" / st):
        for path in sorted(folder.rglob("*")):
            place = path.relative_to(gov).parent.parts
            if path.suffix not in (".yaml", ".py") or "income" not in place:
                continue
            # The program is the folder under tax/income, two levels deep at most
            program = list(place[place.index("income") + 1 :][:2])
            if place[0] == "local":
                program.insert(0, place[2])
            program = "/".join(program) or "top level"
            lines = path.read_text().splitlines()
            for number, line in enumerate(lines):
                # A reference's title is on the line before its link, or on the line after
                before = lines[number - 1] if number else ""
                after = lines[number + 1] if number + 1 < len(lines) else ""
                near = (after, before) if line.lstrip().startswith("- ") else (before, after)
                titles = [found.group(1).strip() for found in map(TITLE.search, near) if found]
                title = titles[0] if titles else ""
                for link in URL.findall(line):
                    link = link.split("#")[0].rstrip(".,;")
                    years = YEAR.findall(link + " " + title)
                    year = max(years) if years else "-"
                    # Editions of one document differ only in the year, so they share a key
                    key = YEAR.sub("YYYY", link.lower())
                    new = {"files": set(), "programs": set(), "year": "", "link": link, "title": title}
                    document = documents.setdefault(key, new)
                    document["files"].add(path)
                    document["programs"].add(program)
                    if year > document["year"]:
                        document.update(year=year, link=link, title=title or document["title"])
print("files", "latest", "programs", "link", "title", sep="\t")
for key in sorted(documents):
    document = documents[key]
    programs = sorted(document["programs"])
    more = f" and {len(programs) - 4} more" if len(programs) > 4 else ""
    shown = ", ".join(programs[:4]) + more
    print(len(document["files"]), document["year"], shown, document["link"], document["title"], sep="\t")
EOF
cat "$RUN_DIR/cited.tsv"
```

Each line is one document: the number of files that cite it, the latest edition they cite, the programs that cite it (the folders under `tax/income`), its link and a title. Editions that differ only in the year share a line. A form that the files cite under several addresses still has several lines.

From these lines write the form list to `$RUN_DIR/forms.txt`, one line per program form: its name or number, the programs it serves and the latest link cited. Merge the lines of one form, and keep a form's instructions, tables and worksheets together under the form. Leave out:

- the main resident booklet and any guide to the whole return, which the first source agent finds;
- statutes, session laws and rules, which the law agent finds;
- the documents the source rules exclude, such as withholding tables and nonresident booklets.

When the audit covers only a PR's changes, keep the forms cited under the folders the PR changes. An empty list is a valid result: the forms agent then starts from the agency's forms page.

**The law list.** Write the statute, session law and rule lines of `cited.tsv` to `$RUN_DIR/laws.txt`. The law agent fetches each section listed there, and the audit brief names sections from this list, not from memory: a section number recalled from memory can name the wrong provision.

### Source rules

Paste this block into every agent prompt, filled in:

```
SOURCE RULES
A {year} value may rest on these, best first. Name the type you used.
1. The final {year} resident instructions and rate schedules, and the final {year}
   instructions of a form or schedule that a credit, deduction or subtraction has of its
   own.
2. The agency's {year} inflation-adjustment or rate notice, or the {year} estimated tax
   instructions. A notice that sets {year} rates counts even when it also covers
   withholding.
3. Enacted law: a session law with its chapter or act number and effective date, or the
   codified statute. A bill that has not been enacted is not a source. An indexed amount
   printed in a statute is the base amount, not the {year} value. A rate that depends on
   a revenue trigger needs the agency's announcement of the outcome. A program whose
   terms come from an annual appropriations or budget act takes them from the latest
   enacted act.
4. Draft {year} instructions: provisional.
Never the basis of a match or a mismatch: withholding tables or formulas, employer
guides, nonresident or part-year booklets, tax table cells and any {year-1} document.
Statute over form: the ranking says which document can state a {year} value. When
enacted law and a form, its instructions or an agency publication disagree about a
rule or an amount, the law governs and the form fills gaps where the law is silent.
Report the law's reading as the expected value and the case as a SOURCE CONFLICT, with
both readings. An indexed amount the agency computes from a statutory base is not a
conflict. An agency rule or regulation that contradicts the statute is also a SOURCE
CONFLICT, but the project lead rules on it, so do not pick a side.
Hosts that count: the agency that administers the income tax, the legislature, the code
publisher the legislature links to, and a web.archive.org capture of one of those pages.
Any other site, including free legal copies and tax-preparation, news and think-tank
pages, only names a document to fetch from an official host.
Downloads: save to {RUN_DIR}/sources/{tag}-{short-name}.pdf (or .html) under a .part
name first, run `file` on it, then rename it. An access challenge or bot-check page is
not a source. If a site refuses automated downloads, try one other route (a browser
user agent, the agency's alternate host, an archived copy), then report the document as
not obtained.
Open each document and confirm the state, the tax year and the document type before you
rely on it. Cite a PDF by its PDF page number, not the number printed on the page. Cite
an HTML page by section and quote the sentence that states the value.
```

### Step 2: Spawn the source agents

Spawn up to three `general-purpose` agents in one message to find and download the official sources. The first takes the agency's documents for the whole return (items 1, 2, 3 and 5 of the list below, tag "src"). The second takes enacted law (items 4 and 7, tag "law"). The third takes the program forms (item 6, tag "frm"). Leave the third out only when no file in scope belongs to a credit, deduction, subtraction, addition or exemption, as in a PR that changes the rates alone. Give each only its own items. Do Phase 3's repo steps (the file list and the model values) while they run.

```
You are finding the official sources for an audit of {State}'s {year} income tax
values.

TASK: Find, download and describe the sources. Do NOT edit repository files, and do NOT
run tests, the model or any code that imports policyengine.

LEADS: {links from Step 1, or "none"}

FIND, in this order
1. The resident income tax instruction booklet for tax year {year}: the instructions,
   not only the blank form. Start from the revenue agency's forms page. Save it as
   {RUN_DIR}/sources/source.pdf.
2. Documents the whole return relies on: rate schedules and a comprehensive tax guide
   (e.g., Oregon's OR-17).
3. The agency's own account of {year} changes: a "what's new" page, an
   inflation-adjustment notice, a rate announcement, the {year} estimated tax
   instructions.
4. Session laws enacted since the {year-1} booklet that change {year} income tax.
5. If no final {year} booklet is published: the latest draft, saved as source.pdf, and
   the final {year-1} booklet, saved as {RUN_DIR}/sources/prior-year.pdf.
6. The program forms: the forms, schedules, worksheets and publications that a credit,
   deduction, subtraction, addition or exemption has of its own. {RUN_DIR}/forms.txt
   lists the ones the model's files cite, each with the latest edition cited. Find the
   {year} edition of every entry, with its instructions. The instructions and their
   tables carry the amounts, so a blank form alone is not enough. Do the list first.
   Then compare the individual income tax section of the agency's {year} forms page
   with the model's programs, which are the folders under
   {SNAPSHOT}/policyengine_us/parameters/gov/states/{st}/tax/income, and get the {year}
   form of any program that has one and is missing from the list.
   {Only for a PR's changes: "Only these folders are in scope: ..."}
7. The law the model's files cite: every statute section, session law and rule in
   {RUN_DIR}/laws.txt, in its current text and, where the host keeps one, the edition
   for {year}. For a program whose terms come from an annual appropriations or budget
   act, search the latest enacted act for the program's name and save that section.
   When you save a whole code title or chapter in one file, say so and give the
   command that finds a section in it (for example `grep -n "IC 6-3-2-9 "`), so no
   agent reports that section as not obtained.

{SOURCE RULES block, with this agent's tag}

Read PDF pages directly with the Read tool and its `pages` argument, at most 20 pages
per call. Judge final or draft from page 1 of the PDF itself, because a draft watermark
is often missing from extracted text. Look for the watermark, a "do not file" notice or
advance-proof wording, and give the revision date.

TIME: run `date` when you start. You have 10 minutes. Report by then even if the list is
incomplete, and name what you did not get to.

REPORT, as text in your final message
- {Only with item 1:} SOURCE_STATUS: FINAL, DRAFT or NONE for the {year} booklet.
- For each source: title, type (from the SOURCE RULES list), URL, host, local path, page
  count, tax year, final or draft with revision date, and what it covers.
- INDEX: one line per downloaded document: URL | local path | type | FINAL or DRAFT.
- {Only with item 6:} FORMS: one line per entry of the form list and per form you
  added: name | program | FINAL, DRAFT, NOT PUBLISHED or NOT OBTAINED | the {year} URL,
  or the URL you tried | local path | revision date. NOT PUBLISHED means the agency has
  posted no {year} edition: give the date you looked and the latest edition that
  exists. If the agency no longer issues a form, say so and name the document that now
  carries its content.
- The agency's forms page URL.
- Documents you looked for and could not find or obtain, with what you tried.
- Anything the audit must settle first: sources that disagree, a document that
  supersedes another, a change whose first tax year is unclear.
```

### Step 3: Validate the main booklet

Check the booklet yourself, even when a source agent described it. Run the `curl` line only for a URL the user supplied:

```bash
curl -L --fail --connect-timeout 10 --max-time 120 -o "$RUN_DIR/sources/source.pdf.part" "$PDF_URL" && mv "$RUN_DIR/sources/source.pdf.part" "$RUN_DIR/sources/source.pdf"
file -b "$RUN_DIR/sources/source.pdf"                  # must say "PDF document"
pdfinfo "$RUN_DIR/sources/source.pdf" | grep Pages
```

Read page 1 of the PDF itself and confirm all four:
- **Real PDF.** An HTML access challenge or bot check saved under a `.pdf` name is not a source.
- **Right state and tax year.**
- **Instructions, not just a blank form.**
- **Final or draft.** A draft watermark, a "do not file" notice or advance-proof wording makes it a draft. Note the revision date.

If the booklet fails a check, send that source agent back once for another candidate. For a URL the user supplied, ask the user.

Some states publish the booklet as a web page (California's Form 540 booklet, for example). Prefer the PDF edition when there is one. If there is none, save the page as `source.html`: the PDF checks, the extract and the page offset do not apply, and agents search it with `grep` and cite sections.

### Step 4: Record the source status

Final instructions appear late in the tax year or early in the next, so a missing booklet is normal for a new tax year. Record `SOURCE_STATUS`:

- **FINAL**: the audit runs on the final booklet. A final booklet that the agency has so far posted only for software developers counts. Say so in the report, use the public URL in fixes once it exists, and re-run when the public copy appears, because agencies revise booklets after release.
- **DRAFT**: the draft is `source.pdf` and every finding from it is provisional. A draft figure that equals the prior-year figure for an indexed amount is a placeholder until another source for the tax year confirms it.
- **NONE**: there is no `source.pdf`. Give each audit agent the tax year's documents for its topic in place of the booklet and page range.

With DRAFT or NONE, agents also get the prior-year booklet. It shows where each value is published. It is never evidence for the tax year: a model value that only a prior-year document supports is reported as NOT CONFIRMED FOR {year}, neither a match nor a mismatch.

**Record where each source came from.** Write the source agents' INDEX lines to `$RUN_DIR/sources/index.tsv`, tab-separated under a header line with the columns `url`, `path`, `type` and `status`, and add the booklet. Phase 7 uses it to match the model's references to the run's files.

**Each program form gets a status of its own.** Copy the status from the forms agent's FORMS lines into `$RUN_DIR/forms.txt`, add the forms the agent found beyond the list, and check that every line has one of FINAL, DRAFT, NOT PUBLISHED or NOT OBTAINED. A form the agent did not reach goes to the audit agent for its program as a document to find first. A form with no final {year} edition does not stop the audit. A value that only its earlier edition supports is NOT CONFIRMED FOR {year}, unless another {year} source settles it, such as the law or an agency notice. The report names each such form, so the state can be re-run when the form comes out.

### Step 5: Extract searchable text

Extract every PDF source, changing the file names to match:

```bash
pdftotext -layout "$RUN_DIR/sources/source.pdf" "$RUN_DIR/sources/source.txt"
```

`pdftotext` writes one form feed per page, so page N of the extract is page N of the PDF:

```bash
# Which PDF pages mention a phrase. The space in "$ 0" keeps Claude Code from
# reading it as the command's first argument.
awk -v RS='\f' 'tolower($ 0) ~ /standard[[:space:]]+deduction/ {print "page " NR}' "$RUN_DIR/sources/source.txt"
# The text of PDF page 17
awk -v RS='\f' -v p=17 'NR==p' "$RUN_DIR/sources/source.txt"
```

**Do not render the PDF to images.** Agents read pages straight from the PDF with the Read tool's `pages` argument (at most 20 pages per call), which shows each page as laid out, tables and footnotes included. The extract is for searching and for cross-checking a value. If it comes out empty or garbled the PDF is a scan: direct reading still works, and only text search is lost.

**Determine the page offset**: the number of preliminary pages (cover, contents, introduction) before printed page 1. Agents need it to follow "see page 12" to the right PDF page. Every citation uses the PDF page number (`#page=XX`), not the printed one.

---

## Phase 3: Map files, model values and pages

### List the repo files to audit

**If `FULL_AUDIT`**: everything for this state under `SNAPSHOT`, including local income taxes:
```bash
cd "$SNAPSHOT"
find policyengine_us/parameters/gov/states/$ST/tax/income policyengine_us/variables/gov/states/$ST/tax/income \
     policyengine_us/parameters/gov/local/$ST policyengine_us/variables/gov/local/$ST \
     -type f \( -name '*.yaml' -o -name '*.py' \) ! -name '*withheld_income_tax.py' 2>/dev/null \
  | grep -E 'gov/states/|/tax/income/' | sort > "$RUN_DIR/files.txt" || true
wc -l < "$RUN_DIR/files.txt"
```

**Otherwise**: write only this state's files from the PR diff to `files.txt`.

The list leaves out `{st}_withheld_income_tax.py`, which models withholding, not the return, and local payroll taxes such as transit district taxes. Audit a local income tax only when this run's sources cover it: New York's booklet covers New York City and Yonkers, and Maryland's covers county rates. A local tax with its own forms goes under "Not checked".

### Resolve the values the model uses

Have the model print the value it uses for the tax year for every parameter. This settles uprating, carried-forward entries and bracket scales exactly, so nobody computes them by hand:

```bash
VALUES="$RUN_DIR/values.tsv"
uv run --directory "$SNAPSHOT" --isolated --frozen --no-dev python -I - "$TAX_YEAR" "$SNAPSHOT" > "$VALUES.part" <<'EOF'
import os
import sys

import policyengine_us
from policyengine_core.parameters import Parameter
from policyengine_us import CountryTaxBenefitSystem

year, snapshot = int(sys.argv[1]), os.path.realpath(sys.argv[2])
loaded = os.path.realpath(policyengine_us.__file__)
if not loaded.startswith(snapshot + os.sep):
    sys.exit(f"policyengine_us loaded from {loaded}, not from the snapshot")
this_year, last_year = f"{year}-01-01", f"{year - 1}-01-01"
print("parameter", f"value_{year}", f"value_{year - 1}", "uprated", sep="\t")
for parameter in CountryTaxBenefitSystem().parameters.get_descendants():
    if isinstance(parameter, Parameter):
        uprated = "uprated" if "uprating" in parameter.metadata else "-"
        print(parameter.name, parameter(this_year), parameter(last_year), uprated, sep="\t")
EOF
mv "$VALUES.part" "$VALUES"
printf 'VALUES=%q\n' "$VALUES" >> "$RUN_DIR/run.env"
# This state's rows
grep -c -E "^gov\.(states\.$ST\.tax\.income|local\.$ST\.[a-z_]+\.tax\.income)\." "$VALUES"
```

Each row gives a parameter, its value for the tax year, its value for the year before and whether it is uprated. The file covers the whole model (about 130,000 rows), so search it with `grep` and never read it whole. `--isolated` builds a throwaway environment that matches the snapshot's lock file and leaves the snapshot clean.

`--directory` and `-I` make Python import the snapshot's code. Without them, `python -` puts the current directory first on its import path, so a run started in the working checkout loads that checkout's `policyengine_us`, on whatever branch it is, and the values come from the wrong commit without any error. The script stops if the package was loaded from anywhere else. The run takes about half a minute once the dependencies are cached and loads the whole model, so run one at a time. With `--reuse RUN_DIR`, skip the run, point `VALUES` at that run's `values.tsv` and check that its header names this tax year.

If the environment cannot be built, say so in the report and have agents work the values out from the YAML instead: the latest entry dated on or before `{year}-01-01`, uprated by the index and rounding in `metadata.uprating`.

### Collect the register entries and the reforms

The repository records each disagreement between a statute and a form in a source-conflict register: the backlog `source_conflicts/candidates.yaml` and the pinned copy of the shared register beside it. Collect this state's entries, so agents check them against the {year} sources and do not report a ruling the model already follows as an error. Collect too the contributed reforms that redefine a variable in scope: a fix to the baseline formula does not reach a reform's copy of it.

```bash
python3 -I - "$SNAPSHOT" "$ST" "$RUN_DIR" <<'EOF'
import re
import sys
from pathlib import Path

snapshot, st, run = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
entries = []
for path in sorted((snapshot / "source_conflicts").glob("*.yaml")):
    # Each entry starts at "- id: ..." in column 0 and runs to the next one. The
    # backlog's ids carry the state (us-ny:...); the register's ids are short, with
    # the state on a jurisdiction line, and markers cite them as us-ny:{id}.
    for block in re.split(r"(?m)^(?=- id: )", path.read_text()):
        registered = re.search(rf"(?m)^  jurisdiction: us-{st}\s*$", block)
        if block.startswith(f"- id: us-{st}:") or registered:
            entries.append(f"# {path.name}\n{block.rstrip()}\n")
(run / "register.txt").write_text("\n".join(entries))
names = {Path(line).stem for line in (run / "files.txt").read_text().split() if line.endswith(".py")}
reforms = []
for path in sorted((snapshot / "policyengine_us" / "reforms").rglob("*.py")):
    for name in re.findall(r"(?m)^\s*class (\w+)\(Variable\)", path.read_text()):
        if name in names:
            reforms.append(f"{name}\t{path.relative_to(snapshot)}")
(run / "reforms.tsv").write_text("".join(line + "\n" for line in reforms))
print(len(entries), "register entries;", len(reforms), "reform classes redefine a variable in scope")
EOF
```

A snapshot with no `source_conflicts` folder gives an empty `register.txt`. Say so in the report rather than skipping the check.

### Map topics to source pages

Use the extracts and the contents pages to find the major sections. Map each topic to its source document and PDF pages:

| Topic | Example page range | What to look for |
|-------|-------------------|------------------|
| Changes for {year} | pp. 3-4 | "What's new", agency notices, enacted session laws |
| Standard deduction | pp. 15-17 | Filing status amounts, aged/blind additions |
| Tax rates & brackets | pp. 17-18, 30-32 | Rate schedules, tax computation charts |
| Credits (CTC, EITC, etc.) | pp. 19-25 | Credit amounts, match rates, AGI limits |
| Subtractions | pp. 8-14 | Federal tax caps, pension exclusions |
| Exemptions | pp. 6-8 | Personal/dependent amounts |

Add each program form in `forms.txt` to the topic whose files cite it. The agent for that topic checks the program against the form's {year} instructions, not only against the booklet's summary of the form.

### Split into agent topics

Split the work by **tax topic**, never by page count, and assign every line of `files.txt` to exactly one agent. Typical split:

| Agent | Topic | Repo files | PDF pages |
|-------|-------|-----------|-----------|
| 1 | Deductions & subtractions, plus changes for {year} | `deductions/`, `subtractions/` | {pages} |
| 2 | Tax rates & brackets | `rates/` | {pages} |
| 3 | Credits | `credits/` | {pages} |

A PR that touches one topic needs one agent. Keep each agent to about 20 parameter files and 40 files in all, and split a topic in two when it has more: in the pilot, agents under 40 files took about 10 minutes and one with 58 took 18. Listing the changes for the tax year adds about four minutes, so give that step to the agent with the fewest files, or to an agent of its own when every agent is near the limit.

Write each agent's files to `$RUN_DIR/files-{tag}.txt`, and the files no agent will audit (a local tax with its own forms) to `$RUN_DIR/files-notchecked.txt`. Then check that the lists together equal `files.txt`:

```bash
cat "$RUN_DIR"/files-*.txt | sort | diff - "$RUN_DIR/files.txt" && echo "every file assigned once"
```

---

## Phase 4: Spawn audit agents

Spawn all audit agents in one message so they run in parallel, in the background where the tool offers it, with `subagent_type: general-purpose`.

### Audit agent prompt template

Fill in every path and placeholder. Agents cannot see this command or the run's variables.

With three or more agents, write everything except the topic, file and program form lines to `$RUN_DIR/audit-brief.md` once, and give each agent that path with its own topic, files, pages, program forms and tag. All agents then work from identical instructions, and the long text is written once.

```
You are auditing {State}'s {year} income tax values in the PolicyEngine US model against
official sources.

TASK: Report only. Read files and download sources. Do NOT edit repository files, and do
NOT run tests, the model or any code that imports policyengine.

{Only if the session lists a policyengine-model-development skill:} Load that skill
with the Skill tool before you read repository files, and name it on the first line of
your report.

SOURCES
- {year} booklet: {RUN_DIR}/sources/source.pdf, {title}, {N} pages, {FINAL or DRAFT}.
  Printed page n is PDF page n + {offset}. Its text extract is
  {RUN_DIR}/sources/source.txt, with one form feed per PDF page.
  {If SOURCE_STATUS is NONE: "There is no {year} booklet yet. Your {year} documents
  are: ..."}
- {Only with DRAFT or NONE:} {year-1} booklet: {RUN_DIR}/sources/prior-year.pdf. It
  shows where values are published. It is never evidence for {year}.
- Other {year} sources found so far: {title, type, URL and local path of each, or "none"}
- Program forms for your topic, which are the forms and schedules that single credits
  or deductions have of their own: {name, status, URL and local path of each, or
  "none"}. A form's {year} instructions are the source for the amounts the form
  carries. For a form marked NOT PUBLISHED or NOT OBTAINED, look for another {year}
  source for its values (the law, an agency notice). Its earlier edition only shows
  where they are published.
- Law: {title, local path and, for a whole code title, the command that finds a
  section in it, for each statute and session law the law agent saved}. Search these
  files before you fetch a section or call it not obtained.
- Model values: {VALUES}. One row per parameter: the value the model uses for {year},
  its value for {year-1}, and whether it is uprated. It covers the whole model, so
  search it with grep by parameter path and never read it whole. Your rows start with
  {parameter path prefixes}.
- Source-conflict register entries for this state: {RUN_DIR}/register.txt. A formula
  or value that follows a ruling recorded there is not an issue. Say whether your
  {year} sources still show the conflict, and whether an entry's years need extending.
- Open PRs that change this state's files: {RUN_DIR}/open-prs.tsv. Name the PR beside
  any finding or older gap whose files it changes.
- Repository snapshot (read-only): {SNAPSHOT}

Read PDF pages directly with the Read tool and its `pages` argument, at most 20 pages
per call. Do not render pages to images. Use an extract to find a phrase or cross-check
a number, then read the page itself before you report a value.

TIME: run `date` when you start. You have 12 minutes. If you run short, finish the
value list for the files you have read and name the rest on the COVERED line.

YOUR TOPIC: {topic}. In the booklet it starts at PDF pages {X}-{Y}.
YOUR FILES, each of which must appear in your value list, variable files included: listed
one per line, relative to the snapshot, in {RUN_DIR}/files-{tag}.txt

STEPS
1. Read your pages, then your parameter and variable files.

2. Take the value the model uses for {year} from the model values file, never from your
   own arithmetic. Then look at the parameter's YAML and note which case applies:
   - DATED: the YAML has its own entry for {year}
   - CARRIED: it has none, and the model reuses or uprates an earlier entry
   A value hard-coded in a variable's formula is not in that file: read it in the
   Python. A parameter that holds no published figure, such as a list of variable names
   or an on/off switch, is STRUCTURAL.

3. Compare with the sources:
   - rates, thresholds, amounts and brackets, in every filing status column
   - brackets and rates against the rate schedule or the statute, never against tax
     table cells. A worksheet constant ("subtract $X") is not a value to report: check
     only that it follows from the brackets.
   - when filers below an income level must use a tax table, check one table row in
     each bracket against the statute's rates. A difference over 50 cents is a SOURCE
     CONFLICT: the statute governs, and the table is the form's reading.
   - rules the formula must enforce (phase-outs, caps, age or income limits): check
     each rule that changes or first applies in {year}. For an older rule, note a gap
     only if you meet it while checking a value, and do not review formulas to find
     older gaps. Check register.txt first.
   - an amount a formula takes from a federal variable or from a parameter outside this
     state's folder (the federal standard deduction, the federal medical expense floor,
     EITC, CDCC): give it its own value-list line, with the model's {year} value and the
     state's own rule for it. Compare it with the amount the state document prints, and
     check the state's conformity date and any "regardless of the federal" wording
     before calling a difference a mismatch.
   - where the law and a form disagree, report a SOURCE CONFLICT (see the SOURCE
     RULES), also when the model has neither reading because it does not have the
     provision.

4. Find the official source yourself for anything these documents do not settle: a value
   the booklet omits, shows only as a worksheet result or defers to another form or
   publication, and a change that needs the session law or statute. Follow a "see page
   XX" by reading that page, even outside your range. Follow the SOURCE RULES. Stay
   within your topic.

5. {Only for the agent assigned changes for {year}:} List every {year} change in the
   booklet's "What's new", the agency's {year} notices and the enacted session laws
   among the sources, including every credit, deduction or subtraction that first
   applies in {year}. For this step search the whole state folder under the snapshot.
   For each change say one of:
   - REFLECTS, with the parameter path
   - REFLECTED AS INPUT: the change enters the return through a line the model takes
     as a user input (an "other additions" or "other subtractions" total), so there is
     no formula to update. Name the input. Then check whether another computation
     treats the change separately: the alternative minimum tax, a credit's income
     definition, a worksheet that adds it back. If one does and the model cannot do it
     with that input, the change MISSES there.
   - MISSES: the model has the provision but not the change, or the provision is new
     for {year} and the model does not have it yet. Say which, and for a new provision
     give the form line or schedule code where it enters the return.
   - NOT MODELED: the change is to a provision that existed before {year} and that
     the model has never had
   A change that restates a rule, such as a new subdivision that spells out what an
   older cross-reference already required, may expose an older error: check the
   {year-1} form for the same rule, and say so when the model was already wrong.

{SOURCE RULES block, with a tag unique to this agent, e.g. "a2"}

REPORT: write the value list to a file, and the rest as text in your final message.
a. VALUE LIST: write it to {RUN_DIR}/values-{tag}.tsv, tab-separated, one line per
   value in your files, under this header line:
   file	parameter_and_key	dated_or_carried	model_value	source_value	source_url_with_page	status
   Give the file as its path after `tax/income/`, the key as the filing status or
   bracket, and the source as the document's URL with `#page=N` (or the section for an
   HTML page), so the update PR can cite it without another search. In your message,
   give only the counts by status and the lines that are not MATCH. Status is one of:
   - MATCH
   - MISMATCH: the source states another value. A rule the formula does not enforce
     is a formula issue under c, not a MISMATCH line.
   - SOURCE CONFLICT: the law and a form disagree. Put the law's value in the
     source_value column and the form's value in your message.
   - NOT CONFIRMED FOR {year}: only a {year-1} document supports the value
   - NOT IN {year} FORM: the final {year} form no longer carries a provision the model
     still applies. Cite the sunset or repeal. Use it only when the booklet is FINAL.
   - NOT USED IN {year}: the {year} formula does not read this parameter (a superseded
     table, an expired provision). Cite the switch or date that turns it off, and do
     not check its values.
   - STRUCTURAL
   - UNRESOLVED
   End the value list with `COVERED: {n} of {m} files` and name any file you left out.
b. For each MISMATCH: the table row and column or worksheet line where you read the
   source value.
c. FORMULA ISSUES: a rule in the source that the formula does not enforce. Tag each
   one NEW FOR {year} only if a source says the rule first applies in {year} (the
   "What's new" section, a session law's effective date, wording such as "beginning
   with tax year {year}"). Tag every other one PRE-EXISTING, with its first year when
   the source gives it. Report the pre-existing ones you meet while checking your
   values, one line each, and do not search for more. For each issue also give:
   - NEEDS INPUT when the model has no variable for a fact the rule turns on (weeks of
     pay, whether separate filers lived apart, a child's grade), and name the fact;
   - POSSIBLE SOURCE CONFLICT when the form and the law seem to read the rule
     differently;
   - one worked example in dollars: the inputs, the model's result and the source's;
   - any open PR from open-prs.tsv that changes the same file.
   Also name any register.txt entry that your sources settle or contradict.
d. MISSING FROM REPO: provisions in your pages that the model does not have, tagged
   NEW FOR {year} or PRE-EXISTING by the same test. Fetch the form or schedule where
   each one enters the return, so the gap carries its amounts and lines; a provision
   the model lacks is a reason to fetch its form, not to skip it.
e. UNRESOLVED details: what you tried. For a document you could not obtain, write
   EXTERNAL SOURCE NEEDED with its name and the value in question. Search the law files
   listed under SOURCES first: a section inside a saved code title is obtained.
f. SOURCES USED: every document beyond those listed above, with its title, type, URL,
   host, local path and what it settled. Mark each one that is a program form missing
   from your list, and say whether it is final or a draft.
g. SOURCE CONFLICTS: for each one, the fields of a register candidate, ready to paste:
   id (us-{st}:short-kebab-name), program, years (from, to if it ended, and type: tax),
   question (one sentence), sources (at least two, each with kind, citation and URL with
   page or section), readings (statute: ..., other: ...), example (one household in
   dollars under each reading), and what the model follows now: statute,
   conflicting-source (the form's reading), gap-fill (the law is silent and the form
   fills the gap), not-modelled (the model has neither rule) or unknown.

Never report a value you have not read in the source. If you are unsure, mark it
UNRESOLVED and move on.
```

---

## Phase 5: Collect, reconcile and close open questions

Wait for every audit agent to finish. Never predict a pending agent's result.

1. **Reconcile coverage.** Compare the value lists with `files.txt`: each agent's `COVERED` line and the file names in its `values-{tag}.tsv` against its file list. A value list file that is missing or has lines without seven tab-separated columns counts as a cut-off report. A file with no value list line, and every file of an agent that failed or returned a cut-off report, goes to a new agent once, if the run is under 25 minutes old. What is still uncovered goes under "Not checked".
2. **Check new sources.** Add each document listed under SOURCES USED to the run's source list. Before a finding rests on one, confirm that it meets the source rules for the right state and tax year. A program form among them joins `forms.txt` with its status.
3. **Close open questions.** For each UNRESOLVED or EXTERNAL SOURCE NEEDED item, first search the run's own files (`grep -rln` in `$RUN_DIR/sources`, and the law agent's search commands for code titles): a section inside a saved title is obtained. Read the page yourself when one page settles it. Otherwise spawn a focused **verification agent**:

```
You are verifying one value for a state tax audit.

TASK: Find the value below and report what the source says. Report only. Do NOT edit
repository files, and do NOT run tests, the model or any code that imports policyengine.

WHAT TO VERIFY
- Value in question: {from the flag}
- Model value: {from the flag}
- Where to look: {PDF path and page, or document name and the agency's forms page}
- Context: {why the audit agent could not settle it}

{SOURCE RULES block, with a tag unique to this agent}

Read PDF pages directly with the Read tool and its `pages` argument, at most 20 pages
per call. Report the value, what confirms it (table name, worksheet line), the document
URL and the PDF page or section for the citation.
```

4. **Spot-check matches.** Verify yourself the MATCH lines for the rate schedule, the standard deduction and the personal exemption, plus five other matches, against the cited pages.

---

## Phase 6: Verify every mismatch (CRITICAL)

**Never report a mismatch on one agent's word.** With up to about ten disputed pages, check each mismatch yourself with the steps below. With more, which is normal when a new tax year's values are all CARRIED, hand the list to one fresh verification agent per source document. Give it the claims only (parameter, model value, source, page, row and column), not the audit agent's reasoning, and have it follow the same steps. Then check yourself every item where the two agents disagree.

For each mismatch:

1. **Read the cited page** directly from the cited source (one page) and find the value.

2. **Cross-check that source's extract**: `awk -v RS='\f' -v p=PAGE 'NR==p' "$RUN_DIR/sources/source.txt"`.

3. **Read the model value** in the values file and the YAML entry behind it in `SNAPSHOT`.

4. **Rule out false positives.** The common ones: the wrong filing status column, a prior-year column or example, a printed page number used as the PDF page, a neighboring row in a dense table, a tax table cell read as a bracket, a statutory base amount before indexing, a withholding figure and a nonresident proration.

5. **Classify it.** A model value that follows the law where a form differs is not a wrong value: it is a source conflict (below). A DATED entry that differs from the source is a wrong value. A CARRIED value that differs means the parameter needs its own entry for the tax year, which is the usual finding when a new tax year is first audited. Either way it is a core finding, because the value is wrong for the tax year. If the earlier entries carry the same error (the same wrong column or filing status), say so in the Fix column: the fix may correct an earlier entry only on the statute or on a source for that entry's own year.

6. **Check for logic gaps.** The value may be right while the formula does not enforce every rule (e.g., a hard AGI cap the code does not implement). A formula issue comes from one agent. Read the formula and the page yourself for each one tagged NEW FOR {year}: it is a core finding and goes under "Formula issues new for {year}". When the rule restates an older one (a new subdivision that spells out what an earlier cross-reference already required), read the {year-1} form too: if it carries the same rule, the model was already wrong, and the Fix column says from which year. A PRE-EXISTING one is an older gap: Phase 6b verifies it.

7. **Only if the page is still unclear** (a poor scan, or the page and the extract disagree), render that one page and read the image. This is the only rendering step in the audit:
   ```bash
   pdftoppm -png -r 300 -f PAGE -l PAGE "$RUN_DIR/sources/source.pdf" "$RUN_DIR/check"
   ls "$RUN_DIR"/check-*.png          # the page number in the name is zero-padded
   ```
   A full page is scaled down when read, so for a dense table crop to the area with `-x -y -W -H` (pixels at that resolution) rather than raising the resolution.

8. **PR target: test expectations.** Where a PR's YAML test derives an expected value from a table figure rounded to the dollar while the statute states cents, recompute it from the statute's figure and report any difference.

**Tolerance**: a rate or percentage must equal the published figure at its printed precision. A DATED dollar amount must match exactly. For a dollar amount that is CARRIED or that a formula derives, flag a difference above 30 cents.

**Source conflicts get the same check.** For each SOURCE CONFLICT, read the law's text and the form's page yourself, and keep the conflict only when both readings hold up. Complete its register fields from the agent's section g and the pages you read. Say what the model does: it follows the statute (no change needed), it follows the form (the update moves it to the statute), or it has neither rule (a `not-modelled` entry). Check each `register.txt` entry an agent named as settled or contradicted the same way.

**Missed changes get the same check, and one more.** For each change an agent reports as MISSES, read the source page and the model side yourself. Then search every extract for the change's code or name, because a worksheet elsewhere may add the amount back or limit it, and the fix has to cover that too:

```bash
# Pages of every extract that mention subtraction code 393 ("$ 0" as above)
awk -v RS='\f' 'tolower($ 0) ~ /code[s]? [0-9, and]*393/ {n = split(FILENAME, a, "/"); print a[n] ": page " FNR}' "$RUN_DIR"/sources/*.txt
```

In the pilot, Oregon's new subtraction for charitable gifts by nonitemizers was also added back on the Kids Credit worksheet two pages after the page that introduced it.

A provision that is new for the tax year and missing from the model is the largest kind of missed change: the update has to add a variable, its parameters and its tests, not one dated entry. Report it as a missed change of kind "new provision", with the form line or schedule code where it enters the return and the pages that define who qualifies and how much. A change to a provision that existed before the tax year and that the model never had is not a missed change: it is an older gap, verified in Phase 6b.

---

## Phase 6b: Verify the older gaps

Every older gap gets a verdict before the report goes out, so the update PR can carry the confirmed ones without another round. Start this phase as soon as Phase 5 is done, and finish Phase 6 and Phase 7 while its agents run.

Collect the PRE-EXISTING formula issues and missing provisions from the audit agents' sections c and d. Merge the ones two agents reported, and group them by program: the folder under `tax/income`, or the form that carries them. Spawn one verification agent per group, all in one message and in the background, with a 12-minute limit. Split a group of more than about eight gaps. Give each agent the gaps as the audit agents reported them (path, rule, source page, worked example), the open PRs from `open-prs.tsv` that change the group's files, and the group's `register.txt` entries.

```
You are verifying older gaps that a state tax audit found in {State}'s income tax model.

TASK: Report only. Read files and download sources. Do NOT edit repository files, and
do NOT run tests, the model or any code that imports policyengine.

GAPS: {one block per gap: id, variable or parameter path, the rule as reported, source
  and page, worked example}
OPEN PRS on these files: {number, title, author, or "none"}. Read each diff with
  `gh pr diff N --repo {BASE_REPO}` before calling a gap covered.
REGISTER ENTRIES for this program: {from register.txt, or "none"}
Repository snapshot (read-only): {SNAPSHOT}
Sources already saved: {RUN_DIR}/sources. Search the law agent's saved titles before
  fetching anything.

For each gap:
1. Read the statute first, then the agency's rule and the form, for {year} and for the
   gap's first year. Where the law and the form disagree, the law governs. Where the
   law is silent, the rule or the form fills the gap.
2. Read the model's formula and parameters and say what the model does today.
3. Work the example by hand under the law and under the model.
4. Give one verdict:
   - CONFIRMED: the law requires it and the model's existing variables can compute it
   - CONFIRMED, NEEDS INPUT: the law requires it, but the model has no variable for a
     fact it turns on. Name the fact and the form line where the filer enters it.
   - SOURCE CONFLICT: the law and the form disagree. Quote both and say which one the
     model follows.
   - COVERED: an open PR already makes the change. Name it.
   - REFUTED: quote the text that refutes it.
5. Give the first year the rule applies, with a source for each year a fix would touch.

{SOURCE RULES block, with a tag unique to this agent}

REPORT, one block per gap: verdict | the deciding text (short quote, document, page or
section) | first year | what the model does today | the example under the law and under
the model, in dollars | the files a fix changes | the reforms in {RUN_DIR}/reforms.tsv
that redefine those variables.
```

When the agents finish, check every CONFIRMED and SOURCE CONFLICT verdict yourself against the quoted text: read the page or section, not the agent's summary. A verdict that does not hold up is listed under "Not checked" with the reason. A new source conflict joins the report's source conflicts with its register candidate. Keep the REFUTED ones in the report with the text that refutes them, so the next audit does not report them again.

---

## Phase 7: Check the references

Check the references in the files in scope:
- **PR changes only**: the references the PR adds or changes, and dead links in the files it changes.
- **Full audit**: every reference in `files.txt`.

A script does the mechanical checks. It requests each linked URL once, eight at a time, so it takes a minute or so, and it reads the run's own sources through `sources/index.tsv`:

```bash
python3 -I - "$SNAPSHOT" "$RUN_DIR" "$TAX_YEAR" > "$RUN_DIR/reference-check.tsv" <<'EOF'
import concurrent.futures
import math
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

snapshot, run, year = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
URL = re.compile(r"https?://[^\s\"'<>)]+")
TITLE = re.compile(r"title:\s*(.+)")
PAGE = re.compile(r"#page=(\d+)")
YEAR = re.compile(r"(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])")


def bare(url):
    return url.split("#")[0].rstrip(".,;/").replace("http://", "https://").lower()


def url_years(url):
    # Four-digit years anywhere, and two-digit years in the file name (m1sa-23.pdf).
    # A two-digit number past next year is a form number (OR-40, PA-40, D-40), not a
    # year. Hawaii's n11ins.pdf still reads as 2011.
    url = urllib.parse.unquote(url.split("#")[0])
    short = re.findall(r"(?<![0-9])[0-9]{2}(?![0-9])", url.rsplit("/", 1)[-1])
    return set(YEAR.findall(url)) | {"20" + y for y in short if int("20" + y) <= int(year) + 1}


def edition_key(url):
    # m1m-26.pdf and m1m-26_0.pdf are two uploads of one form
    return re.sub(r"_[0-9]+(?=\.[a-z]+$)", "", bare(url).rsplit("/", 1)[-1])


# The run's sources: url, local path, kind, status
index = {}
index_file = run / "sources" / "index.tsv"
if not index_file.exists():
    print("no sources/index.tsv: anchor and edition checks skipped", file=sys.stderr)
for line in (index_file.read_text().splitlines()[1:] if index_file.exists() else []):
    url, path, kind, status = (line.split("\t") + ["", "", ""])[:4]
    index[bare(url)] = (Path(path), status.strip().upper())
finals = defaultdict(list)
for url, (path, status) in index.items():
    if status == "FINAL":
        finals[edition_key(url)].append(url)

# References in the files in scope: (file, url, page, title)
files = [line for line in (run / "files.txt").read_text().splitlines() if line]
refs = []
for name in files:
    if not (snapshot / name).exists():  # a file the PR deletes
        continue
    lines = (snapshot / name).read_text().splitlines()
    for number, line in enumerate(lines):
        before = lines[number - 1] if number else ""
        after = lines[number + 1] if number + 1 < len(lines) else ""
        near = (after, before) if line.lstrip().startswith("- ") else (before, after)
        titles = [m.group(1).strip().strip("'\"") for m in map(TITLE.search, near) if m]
        for link in URL.findall(line):
            page = PAGE.search(link)
            refs.append((name, link.rstrip(".,;"), int(page.group(1)) if page else None, titles[0] if titles else ""))

rows = []


def report(check, name, url, detail):
    rows.append((check, name, url, detail))


# 1. Links that no longer serve a document
def status(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Range": "bytes=0-0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except urllib.error.URLError as error:
        return "host not found" if isinstance(error.reason, socket.gaierror) else type(error.reason).__name__
    except Exception as error:  # timeout, TLS error
        return type(error).__name__


urls = sorted({link.split("#")[0] for _, link, _, _ in refs})
with concurrent.futures.ThreadPoolExecutor(8) as pool:
    codes = dict(zip(urls, pool.map(status, urls)))
for name, link, _, _ in refs:
    code = codes[link.split("#")[0]]
    if code in (404, 410, "host not found"):
        report("dead", name, link, f"HTTP {code}" if isinstance(code, int) else code)
    elif code not in (200, 206):
        report("unreachable", name, link, f"HTTP {code}: open it by hand")

# 2. URLs that don't name the year their title names (current/, latest, document ids).
# A statute section link without a page serves the current text by design.
for name, link, page, title in refs:
    title_years = set(YEAR.findall(title))
    serves_a_page = page is not None or re.search(r"current|latest|[?&]id=", link, re.I)
    if title_years and serves_a_page and not title_years & url_years(link):
        report("floating", name, link, f"title names {', '.join(sorted(title_years))}: confirm page 1 shows that edition")

# 3. One document listed twice in one file
seen = defaultdict(list)
for name, link, page, _ in refs:
    fragment = link.split("#", 1)[1] if "#" in link else ""
    if not fragment or fragment.startswith("page="):  # a section anchor is its own citation
        seen[(name, bare(link))].append(page)
for (name, url), pages in seen.items():
    if len(pages) > 1:
        shown = ", ".join(str(p) for p in pages if p) or "none"
        report("duplicate", name, url, f"listed {len(pages)} times (pages {shown}): one entry, pages in the title")

# 4. A cited edition of a form whose final edition the run has at another URL
for name, link, _, title in refs:
    url = bare(link)
    if url in index or not url.endswith(".pdf"):
        continue
    # An edition that names another year (past-year/2023/511-Pkt.pdf) is cited on purpose
    if url_years(link) - {year}:
        continue
    for final in finals.get(edition_key(url), []):
        report("earlier-edition", name, link, f"the run's final edition is {final}")

# 5. Page anchors into the run's own sources: is the parameter's value on that page?
values = {}
for line in Path(run / "values.tsv").read_text().splitlines()[1:]:
    parts = line.split("\t")
    values[parts[0]] = parts[1]


def spellings(value):
    if value in ("True", "False"):
        return []
    try:
        number = float(value)
    except ValueError:
        return []
    if number == 0 or math.isinf(number):
        return []
    if 0 < abs(number) < 1:
        percent = f"{number * 100:.4f}".rstrip("0").rstrip(".")
        forms = [percent + "%", percent + " percent", percent + " %"]
        return forms + ([percent] if "." in percent else [])
    if number == int(number):
        whole = int(number)
        # Statutes print cents, as in "10,000.00 dollars"
        return [f"{whole:,}", str(whole), f"{whole:,}.00"] if abs(whole) >= 100 else []
    return [f"{number:,.2f}", f"{number:.2f}"]


pages_cache = {}


def pages(path):
    if path not in pages_cache:
        text = path.with_suffix(".txt")
        if not text.exists():
            subprocess.run(["pdftotext", "-layout", str(path), str(text)], check=False)
        raw = text.read_text(errors="replace") if text.exists() else ""
        pages_cache[path] = [re.sub(r"\s+", " ", page) for page in raw.split("\f")]
    return pages_cache[path]


def on_page(text, forms):
    return any(re.search(r"(?<![0-9.,])" + re.escape(form) + r"(?![0-9]|[.,][0-9])", text) for form in forms)


for name, link, page, _ in refs:
    source = index.get(bare(link))
    if page is None or source is None or not name.endswith(".yaml") or source[0].suffix != ".pdf":
        continue
    parameter = name.removeprefix("policyengine_us/parameters/").removesuffix(".yaml").replace("/", ".")
    mine = [spellings(v) for p, v in values.items() if p == parameter or p.startswith((parameter + ".", parameter + "["))]
    mine = [forms for forms in mine if forms]
    if not mine:
        report("anchor-unchecked", name, link, "no dollar amount or rate to look for")
        continue
    text = pages(source[0])
    counts = [sum(on_page(t, forms) for forms in mine) for t in text]
    found = counts[page - 1] if page <= len(counts) else 0
    best = max(counts, default=0)
    likely = [n for n, c in enumerate(counts, 1) if c == best and best > 0][:5]
    detail = f"{found} of {len(mine)} values on page {page}"
    if found == len(mine):
        report("anchor-ok", name, link, detail)
    elif found:
        report("anchor-partial", name, link, f"{detail}; most on pages {likely}")
    else:
        report("anchor-check", name, link, f"{detail}; most on pages {likely or 'none'}")

# 6. Files the agents confirmed for the year that cite no source for the year
confirmed = defaultdict(set)
for path in sorted(run.glob("values-*.tsv")):
    for line in path.read_text().splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) >= 7 and parts[6].strip().startswith("MATCH"):
            confirmed[parts[0].strip()].update(URL.findall(parts[5]))
for short, sources in sorted(confirmed.items()):
    matches = [name for name in files if name == short or name.endswith("/" + short)]
    for name in matches:
        if not any(year in title for n, _, _, title in refs if n == name):
            report("no-year-reference", name, "", "agents matched it to " + "; ".join(sorted(sources)[:2]))

print("check", "file", "reference", "detail", sep="\t")
for row in rows:
    print(*row, sep="\t")
EOF
cut -f1 "$RUN_DIR/reference-check.tsv" | sort | uniq -c
```

Each line is one finding: the check, the file, the reference and a detail. Confirm each before it goes in the report:

| Check | What it found | What to do |
|---|---|---|
| `dead` | The link returns 404 or 410, or its host is gone | Find the document's new address (the agency's forms page, the same file name in a later upload folder) and confirm that the cited page still shows the value. Report the replacement. If the repository keeps a registry of known dead links, the fix adds the old address to it |
| `unreachable` | Another error, often a bot check or a timeout | Open it by hand. Report it only if the document is gone |
| `floating` | The URL doesn't name the year its title names, though it serves a page: a `current` or `latest` path, a document id, a year-less file | Open page 1. If it shows another edition, give the URL of the edition the title names (agencies often keep an archive path such as `tgi-ee/{year}/`). If the archive has no copy for {year} yet, say so, so a follow-up repoints it |
| `duplicate` | One document listed more than once in a file | One entry per document, with the pages in its title (`#page 6,12`) as the repository's reference rules ask |
| `earlier-edition` | The reference cites an upload of a form, often a draft, whose final edition the run has at another URL | Move it to the final edition's URL and check the page again |
| `anchor-ok` | Every value of the parameter is on the cited page | Nothing |
| `anchor-partial` | Some values are on the cited page | Read the page. A notice that prints the bracket thresholds but not the statutory rates is correct |
| `anchor-check` | None of the parameter's values is on the cited page | Read the page. If the value is not there, find the right page (the detail lists the pages with the most values) and report the correction. A value the form states another way (a rate written as "75 dollars for each 2,000") can be absent and still right |
| `anchor-unchecked` | The parameter holds nothing the script can look for (a switch, a list, a small count) | Read the page only when the reference is new |
| `no-year-reference` | The agents matched the file to a {year} source, but no reference title names {year} | List it for the {year} reference refresh, with the source and page from the value list |

Then check by hand what the script can't:

- **Printed page versus PDF page.** Authors often use the printed page number at the bottom of the page instead of the PDF page number. The two differ by the page offset.
- **Titles that name another state's form**, such as "Form 1040ME" on a New Jersey parameter. Report the right title.
- **Statute and session-law citations.** For each reference that cites a section or a chapter for a value in scope, open the cited text and check that it holds the value. A wrong chapter or section is a reference correction.
- **Page anchors into a whole compiled code title**, such as Oklahoma's `os68.pdf`. The publisher recompiles the title when laws change, so the pages move: check the section heading on the cited page, and prefer the publisher's link to the section itself.

A changed reference that points at a PDF this run has not downloaded gets the same checks against that file. A single-page PDF needs no `#page` fragment.

---

## Phase 8: Report and clean up

### Match findings to open PRs and issues

Use `open-prs.tsv` and `open-issues.tsv` from Phase 1. Name the PR or issue beside any finding or older gap it already addresses: a change the default branch misses may already be in an open draft. Read the description of each PR and issue that overlaps a finding before you call the finding untracked.

### Write the report

Compile all findings into `$RUN_DIR/report.md`, then display it. With `--out DIR`, copy it to `DIR/{PREFIX}.md`, and copy the agents' `values-{tag}.tsv` files and `reference-check.tsv` to `DIR/{PREFIX}-values/` beside it: the update PR cites sources from them. Without `--out`, tell the user the report path is temporary.

**If posting to GitHub**, post that file:

```bash
gh pr comment "$PR_URL" --body-file "$RUN_DIR/report.md"
```

Always use `--body-file`. An inline `--body "..."` lets the shell expand every `$` in a dollar amount. If the report is over 60,000 characters, post the result line and the tables, and say that the full value list was left out.

### Report structure

````markdown
## State tax parameter audit

**Result**: {st} {year} | sources: {FINAL / DRAFT / NONE} | program forms: {n} of {m} final | {n} wrong values | {n} need a {year} entry | {n} missed changes, {n} of them new provisions | {n} source conflicts | {n} reference corrections | {n} not confirmed for {year} | {n} not checked | {n} older gaps: {n} confirmed, {n} need an input, {n} refuted | {m} minutes

**Update issue**: #{STATE_ISSUE} {title}, or "none found"

Every finding is verified. Value issues, changes for {year}, formula issues new for {year}, source conflicts, reference corrections and the confirmed older gaps all belong in the {year} update.

### Sources
- **Main booklet**: [Document title](URL), {final / DRAFT}, revised {date}
- **Other official sources**: [Title](URL), {type}, for each, with what it settled
- **Audited commit**: {short AUDIT_SHA} ({PR head / default branch})
- **Scope**: {PR changes only / all implemented parameters}

### Program forms

The forms and schedules that single credits and deductions have of their own. {Or "none": no program in scope has one.}

| Form or schedule | Program | {year} edition | Link |
|---|---|---|---|
| name or number | credit, deduction or other program | final, revised {date} / DRAFT / not published as of {date} / not obtained | [Title](URL), or the latest edition that exists |

{For each form without a final {year} edition: the values that wait for it. Re-run the state when it comes out.}

### Parameter value issues

| Parameter (path and key) | Model value for {year} | Entry | Source value | Where read | Fix |
|---|---|---|---|---|---|
| `gov.states.xx.tax.income...` JOINT | $X | dated {year}-01-01 / carried from {year-1} / uprated | $Y | [Title, p.NN](URL#page=NN), table, row, column | add `{year}-01-01: Y` |

### Changes announced for {year}

| Change | Kind | Source | Repo |
|--------|------|--------|------|
| description | new provision / change to an existing one | [Title, p.NN](URL#page=NN) | Reflected / Reflected as input / Missed / Not modeled |

### Formula issues new for {year}

| Variable file | Rule in the source | What the formula does | Source |
|---|---|---|---|

### Not confirmed for {year}
{Values whose only support is a {year-1} document, each with the document whose {year} edition would settle it}

### No longer in the {year} form
{Provisions the model still applies that the final {year} form dropped}

### Reference corrections

From Phase 7, confirmed. Leave out a table with no rows.

| File | Check | Current reference | Correction | Confirmation |
|------|-------|-------------------|------------|--------------|
| path/to/file.yaml | dead / floating / duplicate / earlier edition / wrong page / wrong title / wrong citation | URL#page=X | **the new URL or page** | What is on that page |

**{year} references to add**: {n} files the agents confirmed for {year} cite no {year} source. They are listed in `reference-check.tsv` (`no-year-reference`), and each file's source and page is in the value lists.

### Confirmed correct
- {count} values verified against the sources, {count} of them re-checked in Phase 5
- {summary of what matched}

### Open PRs and issues
{Number and title of each, drafts marked, with the finding it addresses, or "none"}

### Source conflicts

Where the law and a form disagree. The model should follow the law; the update records each new conflict in `source_conflicts/candidates.yaml`.

- **Register entries**: this state's entries that the {year} sources settle, contradict or continue, including any whose years need extending. Or "none".
- **New conflicts**, each ready to paste as a candidate:

```yaml
- id: us-{st}:short-kebab-name
  program: income-tax
  years:
    from: {first year}
    type: tax
  question: {one sentence}
  sources:
  - kind: statute
    citation: {section}
    url: {URL}
  - kind: instructions
    citation: {form, line, PDF page}
    url: {URL#page=N}
  readings:
    statute: {what the law says}
    other: {what the form does}
  example: {one household in dollars under each reading}
  pe_us:
    follows: {statute / conflicting-source / gap-fill / not-modelled / unknown}
    code:
    - {each file that holds the deciding line}
    prs: []
  state: unreviewed
```

`test_candidate_fields` in `policyengine_us/tests/code_health/test_source_conflicts.py` checks these fields: `years.type` is one of `calendar`, `tax`, `federal-fiscal`, `state-fiscal` or `program`; `pe_us.follows` is one of the five values above; `state` stays `unreviewed` until a reviewer looks at the entry and marks it `open` or `ruled`; every source URL is https; and every `code` path is a file in the repository. Add `to:` under `years` when the conflict ended. Run the code health tests after pasting.

### Value issues not from this PR
{PR target only: values wrong for {year} that the PR did not introduce}

### Not checked
{Unresolved items, documents that could not be obtained, files no agent covered, local taxes with their own forms}

### Older gaps (verified)

These predate {year}. Each was verified against the law in Phase 6b. The confirmed ones go into the {year} update PR, grouped here by program.

| Program | Gap | Kind | Since | Verdict | Deciding text | Example | Needs input | Open PR or issue |
|---|---|---|---|---|---|---|---|---|
| credit, deduction or other program | description, with the variable or parameter path | formula rule / provision not modeled / earlier-year entry | first year | confirmed / confirmed, needs input / source conflict / covered / refuted | short quote, [Title, p.NN](URL#page=NN) or section | the inputs, and the model's result against the law's, in dollars | the fact the model has no input for, or "no" | number, or none |
````

### Clean up

Run this whether the audit succeeded or failed. Keep the sources and the report. Skip it with `--keep` or `--reuse`, and with `--keep` print `RUN_DIR` for later runs.

```bash
git -C "$WORKTREE_ROOT" worktree remove "$SNAPSHOT" || echo "snapshot not removed: $SNAPSHOT"
```

### Offer the update PR

End your reply with this offer, after the report and the clean-up. Build it from the report and do no new reading.

**The {year} update PR.** Every state gets one, even when the only work is the {year} references: the forms have only just come out, so the references always need a refresh. It carries the core findings, the source conflicts, the reference corrections, the {year} references to add and every confirmed older gap. A confirmed gap that needs an input goes in too when the input is a single amount the filer enters on a named form line and the rule around it is simple; list the others as confirmed but not modeled, with the input each needs. List what the PR will carry, with the older gaps by program group, and ask once whether to open it. Do not ask group by group: the older gaps are already verified.

When the report names an update issue, also offer to tick its audit box.

If your tools can open a separate session, propose one for the update for the user to start. If they cannot, print the session brief in a code block for the user to paste into a new session. A session brief gives:

- the state, the tax year, the audited commit, the report's path and the run's folder, whose sources and value lists the session reuses instead of fetching again;
- each item with its variable or parameter path, kind, first year, verdict, deciding text, example and source link with the page;
- the reforms in `reforms.tsv` that redefine a variable the session may change;
- the open PRs and issues that touch the same files;
- these instructions:
  1. Work in a worktree branched from the default branch. With several program groups, give each its own worktree and merge them into the update branch at the end.
  2. Re-read the deciding text for each older gap while you fix it. Report one that no longer holds up instead of fixing it.
  3. Find the first year of every rule you fix, and fix every year the law supports, with a source for each year's value.
  4. Where the law and a form disagree, follow the law, add the candidate to `source_conflicts/candidates.yaml` and list it in the PR body.
  5. For each variable you change, update every reform that redefines it and add a reform test.
  6. Add a test case on each side of every threshold you touch, with expected values from the law's figures, not from rounded table figures.
  7. Give each document one reference entry, with its pages in the title as the repository's reference rules ask.
  8. Open the PR as a draft with the tax year's label, if the repository has one. Start its body with `Part of #{STATE_ISSUE}`; the issue stays open until its release box is ticked. List the source conflicts, the gaps confirmed but not modeled, the refuted ones, the modeling choices to review and the open PRs that change the same files.

The audit itself starts nothing: never start a session, open a PR, file an issue or tick a box without the user's answer.

---

## Auditing many states

One run audits one state. For a sweep of a tax year:

1. Run the first state with `--keep`. It leaves its snapshot and model values file in place and prints its `RUN_DIR`.
2. Run every other state with `--reuse RUN_DIR`. All states are then audited at one commit, and the model loads once instead of once per state.
3. Give every run the same `--out DIR`, so the reports end up together. The **Result** line at the top of each report is made for collating.
4. Run a few states at a time. Each run spawns up to three source agents and three to eight audit agents, and is budgeted at 40 minutes (see "Time budget").
5. When the sweep is done, remove the shared snapshot: `git worktree remove RUN_DIR/snapshot`.
6. When one session runs several states, make the offer once, after the last state, with every state's update PR in one list.

Re-run a state when its final booklet replaces a draft, or when a program form that the report lists as a draft or as not published comes out. A new run never reads an earlier run's downloads.

---

## Key rules

1. **Read-only**: never edit repository files and never switch the checkout's branch. This is an audit.
2. **Read PDFs directly**: agents read pages from the PDF itself. Never render a whole document to images. Render one page only under Phase 6, step 7.
3. **Audit the captured commit**: every repo read uses `SNAPSHOT`, never the working checkout.
4. **Model values come from the model**, loaded from the snapshot: use the values file, not hand arithmetic.
5. **Agents find official sources themselves**, under the source rules. A prior-year document, a withholding table and an unenacted bill never settle a value.
6. **Every program form is looked for**: the form list starts from every document the state's own files cite, the forms agent adds the forms the agency lists for the model's other programs, each form ends with a status, and the report names every form that has no final edition for the tax year.
7. **Verify all mismatches**: none is reported on one agent's word.
8. **One tax year, older gaps verified**: the core findings are values wrong for the tax year and changes announced for it, new provisions included. Agents report the older gaps they meet and do not search for more; Phase 6b verifies every one against the law. Close the run by offering the update PR, which carries the core findings and every confirmed older gap.
9. **Account for every file**: each line of `files.txt` ends up in a value list or under "Not checked".
10. **Always cite**: every finding cites the PDF page (`#page=XX`) or, for an HTML source, the section.
11. **Tolerance**: rates and DATED amounts must match exactly. Flag a CARRIED or derived dollar amount that is off by more than 30 cents.
12. **Context preservation**: keep booklets out of the main context. Delegate the reading to agents, and read only the contents pages and the single pages that Phases 2 and 5-7 call for.
13. **Never guess**: an unread or unobtainable value goes under "Not checked", not under matches. Search the run's own sources before calling a document unobtainable.
14. **Statute over form**: where the law and a form disagree, the law's reading is the expected value. Report a source conflict with both readings, never a mismatch against a model that follows the law.

Start by parsing the arguments, then work through the phases in order.
