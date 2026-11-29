---
name: flagsmith-debt-cleanup
description: Audits stale or orphaned Flagsmith feature flags across environments and git history, safely removes dead flag-conditional code, opens a reviewable pull request, and archives retired flags after deployment. Use when cleaning up feature flag debt, removing stale or 100%-rolled-out toggles, finding orphaned flags in Flagsmith, or archiving retired features.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+. Optional gh CLI for opening pull requests.
metadata:
  author: Flagsmith-Workflows-Skillset
  version: "1.0.0"
  workflow: debt-cleanup
---

# Flagsmith Flag Debt Cleanup Workflow

Identify stale or orphaned Flagsmith flags, unwrap dead conditional code safely, open a pull request, and archive flags only after code stops reading them.

## Token-Efficiency Rules

- Always filter `flagsmith` list commands with `--jq` so only `{name, created_date, is_archived, enabled, value}` fields enter context.
- Use `scripts/scan_flag_debt.py` to summarize code references and git age into a compact JSON report instead of running raw `grep` across large files.
- Load [references/cleanup-safety-rules.md](references/cleanup-safety-rules.md) only when handling complex multi-branch unwrapping or permanent/kill-switch exemptions.

## Step 1: Export Compact Flagsmith State

Fetch project features and production flag states using strict `--jq` projections:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith feature list --jq '[.[] | {id: .id, name: .name, type: .type, desc: .description, enabled: .enabled}]' > .flagsmith-features.tmp.json
flagsmith flag list -e <prod_env_key> --jq '[.[] | {feature: .feature, enabled: .enabled, value: .value, lifecycle: .lifecycle_stage, variants: ((.variants // []) | length)}]' > .flagsmith-prod-flags.tmp.json
```

Remove temporary `.tmp.json` files once Step 2 completes.

## Step 2: Cross-Reference Codebase & Git Age

Run the deterministic debt scanner:

```bash
python skills/flagsmith-debt-cleanup/scripts/scan_flag_debt.py --features .flagsmith-features.tmp.json --prod-flags .flagsmith-prod-flags.tmp.json --stale-days 30
```

Review the compact output categories:
- `ORPHANED_IN_FLAGSMITH`: 0 codebase references -> candidate for immediate archive check.
- `STALE_CANDIDATE`: Untouched beyond threshold with uniform prod state -> candidate for code unwrap + PR.
- `LONG_LIVED_SKIP`: Description/name contains `permanent`, `kill-switch`, `ops`, or `remote-config` -> **never auto-remove**.

## Step 3: Confirm Target Flag(s) With the Human

Present the candidate table (`name`, `prod_enabled`, `code_refs`, `last_commit_date`, `proposed_winning_branch`) and wait for explicit user approval before editing code or mutating Flagsmith.

## Step 4: Unwrap Dead Code & Verify Tests

For each approved flag:
1. Inspect every call site reported by `scan_flag_debt.py`.
2. Preserve the winning branch matching Production's active state (`enabled=true` -> keep new path; `enabled=false` -> keep legacy path; multivariate -> keep winning variant value).
3. Remove obsolete fallback branches, flag-check wrappers, and orphaned flag-specific tests; keep unrelated comments intact.
4. Run the project's test suite and confirm `git grep <flag_name>` returns zero code references.

## Step 5: Open Pull Request (`gh pr create`)

Create a dedicated branch and open a PR using [assets/cleanup-pr-template.md](assets/cleanup-pr-template.md) with the Flagsmith snapshot and post-merge archive command:

```bash
git checkout -b chore/cleanup-flag-<feature_name>
git add -A && git commit -m "chore(flags): remove stale Flagsmith flag <feature_name>"
gh pr create --title "chore(flags): remove stale flag <feature_name>" --body-file <rendered_pr_body.md>
```

## Step 6: Archive Only After Merge & Deployment

**CRITICAL PRODUCTION SAFETY RULE:** Never archive or delete a feature in Flagsmith while deployed app versions still evaluate it. Wait until the cleanup PR is merged and deployed (or the user explicitly confirms no live traffic reads the flag), then **archive** (reversible) instead of hard-deleting:

```bash
flagsmith feature update <feature_name> --archive --jq '{id: .id, name: .name, enabled: .enabled}'
```

Verify `--archive` worked (`flagsmith feature list --jq '[.[] | select(.name == "<feature_name>")]'` returns `[]` while `--include-archived` includes it) and print the 1-command undo (`flagsmith feature update <feature_name> --unarchive`).
