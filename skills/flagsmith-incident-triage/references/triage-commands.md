# Incident Triage Reference Commands

Load this file only when investigating complex overrides, audit logs, or identity-specific failures.

## 1. Inspect Identity Overrides
```bash
flagsmith flag list --feature <feature_name> --identities -e <env_key> --jq '[.[] | {identity: .identity, enabled: .enabled, value: .feature_state_value}]'
```

## 2. Inspect Local-Evaluation Environment Document Slice
Fetch only one feature and its segment rules without dumping the entire document:
```bash
flagsmith environment document <env_name> --jq '{
  env: .name,
  state: [.feature_states[] | select(.feature.name == "<feature_name>") | {enabled, value: .feature_state_value}]
}'
```

## 3. Query Recent Audit Logs via `flagsmith api`
```bash
flagsmith api "api/v1/audit/?search=<feature_name>" --jq '[.results[:5][] | {created: .created_date, author: .author.email, log: .log}]'
```
