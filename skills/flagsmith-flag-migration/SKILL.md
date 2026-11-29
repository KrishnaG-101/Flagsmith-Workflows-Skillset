---
name: flagsmith-flag-migration
description: Inventories homegrown environment-variable or config toggles and competitor feature-flag SDKs (LaunchDarkly, Unleash, PostHog, Statsig, Split), provisions matching features and environment states in Flagsmith idempotently, refactors call sites with safe defaults, and verifies evaluation parity. Use when migrating existing feature flags into Flagsmith, replacing env-var toggles, or consolidating flag providers.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: flag-migration
---

# Flagsmith Flag Migration

Inventory homegrown or competitor feature flags, build an idempotent Flagsmith provisioning plan, refactor SDK call sites with defensive defaults, and verify evaluation parity.

## Step 1: Inventory Existing Flags

Scan the repository for homegrown toggles (`FEATURE_*`, `FF_*`, `ENABLE_*`) and competitor SDK patterns:

```bash
python skills/flagsmith-flag-migration/scripts/inventory_legacy_flags.py --repo .
```

Inspect existing Flagsmith features so already-migrated flags are skipped idempotently:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith feature list --include-archived --jq '[.[] | {name: .name, type: .type}]'
```

Consult [references/provider-mapping.md](references/provider-mapping.md) for the detected provider's SDK and targeting equivalents.

## Step 2: Build & Confirm Provisioning Plan

Map each discovered key (`source_provider:legacy_key -> flagsmith_name`), initial default state, and target environment (stage in `Development` first; require explicit approval before touching `Production`). Wait for user confirmation before creating flags or editing code.

## Step 3: Provision Features Idempotently

Create missing features via Flagsmith CLI (skipping names already present in Step 1):

```bash
# Boolean toggle
flagsmith feature create <flag_name> --description "Migrated from <source_provider>:<legacy_key>" --jq '{id: .id, name: .name}'

# Or feature with default remote-config value
flagsmith feature create <flag_name> --value "<default_val>" --description "Migrated from <source_provider>" --jq '{id: .id, name: .name}'
```

Apply initial Development states:

```bash
flagsmith flag enable <flag_name> -e <dev_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

For targeted rules migrated from another provider, create a Flagsmith segment (`flagsmith segment create <seg> --rules '@rules.json' --feature <flag_name>`) and enable the override via `flagsmith flag update <flag_name> --segment <seg> --enable -e <dev_env_key> --yes`.

## Step 4: Refactor Call Sites Safely

Replace legacy checks with Flagsmith SDK (or OpenFeature + Flagsmith provider) calls while preserving the exact legacy fallback defaults. Keep legacy env/config fallbacks guarded until Production parity is verified, then run the test suite.

## Step 5: Verify Parity via `flagsmith evaluate`

Verify every migrated flag resolves identically to the legacy configuration before opening a PR or promoting to Production:

```bash
flagsmith evaluate <flag_name> -e <dev_env_key> --jq '{enabled: .enabled, value: .value}'
flagsmith evaluate <flag_name> -e <dev_env_key> --test
```

Summarize migrated vs. skipped features, list the held Production provisioning commands for separate approval, and note when legacy SDK dependencies can be safely removed.
