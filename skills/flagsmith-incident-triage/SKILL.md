---
name: flagsmith-incident-triage
description: Traces a production or staging bug to its controlling Flagsmith feature flag, verifies the live override or variant state, executes a confirmed kill-switch or rollback via Flagsmith CLI, verifies recovery, and generates a structured follow-up incident report or GitHub issue. Use when triaging a broken feature, rolling back a bad rollout, killing a misbehaving flag, or investigating why a user sees the wrong variant.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+. Optional gh CLI for creating follow-up issues.
metadata:
  author: Flagsmith-Workflows-Skillset
  version: "1.0.0"
  workflow: incident-triage
---

# Flagsmith Incident Triage & Kill-Switch Workflow

Pinpoint which Flagsmith flag controls a failing code path, verify how it evaluates for affected users, mitigate safely with human confirmation, and leave a complete follow-up trail.

## Token-Efficiency Rules

- Always use `--jq` on `flagsmith flag get`, `flag list`, and `evaluate` calls so only `{enabled, value, segment, variants}` enter context.
- Run `scripts/trace_flag_blame.py` first to extract candidate flag keys and recent git touches in one compact JSON payload.
- Read [references/triage-commands.md](references/triage-commands.md) only if you need audit-log API queries or segment/identity override inspection syntax.

## Step 1: Trace the Symptom to Candidate Flag(s)

Run the trace helper against the failing module, error keyword, or repository:

```bash
python skills/flagsmith-incident-triage/scripts/trace_flag_blame.py --repo . --query "<error_or_component_keyword>"
```

Cross-check candidate names against active flags in the target environment:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith flag list -e <target_env_key> --jq '[.[] | select(.enabled == true) | {name: .feature, value: .value}]'
```

## Step 2: Inspect State, Overrides & Reproduce Evaluation

Check the suspect flag's default state, segment overrides, and exact resolution for an affected identity:

```bash
flagsmith flag get <feature_name> -e <target_env_key> --jq '{enabled: .enabled, value: .value}'
flagsmith flag list --feature <feature_name> -e <target_env_key> --jq '[.[] | {segment: .segment, enabled: .enabled, value: .value}]'
flagsmith evaluate <feature_name> -e <target_env_key> --identity "<affected_user_id>" --jq '{enabled: .enabled, value: .value}'
```

Snapshot the pre-mitigation state so the restore command and incident trail record exact values.

## Step 3: Select Mitigation & Enforce Production Approval Gate

Choose the smallest safe mitigation:
- **Global kill-switch:** `flagsmith flag disable <feature_name> -e <target_env_key>`
- **Bad segment rollout only:** `flagsmith flag delete <feature_name> --segment <seg_id_or_name> -e <target_env_key>`
- **Bad identity override only:** `flagsmith flag delete <feature_name> --identifier <user_id> -e <target_env_key>`
- **Bad multivariate variant:** `flagsmith flag update <feature_name> --weight control=100 --weight treatment=0 -e <target_env_key>`

**SAFETY GATE:** Before running ANY mutating command on Production (`prod`, `production`, `live`), show the user:
1. Snapshot of current live flag state & blast radius
2. Exact mitigation command to run
3. Exact restore command in case mitigation causes regressions

Wait for explicit human confirmation before executing.

## Step 4: Execute Mitigation & Verify Recovery

Run the confirmed mitigation command and immediately verify SDK resolution:

```bash
flagsmith flag disable <feature_name> -e <target_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity "<affected_user_id>" --jq '{enabled: .enabled, value: .value}'
```

Confirm `enabled` is `false` (or reverted to `control`) and run any relevant smoke test or health check.

## Step 5: Leave Follow-Up Trail

Fill [assets/incident-report-template.md](assets/incident-report-template.md) with the snapshot, mitigation command, root-cause pointers, and re-enable checklist. Optionally open a tracked GitHub issue:

```bash
gh issue create --title "incident: mitigated <feature_name> in <env_name>" --body-file <incident_report.md>
```
