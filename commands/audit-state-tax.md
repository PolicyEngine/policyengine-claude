---
description: Audit a state income tax PR, or a state's current parameters, against the official tax form instructions (read-only, no code changes)
---

# Auditing state income tax: $ARGUMENTS

**Read-only.** This command compares the state income tax values the model uses with the state's official sources and reports the differences. It never edits repository files and never switches the branch of the current checkout.

**Scope: one tax year.** The audit answers whether the model is right for this state and this tax year. Its core findings are the ones the tax year's update must fix, and each is verified before it is reported:
- a value that is wrong for the tax year, whether the error is new or has been there for years;
- a change announced for the tax year that the model lacks, including a credit, deduction or subtraction that first applies in the tax year.

A gap that predates the tax year is a lead, not a core finding: a rule the formula has never enforced, a provision that existed before the tax year and was never modeled, a missing entry for an earlier year. The audit lists the leads it meets, labels them pre-existing, does not verify them and does not look for more. A lead never goes into the tax year's update. Related leads are fixed together in a separate PR, in a session of its own that starts by verifying them against the source. Until someone takes them, they belong in an issue.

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

A run should finish within 40 minutes. Two waits set the pace, the source search and the audit agents, so each runs as several agents in parallel and every agent gets a time limit:

| Step | Minutes |
|---|---|
| Set up, snapshot and model values | 3 |
| Source search, up to three agents in parallel | 10 |
| Validate the booklet, split the files, write the brief | 3 |
| Audit agents, all in parallel | 12 |
| Reconcile, verify mismatches, write the report | 10 |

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

---

## Phase 2: Find and prepare the sources

The audit finds its own official sources. A PDF URL from the user names the main booklet. It does not limit what agents may look up.

**If the user provided a PDF URL**, download it in Step 3, and skip the leads in Step 1 and the first two source agents in Step 2. The form list and its agent still run, because the URL names the booklet and not the forms beside it.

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

### Source rules

Paste this block into every agent prompt, filled in:

```
SOURCE RULES
A {year} value may rest on these, best first. Name the type you used.
1. The final {year} resident instructions and rate schedules, and the final {year}
   instructions of a form or schedule that a credit, deduction or subtraction has of its
   own.
2. The agency's {year} inflation-adjustment or rate notice, or the {year} estimated tax
   instructions.
3. Enacted law: a session law with its chapter or act number and effective date, or the
   codified statute. A bill that has not been enacted is not a source. An indexed amount
   printed in a statute is the base amount, not the {year} value. A rate that depends on
   a revenue trigger needs the agency's announcement of the outcome.
4. Draft {year} instructions: provisional.
Never the basis of a match or a mismatch: withholding tables or formulas, employer
guides, nonresident or part-year booklets, tax table cells and any {year-1} document.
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

Spawn up to three `general-purpose` agents in one message to find and download the official sources. The first takes the agency's documents for the whole return (items 1, 2, 3 and 5 of the list below, tag "src"). The second takes enacted law (item 4, plus the codified sections this state's parameters cite, tag "law"). The third takes the program forms (item 6, tag "frm"). Leave the third out only when no file in scope belongs to a credit, deduction, subtraction, addition or exemption, as in a PR that changes the rates alone. Give each only its own items. Do Phase 3's repo steps (the file list and the model values) while they run.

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
- Model values: {VALUES}. One row per parameter: the value the model uses for {year},
  its value for {year-1}, and whether it is uprated. It covers the whole model, so
  search it with grep by parameter path and never read it whole. Your rows start with
  {parameter path prefixes}.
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
   - rules the formula must enforce (phase-outs, caps, age or income limits): check
     each rule that changes or first applies in {year}. For an older rule, note a gap
     only if you meet it while checking a value, and do not review formulas to find
     older gaps. If the snapshot has a `source_conflicts` folder, search it for this
     state first: a formula that follows a ruling recorded there is not an issue.
   - an amount a formula takes from a federal variable or from a parameter outside this
     state's folder (the federal standard deduction, EITC, CDCC): look up the value the
     model uses for {year}, compare it with the amount the state document prints, and
     check the state's conformity date before calling a difference a mismatch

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
   - MISSES: the model has the provision but not the change, or the provision is new
     for {year} and the model does not have it yet. Say which, and for a new provision
     give the form line or schedule code where it enters the return.
   - NOT MODELED: the change is to a provision that existed before {year} and that
     the model has never had

{SOURCE RULES block, with a tag unique to this agent, e.g. "a2"}

REPORT, as text in your final message (do not write a report file)
a. VALUE LIST: one line per value in your files:
   file | parameter and key (filing status, bracket) | DATED or CARRIED | model value |
   source value | source with PDF page or section | status
   Give the file as its path after `tax/income/`. Status is one of:
   - MATCH
   - MISMATCH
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
   values, one line each, and do not search for more. Also name any
   `source_conflicts` entry for this state that your sources settle or contradict.
d. MISSING FROM REPO: provisions in your pages that the model does not have, tagged
   NEW FOR {year} or PRE-EXISTING by the same test
e. UNRESOLVED details: what you tried. For a document you could not obtain, write
   EXTERNAL SOURCE NEEDED with its name and the value in question.
f. SOURCES USED: every document beyond those listed above, with its title, type, URL,
   host, local path and what it settled. Mark each one that is a program form missing
   from your list, and say whether it is final or a draft.

Never report a value you have not read in the source. If you are unsure, mark it
UNRESOLVED and move on.
```

