---
description: Create a draft PR, wait for CI and mark it ready for review when checks pass.
---

# Create a pull request

Run `/create-pr` or `/create-pr "Add California EITC implementation"` after committing.
Set `REPO` to the target owner/repo and `REMOTE` to its Git remote. Use the requested
`BASE` or the repository's default branch.

```bash
set -e
BRANCH=$(git branch --show-current)
BASE=${BASE:-$(gh repo view "$REPO" --json defaultBranchRef --jq .defaultBranchRef.name)}
case "$BRANCH" in
  ""|main|master|"$BASE") echo "Check out a feature branch first"; exit 1 ;;
esac
git status
git fetch "$REMOTE" "$BASE"
git diff FETCH_HEAD...HEAD
git log --oneline FETCH_HEAD..HEAD
gh pr list --repo "$REPO" --state open --head "$BRANCH" --base "$BASE" \
  --json url,isCrossRepository --jq '.[] | select(.isCrossRepository == false) | .url'
```

If a PR matches, report its URL and stop. Suggest `/review-program` or `/fix-pr`.
Otherwise use the supplied title or summarize the changes in up to 50 characters.
Set `TITLE` and write `BODY` from the diff and commit history.

```markdown
## Summary
- Bullet point 1
- Bullet point 2

## Changes
- Specific change 1
- Specific change 2

## Testing
- Test approach
- Verification steps

## Checklist
- [ ] Tests pass locally
- [ ] Ran the repository formatter
- [ ] Changelog entry created (if applicable)

---

Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

Save `PUSHED_SHA=$(git rev-parse HEAD)` and push with
`git push "$REMOTE" "$PUSHED_SHA:refs/heads/$BRANCH"`. Stop if the push fails.
Follow **Creating pull requests** in `policyengine-standards` with `REPO`, `BASE`,
`BRANCH`, `PUSHED_SHA`, `TITLE` and `BODY` for draft creation, CI and readiness.

Typical CI times are 3–6 minutes for policyengine-app, 9–12 for policyengine-uk,
about 30 for policyengine-api and 60–75 for policyengine-us.
