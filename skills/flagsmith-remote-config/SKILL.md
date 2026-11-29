---
name: flagsmith-remote-config
description: Safely manages long-lived Flagsmith remote configuration values (strings, integers, booleans, and JSON payloads) across environments without code deployments. Use when updating runtime limits, banners, model parameters, pricing JSON, or typed configuration values via the Flagsmith CLI.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+ and Python 3.9+.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: remote-config
---

# Flagsmith Remote Configuration Management

Update long-lived typed remote configuration values safely without redeploying code, validate payload types offline, verify in Development, gate Production updates behind human approval, and keep the previous value ready for instant rollback.

## Step 1: Snapshot Current Value & Schema

Inspect the feature definition and its current value in the target environment:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith feature get <config_key> --jq '{id: .id, name: .name, description: .description, default_value: .default_value}'
flagsmith flag get <config_key> -e <target_env_key> --jq '{feature: .feature, enabled: .enabled, value: .value}'
```

Record the previous `value` and `enabled` state before making changes so an exact rollback command can be emitted.

## Step 2: Validate New Payload Offline

Validate the new value type (`string`, `integer`, `boolean`, or JSON string) before applying:

```bash
python skills/flagsmith-remote-config/scripts/validate_config_payload.py --type <string|integer|boolean|json> --value '<new_value>' --previous '<old_value>' --feature <config_key> --env "<env_name>" --env-key "<target_env_key>"
```

Ensure long-lived configuration features clearly note `remote-config` or `permanent` in their `--description` so cleanup audits do not flag them as stale.

## Step 3: Stage in Development & Verify SDK Resolution

Apply in `Development` first (`--type` forces `string`, `integer`, or `boolean` when needed, e.g., numeric strings vs integers):

```bash
flagsmith flag update <config_key> --enable --value '<new_value>' --type <string|integer|boolean> -e <dev_env_key> --yes --jq '{feature: .feature, enabled: .enabled, value: .value}'
flagsmith evaluate <config_key> -e <dev_env_key> --jq '{enabled: .enabled, value: .value}'
```

## Step 4: Production Approval Gate & Rollback Card

Before mutating `Production` (`prod`, `production`, `live`), present:
1. Old value → new value diff
2. Exact apply command
3. Instant rollback command restoring `<old_value>`

Wait for explicit user confirmation, then apply, verify via `flagsmith evaluate <config_key> -e <prod_env_key> --jq '{enabled: .enabled, value: .value}'`, and confirm application parsing succeeds.