---

## Phase 5: Collect, reconcile and close open questions

Wait for every audit agent to finish. Never predict a pending agent's result.

1. **Reconcile coverage.** Compare the value lists with `files.txt`: each agent's `COVERED` line and the file names in its value list against its file list. A file with no value list line, and every file of an agent that failed or returned a cut-off report, goes to a new agent once, if the run is under 25 minutes old. What is still uncovered goes under "Not checked".
2. **Check new sources.** Add each document listed under SOURCES USED to the run's source list. Before a finding rests on one, confirm that it meets the source rules for the right state and tax year. A program form among them joins `forms.txt` with its status.
3. **Close open questions.** For each UNRESOLVED or EXTERNAL SOURCE NEEDED item, read the page yourself when one page settles it. Otherwise spawn a focused **verification agent**:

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

5. **Classify it.** A DATED entry that differs from the source is a wrong value. A CARRIED value that differs means the parameter needs its own entry for the tax year, which is the usual finding when a new tax year is first audited. Either way it is a core finding, because the value is wrong for the tax year. If the earlier entries carry the same error (the same wrong column or filing status), say so in the Fix column: the fix may correct an earlier entry only on the statute or on a source for that entry's own year.

6. **Check for logic gaps.** The value may be right while the formula does not enforce every rule (e.g., a hard AGI cap the code does not implement). A formula issue comes from one agent. Read the formula and the page yourself for each one tagged NEW FOR {year}: it is a core finding and goes under "Formula issues new for {year}". A PRE-EXISTING one is a lead: leave it unverified and list it under "Pre-existing gaps".

7. **Only if the page is still unclear** (a poor scan, or the page and the extract disagree), render that one page and read the image. This is the only rendering step in the audit:
   ```bash
   pdftoppm -png -r 300 -f PAGE -l PAGE "$RUN_DIR/sources/source.pdf" "$RUN_DIR/check"
   ls "$RUN_DIR"/check-*.png          # the page number in the name is zero-padded
   ```
   A full page is scaled down when read, so for a dense table crop to the area with `-x -y -W -H` (pixels at that resolution) rather than raising the resolution.

**Tolerance**: a rate or percentage must equal the published figure at its printed precision. A DATED dollar amount must match exactly. For a dollar amount that is CARRIED or that a formula derives, flag a difference above 30 cents.

**Missed changes get the same check, and one more.** For each change an agent reports as MISSES, read the source page and the model side yourself. Then search every extract for the change's code or name, because a worksheet elsewhere may add the amount back or limit it, and the fix has to cover that too:

```bash
# Pages of every extract that mention subtraction code 393 ("$ 0" as above)
awk -v RS='\f' 'tolower($ 0) ~ /code[s]? [0-9, and]*393/ {n = split(FILENAME, a, "/"); print a[n] ": page " FNR}' "$RUN_DIR"/sources/*.txt
```

