---
name: flagsmith-debt-cleanup
description: Audits stale or orphaned Flagsmith feature flags across environments and git history, safely removes dead flag-conditional code, opens a reviewable pull request, and archives retired flags after deployment. Use when cleaning up feature flag debt, removing stale or 100%-rolled-out toggles, finding orphaned flags in Flagsmith, or archiving retired features.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+. Optional gh CLI for opening pull requests.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: debt-cleanup
---

# Flagsmith Flag Debt Cleanup

Identify stale or orphaned Flagsmith flags, unwrap dead conditional branches safely, open a pull request, and archive retired features only after code stops evaluating them.

## Step 1: Export Project Features & Production Flag States

Query project features and production states cleanly:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith feature list --jq '[.[] | {id: .id, name: .name, type: .type, desc: .description, enabled: .enabled}]' > .flagsmith-features.tmp.json
flagsmith flag list -e <prod_env_key> --jq '[.[] | {feature: .feature, enabled: .enabled, value: .value, lifecycle: .lifecycle_stage, variants: ((.variants // []) | length)}]' > .flagsmith-prod-flags.tmp.json
```

Delete the temporary `.tmp.json` files right after Step 2 completes.

## Step 2: Cross-Reference Codebase & Git History

Run the repository scanner to correlate Flagsmith states with code references and last commit dates:

```bash
python skills/flagsmith-debt-cleanup/scripts/scan_flag_debt.py --features .flagsmith-features.tmp.json --prod-flags .flagsmith-prod-flags.tmp.json --stale-days 30
```

Review each status:
- `ORPHANED_IN_FLAGSMITH`: Zero references in code — candidate for archiving.
- `STALE_CANDIDATE`: Untouched past threshold with uniform production state — candidate for code removal + PR.
- `LONG_LIVED_SKIP`: Marked `permanent`, `kill-switch`, `ops`, or `remote-config` — never auto-remove.

See [references/cleanup-safety-rules.md](references/cleanup-safety-rules.md) when unwrapping multivariate flags or verifying segment overrides across environments.

## Step 3: Confirm Target Flag(s) With the User

Present the candidate table (`name`, `prod_enabled`, `code_refs_count`, `last_git_touch`, `kept_branch`) and wait for explicit confirmation before modifying source files or Flagsmith.

## Step 4: Unwrap Dead Code & Run Tests

For each approved flag:
1. Check every call site returned by `scan_flag_debt.py`.
2. Keep the winning path matching Production's live state (`enabled=true` keeps the new code; `enabled=false` keeps the fallback path; multivariate keeps the 100% winning variant).
3. Remove obsolete conditional wrappers, unused imports, and flag-specific dead tests while preserving unrelated comments.
4. Run the test suite and confirm `git grep <feature_name>` returns zero matches.

## Step 5: Open Pull Request

Commit on a clean branch and open a PR using [assets/cleanup-pr-template.md](assets/cleanup-pr-template.md):

```bash
git checkout -b chore/cleanup-flag-<feature_name>
git add -A && git commit -m "chore(flags): remove stale Flagsmith flag <feature_name>"
gh pr create --title "chore(flags): remove stale flag <feature_name>" --body-file <rendered_pr_body.md>
```

## Step 6: Archive Only After Merge & Deployment

Never archive or delete a feature while live application instances still query it. Once the PR is merged and deployed (or the user confirms zero active readers), archive the feature (reversible via `--unarchive`):

```bash
flagsmith feature update <feature_name> --archive --jq '{id: .id, name: .name, enabled: .enabled}'
```

Verify the feature is excluded from `flagsmith feature list` and appears only under `--include-archived`, and print the undo command (`flagsmith feature update <feature_name> --unarchive`).
