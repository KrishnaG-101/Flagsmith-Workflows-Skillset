# Flagsmith Segment Rule Operators & Nested Trees

`flagsmith segment create --rules '@rules.json'` expects a single JSON object (`SegmentRule`), not a top-level array.

## Supported Rule Container Types
- `"ALL"`: Every condition and child rule must match (AND).
- `"ANY"`: At least one condition or child rule must match (OR).
- `"NONE"`: None of the conditions or child rules may match (NOT).

## Supported Condition Operators
- Equality / String: `EQUAL`, `NOT_EQUAL`, `CONTAINS`, `NOT_CONTAINS`, `REGEX`, `IN`, `NOT_CONTAINS`
- Numeric / Semver: `GREATER_THAN`, `LESS_THAN`, `GREATER_THAN_INCLUSIVE`, `LESS_THAN_INCLUSIVE`
- Existence / Modulo / Rollout: `IS_SET`, `IS_NOT_SET`, `MODULO`, `PERCENTAGE_SPLIT`

## Nested Rule Example (`pro` OR `enterprise` users in `US`, 25% rollout)
```json
{
  "type": "ALL",
  "rules": [
    {
      "type": "ANY",
      "rules": [],
      "conditions": [
        { "operator": "EQUAL", "property": "plan", "value": "pro" },
        { "operator": "EQUAL", "property": "plan", "value": "enterprise" }
      ]
    }
  ],
  "conditions": [
    { "operator": "EQUAL", "property": "country", "value": "US" },
    { "operator": "PERCENTAGE_SPLIT", "property": "", "value": "25" }
  ]
}
```
