# Flagsmith Experimentation & SDK Instrumentation Reference

Load this file only when wiring exposure/conversion events or inspecting experiment endpoints via `flagsmith api`.

## 1. Experimentation Prerequisites in Flagsmith
1. **Environment-scoped Warehouse:** Separate dev/staging from production so test traffic never pollutes production statistics.
2. **Unused Multivariate Feature:** A feature already bound to an active experiment cannot be attached to a second concurrent experiment.
3. **Deterministic Bucketing:** Flagsmith hashes `<environment + feature + identity_identifier>` so the same identity always receives the same variant.

## 2. Exposure & Conversion Instrumentation Pattern

### TypeScript / Browser SDK
```ts
const variant = flagsmith.getValue("checkout_banner", { fallback: "control" });
// 1. Record exposure only when the user actually encounters the tested UI/flow
analytics.track("experiment_exposure", { feature: "checkout_banner", variant, userId });

// 2. Record conversion on the downstream goal action
analytics.track("checkout_completed", { feature: "checkout_banner", variant, userId });
```

### Python Server SDK
```python
flags = flagsmith.get_identity_flags(identifier=user_id)
variant = flags.get_feature_value("checkout_banner") or "control"
track_exposure(user_id=user_id, feature="checkout_banner", variant=variant)
```

## 3. Useful `flagsmith api` Queries
```bash
# List project features eligible for experimentation (multivariate)
flagsmith feature list --jq '[.[] | select(.type == "multivariate") | {id, name}]'

# Update an existing variant weight directly at feature level
flagsmith feature variant update <feature_name> <variant_key_or_id> --weight 100
```
