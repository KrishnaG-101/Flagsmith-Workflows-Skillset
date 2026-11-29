# Flag Provider Migration Mapping Reference

Load this file only for the legacy provider detected by `scripts/inventory_legacy_flags.py`.

## 1. Provider Call-Site Mapping

| Legacy Provider | Typical Call Pattern | Flagsmith Equivalent |
| :--- | :--- | :--- |
| **Env Vars / Config** | `process.env.FEATURE_X === "true"` / `os.getenv("FF_X")` | `flagsmith.hasFeature("x")` / `flags.is_feature_enabled("x")` |
| **LaunchDarkly** | `ldClient.variation("flag-key", ctx, false)` | `flagsmith.hasFeature("flag-key")` or `flagsmith.getValue("flag-key", { fallback })` |
| **Unleash** | `unleash.isEnabled("flag-key", ctx)` | `flagsmith.hasFeature("flag-key")` / `get_identity_flags(...)` |
| **PostHog** | `posthog.isFeatureEnabled("flag-key", id)` | `flagsmith.hasFeature("flag-key")` |
| **Statsig** | `statsig.checkGate(user, "gate_name")` | `flagsmith.hasFeature("gate_name")` |
| **Split** | `client.getTreatment(key, "split_name")` | `flagsmith.getValue("split_name")` (multivariate feature) |

## 2. Targeting Concept Mapping
- **LaunchDarkly Segments / Unleash Activation Strategies / Statsig Rules** → `flagsmith segment create <name> --rules @rules.json` + `flagsmith flag update <feature> --segment <name> --enable`
- **Percentage Rollouts** → Segment condition `{"operator": "PERCENTAGE_SPLIT", "property": "", "value": "<pct>"}`
- **Multivariate Treatments (Split / LD JSON variations)** → `flagsmith feature create <name> --variants @variants.json`

## 3. OpenFeature Migration Path
If the codebase already uses `@openfeature/server-sdk` or `openfeature-sdk`, only swap the registered provider to Flagsmith's OpenFeature provider and provision matching feature keys in Flagsmith via `flagsmith feature create`.
