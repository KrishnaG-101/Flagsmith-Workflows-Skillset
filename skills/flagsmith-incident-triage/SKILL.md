---
name: flagsmith-incident-triage
description: Traces a production or staging bug to its controlling Flagsmith feature flag, verifies live overrides and audit history, executes a confirmed kill-switch or rollback via Flagsmith CLI, verifies recovery, and generates a structured follow-up incident report or GitHub issue. Use when triaging a broken feature, rolling back a bad rollout, killing a misbehaving flag, or investigating why a user sees the wrong variant.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+. Optional gh CLI for creating follow-up issues.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: incident-triage
---

# Flagsmith Incident Triage & Kill-Switch

Pinpoint the Flagsmith flag controlling a failing path, reproduce how it resolves for affected users, mitigate safely after human confirmation, and leave a complete audit trail for follow-up fixes.

## Step 1: Trace the Symptom to Candidate Flag(s)

Scan the codebase around the failing component, route, or error keyword and correlate with recent commits:

```bash
python skills/flagsmith-incident-triage/scripts/trace_flag_blame.py --repo . --query "<error_or_component_keyword>"
```

Cross-check candidate flags against currently enabled flags in the target environment:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith flag list -e <target_env_key> --jq '[.[] | select(.enabled == true) | {name: .feature, value: .value}]'
```

## Step 2: Inspect Live State, Overrides & Reproduce Evaluation

Inspect default state, segment overrides, and exact evaluation for an affected user:

```bash
flagsmith flag get <feature_name> -e <target_env_key> --jq '{enabled: .enabled, value: .value}'
flagsmith flag list --feature <feature_name> -e <target_env_key> --jq '[.[] | {segment: .segment, enabled: .enabled, value: .value}]'
flagsmith evaluate <feature_name> -e <target_env_key> --identity "<affected_user_id>" --jq '{enabled: .enabled, value: .value}'
```

For identity overrides, slice environment documents, or audit-log queries (`flagsmith api`), consult [references/triage-commands.md](references/triage-commands.md). Record the current state before making any change.

## Step 3: Select Mitigation & Confirm Production Changes

Choose the narrowest safe mitigation:
- **Global kill-switch:** `flagsmith flag disable <feature_name> -e <target_env_key>`
- **Bad segment override only:** `flagsmith flag delete <feature_name> --segment <seg_id_or_name> -e <target_env_key>`
- **Bad identity override only:** `flagsmith flag delete <feature_name> --identifier <user_id> -e <target_env_key>`
- **Bad variant split:** `flagsmith flag update <feature_name> --weight <control_id_or_key>=100 --weight <treatment_id_or_key>=0 -e <target_env_key>`

Before executing against Production (`prod`, `production`, `live`), present:
1. Pre-mitigation state snapshot and affected scope
2. Exact mitigation command to execute
3. Exact restore command in case rollback is needed

Wait for explicit human confirmation before passing `--yes` on Production.

## Step 4: Execute Mitigation & Verify Recovery

Run the approved mitigation command and immediately verify SDK resolution:

```bash
flagsmith flag disable <feature_name> -e <target_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity "<affected_user_id>" --jq '{enabled: .enabled, value: .value}'
```

Confirm the flag resolves off (or back to `control`) and run any available smoke test or health check.

## Step 5: Document Incident & Open Follow-Up Issue

Populate [assets/incident-report-template.md](assets/incident-report-template.md) with timestamps, before/after snapshots, root-cause pointers, and re-enable criteria, then optionally file an issue:

```bash
gh issue create --title "incident: mitigated <feature_name> in <env_name>" --body-file <incident_report.md>
```
