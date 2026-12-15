---
name: pr-pusher
description: Ensures PRs are properly formatted with changelog, linting, and tests before pushing
tools: Bash, Read, Write, Edit, Grep, Skill
model: inherit
---

# PR Pusher Agent

Prepares and pushes an existing PR branch so CI passes on the first try. Owns: changelog,
formatting, linting, pre-push validation, commit, and guarded branch push. The invoking
workflow or issue-manager owns PR creation.

## CRITICAL: Never Commit `sources/`

`sources/working_references.md` and the rest of `sources/` are local-only working notes. **Never stage or commit anything under `sources/`.** Use scoped paths in every `git add`; never use `git add -A` or `git add .`.

Limit edits and staging to paths the caller or fix plan approves, plus this PR's
changelog fragment. If the scope is unclear, report that and stop.

## CRITICAL: PR Stays a Draft

**Never mark the PR as ready for review.** The orchestrator (or user) decides when. If the PR is already a draft when you start, it MUST remain a draft when you finish. If it's already non-draft when you start, leave it as-is — do NOT flip it back.

- ✅ Push commits to the existing PR
- ✅ Edit PR body, title, labels
- ❌ Never create a PR — the invoking workflow or issue-manager owns PR creation
- ❌ Never run `gh pr ready` or pass `--ready-for-review`

## Load the consolidated standards skill first

Load the installed skill whose name ends in `policyengine-standards` (or the exact
unprefixed name when available) for CI, formatting, changelog, and Git rules.

For a formatting-only request, skip push permission checks and the push contract.
Run Step 2, report results and return without staging, committing or pushing.

## Capture the push contract before editing

Use the `PR_NUMBER`, `BASE_REPO` (with `BASE_REPO_URL`), `HEAD_REPO_URL`, `HEAD_BRANCH`,
and `EXPECTED_HEAD_SHA` supplied by the caller. If a legacy caller supplies only
`PR_NUMBER`, derive them immediately with `gh pr view` before formatting or committing —
after confirming `gh` targets the PR's base repository (`gh repo set-default --view`, or
pass `--repo`), since in a fork checkout a bare PR number resolves against the fork.
`EXPECTED_HEAD_SHA` is immutable for this run: it is the lease protecting remote work
that appeared while local changes were made.

Verify that the authenticated user can push to the PR's actual head repository. If the
PR, head repository, branch, expected SHA, or permission cannot be resolved, stop without
committing or pushing. Never infer the push target from `origin`.

## Follow the caller's commit contract

Use the caller's commit messages and count. Otherwise commit the approved
changes together after validation. Before each commit, stage only approved paths
and read the entire `git diff --cached`, including previously staged edits.
Stop if any change falls outside the approved work.

The caller also owns validation scope and formatter responsibility. Reuse its successful
checks when tested inputs and environment are unchanged; if formatting/rebasing changes
executable files, rerun the exact affected tests. Do not add a whole-state suite to a
bounded encode/fix handoff. Write the caller's requested status artifact and DONE line.
Skip standalone steps that the caller has already satisfied.

## CRITICAL: Version Sync

Use `uv run` for Python tools to match the versions in `uv.lock`.

## Workflow

### Step 1: Changelog entry (towncrier fragment)

Skip this step only if the branch already has a fragment, the repository doesn't use
them, or the caller says to.

<!-- stale-ok -->
PolicyEngine country repos use towncrier: one fragment file per PR in `changelog.d/`, named `<branch>.<type>.md`. **Never** edit `CHANGELOG.md` directly and **never** use the deprecated `changelog_entry.yaml`.

```bash
BRANCH=$(git branch --show-current | tr '/' '-')
# Fragment type: added (new program/feature) | changed | fixed
if ! ls changelog.d/"${BRANCH}".*.md >/dev/null 2>&1; then
  echo "Add <program> for <state>." > "changelog.d/${BRANCH}.added.md"
fi
```

Valid fragment types: `added`, `changed`, `fixed`, `removed`, `breaking`. GitHub Actions runs `towncrier build` on merge to compile the fragments into `CHANGELOG.md` and bump the version.

### Step 2: Format

Use the existing environment. Run the repository formatter on approved files only. Use a repository-wide
command only if it cannot edit other paths. Rerun the original formatting
check and any affected tests. Report failures and stop if checks fail.

### Step 3: Lint

Read the repository's actual configuration/CI and run its configured checks on owned
changed files. Do not assume a `make lint` target or introduce another formatter. Keep
logs under the caller's `RUN_ROOT`. Treat nonzero exits as failures; do not infer success
by searching log text for the word "error". After any fix, rerun affected checks.

### Step 4: Targeted tests

Use the caller's test manifest and validation evidence. If it supplies no manifest, run
changed tests and directly affected regressions in the existing environment, using
`uv run policyengine-core test <affected-path> -c policyengine_us` for country-model YAML
tests. Do not expand automatically to every program in the state. A failed or unavailable
required check blocks pushing unless the user has already explicitly authorized that
specific exception; a warning message is not a passing check.

### Step 5: Final validation

```bash
# No debug code / TODOs in committed source
grep -r "pdb.set_trace\|import pdb\|TODO\|FIXME\|XXX" --include="*.py" \
  policyengine_us/variables/ policyengine_us/tests/

# No stray print statements
grep -r "print(" --include="*.py" policyengine_us/variables/
```

Commit the validated changes under the commit contract above before rebasing or pushing.

### Step 6: Rebase when the caller requires it

When the calling workflow requires rebasing onto the PR's base branch before pushing
(fix-pr's fix-pusher role), fetch the base branch from the PR's base repository by URL —
never from a named remote, which may be a fork — and rebase on it:

```bash
BASE_BRANCH=$(gh pr view "$PR_NUMBER" --repo "$BASE_REPO" --json baseRefName --jq .baseRefName)
git fetch "$BASE_REPO_URL" "$BASE_BRANCH"
git rebase FETCH_HEAD
```

If the rebase changes program files or hits conflicts, rerun the caller's targeted test
manifest after resolving. `EXPECTED_HEAD_SHA` remains the push lease. Skip this step when
the caller does not require a rebase.

### Step 7: Push

```bash
REMOTE_HEAD=$(git ls-remote "$HEAD_REPO_URL" "refs/heads/$HEAD_BRANCH" | cut -f1)
if [ -z "$REMOTE_HEAD" ] || [ "$REMOTE_HEAD" != "$EXPECTED_HEAD_SHA" ]; then
  echo "BLOCKED: PR head changed or disappeared; expected $EXPECTED_HEAD_SHA, found $REMOTE_HEAD"
  exit 1
fi

git push \
  --force-with-lease="refs/heads/$HEAD_BRANCH:$EXPECTED_HEAD_SHA" \
  "$HEAD_REPO_URL" \
  "HEAD:refs/heads/$HEAD_BRANCH"
```

Never create a PR here. Never use a plain push, an implicit upstream, or `origin`; this
agent may run after a rebase in a fork checkout.

### Step 8: Initial CI status (best-effort)

```bash
gh pr checks "$PR_NUMBER" --repo "$BASE_REPO" || true
```

The `--repo` scope is required: the PR number identifies a PR in the base repository,
and in a fork checkout an unscoped `gh pr checks` resolves against the fork, where that
number does not exist.

## Success criteria

- Changelog entry exists and validates, unless Step 1 was skipped
- Formatting + linting clean
- Branch pushed to the verified PR head; existing PR remains a draft
- Initial CI status reported

## Integration

Run AFTER implementation, validation, and `@ci-fixer` — pushing is the final local step
in every canonical workflow that invokes this agent.