In the pilot, Oregon's new subtraction for charitable gifts by nonitemizers was also added back on the Kids Credit worksheet two pages after the page that introduced it.

A provision that is new for the tax year and missing from the model is the largest kind of missed change: the update has to add a variable, its parameters and its tests, not one dated entry. Report it as a missed change of kind "new provision", with the form line or schedule code where it enters the return and the pages that define who qualifies and how much. A change to a provision that existed before the tax year and that the model never had is not a missed change: it goes under "Pre-existing gaps".

---

## Phase 7: Verify reference page numbers

Check that each PDF reference (`#page=XX`) in scope lands on the page that shows the value:
- **PR changes only**: the references the PR adds or changes.
- **Full audit**: the references that point at this run's sources. References to earlier years' booklets are out of scope.

### Common pitfall: printed page versus PDF page
Authors often use the **printed page number** at the bottom of the page instead of the **PDF page number**. The two differ by the page offset.

For each reference:
1. Read the YAML to get the `#page=XX` value
2. Read that page of the PDF and check that the referenced value is on it
3. If it is not, find the correct page with the extract and confirm it in the PDF

A changed reference that points at a PDF this run has not downloaded gets the same check against that file. A single-page PDF needs no `#page` fragment.

---

## Phase 8: Report and clean up

### Find open PRs and issues on this state's income tax

For a state target, list them, and name the PR or issue beside any finding it already addresses: a change the default branch misses may already be in an open draft. If a query fails, say so in the report and go on:

```bash
# Open PRs, drafts included, that change this state's income tax parameters, variables or tests
gh pr list --repo "$BASE_REPO" --state open --limit 600 --json number,title,isDraft,files \
  --jq '.[] | select(any(.files[]; .path | test("(parameters|variables|tests/policy/baseline)/gov/(states|local)/'"$ST"'/.*tax/income"))) | "\(.number) \(if .isDraft then "draft " else "" end)\(.title)"' || true
# Open issues whose title names the state and a tax term
gh issue list --repo "$BASE_REPO" --state open --search "{State name} in:title" --limit 200 --json number,title \
  --jq '.[] | select(.title | test("tax|deduct|credit|subtract|exempt|bracket|rate"; "i")) | "\(.number) \(.title)"' || true
```

`gh` lists only the first 100 files of each PR, so a PR that changes more can slip through this filter. Read the description of each PR and issue that overlaps a finding before you call the finding untracked.

### Write the report

Compile all findings into `$RUN_DIR/report.md`, then display it. With `--out DIR`, copy it to `DIR/{PREFIX}.md`, with the agents' value lists beside it when you have them as files. Without `--out`, tell the user the report path is temporary.

**If posting to GitHub**, post that file:

```bash
gh pr comment "$PR_URL" --body-file "$RUN_DIR/report.md"
```

Always use `--body-file`. An inline `--body "..."` lets the shell expand every `$` in a dollar amount. If the report is over 60,000 characters, post the result line and the tables, and say that the full value list was left out.

### Report structure

