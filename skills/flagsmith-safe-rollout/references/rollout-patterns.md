# Flagsmith Safe Rollout Reference

Load this file only when authoring segment rule files, multivariate variant definitions, or defensive SDK wrappers.

## 1. Segment Rule JSON Schemas (`flagsmith segment create --rules '@rules.json'`)

### Trait-Based Beta / Internal Cohort
```json
{
  "type": "ALL",
  "rules": [],
  "conditions": [
    {
      "operator": "EQUAL",
      "property": "is_beta",
      "value": "true"
    }
  ]
}
```

### Gradual Percentage Split (e.g., 10% Canary)
```json
{
  "type": "ALL",
  "rules": [],
  "conditions": [
    {
      "operator": "PERCENTAGE_SPLIT",
      "property": "",
      "value": "10"
    }
  ]
}
```

Common Flagsmith condition operators: `EQUAL`, `NOT_EQUAL`, `CONTAINS`, `NOT_CONTAINS`, `REGEX`, `IN`, `GREATER_THAN`, `LESS_THAN`, `IS_SET`, `IS_NOT_SET`, `PERCENTAGE_SPLIT`.

## 2. Multivariate Variants JSON (`flagsmith feature create --variants '@variants.json'`)

Default weights across variants must sum to `100` (include `"key"` so `--weight <key>=<pct>` works by name):

```json
[
  {
    "key": "control",
    "value": "control",
    "weight": 90
  },
  {
    "key": "canary_v2",
    "value": "canary_v2",
    "weight": 10
  }
]
```

Re-weight in an environment using the variant IDs returned by `feature create`/`feature get` (or variant keys when created via `flagsmith feature variant add --key`):
```bash
flagsmith flag update <feature_name> --weight <variant_id_or_key_1>=50 --weight <variant_id_or_key_2>=50 -e <env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

## 3. Defensive SDK Instrumentation Patterns

### TypeScript / JavaScript
```ts
const enabled = flagsmith.hasFeature("new_checkout", { fallback: false });
const rawConfig = flagsmith.getValue("new_checkout", { fallback: "legacy" });
```

### Python
```python
flags = flagsmith.get_identity_flags(identifier=user_id, traits={"plan": user_plan})
if flags.is_feature_enabled("new_checkout"):
    return run_new_checkout()
return run_legacy_checkout()
```

### Local Evaluation Bootstrapping via CLI
```bash
# Hydrate frontend/edge state with minimal network dependency
flagsmith evaluate --js > flagsmith-state.json
```

## 4. Token-Safe `--jq` Projections

```bash
# List only flag names + states in current env
flagsmith flag list --jq '[.[] | {name: .feature, enabled: .enabled, value: .value}]'

# Inspect segment overrides for one feature
flagsmith flag list --feature <feature_name> --jq '[.[] | {segment: .segment, enabled: .enabled, value: .value}]'
```
