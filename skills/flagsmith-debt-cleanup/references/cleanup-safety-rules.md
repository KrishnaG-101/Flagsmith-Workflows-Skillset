# Flagsmith Debt Cleanup Safety Rules

Load this file only for edge cases during dead-code removal or Flagsmith archiving.

## 1. Never Auto-Remove Long-Lived Flags
Skip any feature whose name or description indicates permanent operational control:
- Kill switches (`kill_switch`, `circuit_breaker`, `maintenance_mode`)
- Remote configuration (`banner_text`, `rate_limit`, `pricing_tier`)
- Compliance or ops toggles (`audit_logging`, `read_only_mode`)

## 2. Archive vs. Delete
- **Always prefer `flagsmith feature update <name> --archive`** over `flagsmith feature delete <name>`.
- Archiving preserves audit history and can be rolled back instantly with:
  ```bash
  flagsmith feature update <name> --unarchive
  ```
- Before archiving, verify no environment has active segment overrides that differ from the unwrapped code branch:
  ```bash
  flagsmith flag list --feature <name> --jq '[.[] | {segment: .segment, enabled: .enabled, value: .value}]'
  ```

## 3. Multivariate / Experiment Flag Unwrapping
If `variants > 0` in production:
1. Check current weights in Production:
   ```bash
   flagsmith feature get <name> --jq '{name: .name, variants: [.variants[]? | {id, value, weight}]}'
   ```
2. Ensure one variant is already at `100%` (or explicitly confirmed by the user as the winner) before deleting alternate variant code paths.