```markdown
## State tax parameter audit

**Result**: {st} {year} | sources: {FINAL / DRAFT / NONE} | program forms: {n} of {m} final | {n} wrong values | {n} need a {year} entry | {n} missed changes, {n} of them new provisions | {n} not confirmed for {year} | {n} not checked | {n} pre-existing leads | {m} minutes

Value issues, changes for {year} and formula issues new for {year} are verified and belong in the {year} update. Pre-existing gaps are unverified leads, each group for a separate PR.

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
| description | new provision / change to an existing one | [Title, p.NN](URL#page=NN) | Reflected / Missed / Not modeled |

### Formula issues new for {year}

| Variable file | Rule in the source | What the formula does | Source |
|---|---|---|---|

### Not confirmed for {year}
{Values whose only support is a {year-1} document, each with the document whose {year} edition would settle it}

### No longer in the {year} form
{Provisions the model still applies that the final {year} form dropped}

### Reference page corrections

| File | Current page | Correct page | Confirmation |
|------|-------------|-------------|--------------|
| path/to/file.yaml | #page=X | **#page=Y** | What is on that page |

### Confirmed correct
- {count} values verified against the sources, {count} of them re-checked in Phase 5
- {summary of what matched}

### Open PRs and issues
{Number and title of each, drafts marked, with the finding it addresses, or "none"}

### Source conflict register
{Only if the repository has one: this state's entries that this run's sources settle or contradict, or "none"}

### Value issues not from this PR
{PR target only: values wrong for {year} that the PR did not introduce}

### Not checked
{Unresolved items, documents that could not be obtained, files no agent covered, local taxes with their own forms}

### Pre-existing gaps (leads, not verified)

These predate {year} and are not part of the {year} update. Group them by program: each group is the brief for a separate session and PR, which verifies the leads against the source before fixing anything. Check the open PRs and issues above before starting one. A group whose files the {year} update also changes should start after that update merges.

| Program | Gap | Kind | Since | Source | Open PR or issue |
|---|---|---|---|---|---|
| credit, deduction or other program | description, with the variable or parameter path | formula rule / provision not modeled / earlier-year entry | first year, if the source gives it | [Title, p.NN](URL#page=NN) | number, or none |
```

### Clean up

Run this whether the audit succeeded or failed. Keep the sources and the report. Skip it with `--keep` or `--reuse`, and with `--keep` print `RUN_DIR` for later runs.

```bash
git -C "$WORKTREE_ROOT" worktree remove "$SNAPSHOT" || echo "snapshot not removed: $SNAPSHOT"
```

### Offer the pre-existing gaps as separate work

Skip this step when the report lists no pre-existing gaps. Otherwise end your reply with this offer, after the report and the clean-up, so the leads are not left in a report section that nobody acts on. Build it from the report's table and do no new reading.

List one line per program group: the program, the number of leads, the earliest "Since" year, and any open PR or issue that already covers it. Mark a group that has to wait because the {year} update changes the same files.

Then ask the user which groups to start, each as its own session and PR. If your tools can open a separate session, propose one per group for the user to start. If they cannot, print each session brief in a code block for the user to paste into a new session. A session brief gives:

- the state, the program and the audited commit;
- each lead with its variable or parameter path, kind, first year and source link with the page;
- the open PRs and issues that touch the same files;
- the instructions: verify every lead against the source before changing anything, report a lead the source does not support instead of fixing it, and keep the work in a PR of its own, apart from the {year} update.

The audit itself starts nothing: never start a session, file an issue or open a PR without the user's answer. A group the user leaves for later can go into one issue that holds its session brief, if the user asks for it.

---

## Auditing many states

One run audits one state. For a sweep of a tax year:

1. Run the first state with `--keep`. It leaves its snapshot and model values file in place and prints its `RUN_DIR`.
2. Run every other state with `--reuse RUN_DIR`. All states are then audited at one commit, and the model loads once instead of once per state.
3. Give every run the same `--out DIR`, so the reports end up together. The **Result** line at the top of each report is made for collating.
4. Run a few states at a time. Each run spawns up to three source agents and three to eight audit agents, and is budgeted at 40 minutes (see "Time budget").
5. When the sweep is done, remove the shared snapshot: `git worktree remove RUN_DIR/snapshot`.
6. When one session runs several states, make the offer of pre-existing gaps once, after the last state, with every state's groups in one list.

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
8. **One tax year**: the core findings are values wrong for the tax year and changes announced for it, new provisions included. An older gap is a lead for a separate PR: label it pre-existing, do not verify it and do not search for more. Close the run by offering each group of leads to the user as separate work.
9. **Account for every file**: each line of `files.txt` ends up in a value list or under "Not checked".
10. **Always cite**: every finding cites the PDF page (`#page=XX`) or, for an HTML source, the section.
11. **Tolerance**: rates and DATED amounts must match exactly. Flag a CARRIED or derived dollar amount that is off by more than 30 cents.
12. **Context preservation**: keep booklets out of the main context. Delegate the reading to agents, and read only the contents pages and the single pages that Phases 2 and 5-7 call for.
13. **Never guess**: an unread or unobtainable value goes under "Not checked", not under matches.

Start by parsing the arguments, then work through the phases in order.
