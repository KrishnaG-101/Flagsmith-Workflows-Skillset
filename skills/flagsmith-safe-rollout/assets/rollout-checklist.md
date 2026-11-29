# Rollout Checklist: `<feature_name>`

- **Environment:** `<env_name>` (`<env_sdk_key>`)
- **Rollout Scope:** `<global / segment: <seg_name> / variants>`
- **Pre-Flight Verified:** `[ ]` Dev `evaluate --test` passed `[ ]` Unit tests passed

## Applied State & Verification
- **Command Executed:** `<flagsmith CLI command>`
- **Live Evaluation:** `flagsmith evaluate <feature_name> -e <env_sdk_key> --jq '{enabled: .enabled, value: .value}'`

## Instant Rollback
```bash
flagsmith flag disable <feature_name> -e <env_sdk_key> --yes
# Or remove segment override only:
flagsmith flag delete <feature_name> --segment <seg_name> -e <env_sdk_key> --yes
```
