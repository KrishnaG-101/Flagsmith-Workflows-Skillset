---
name: flagsmith-flag-migration
description: Inventories homegrown environment-variable or config toggles and competitor feature-flag SDKs (LaunchDarkly, Unleash, PostHog, Statsig, Split), provisions matching features and environment states in Flagsmith idempotently, refactors call sites with safe defaults, and verifies evaluation parity. Use when migrating existing feature flags into Flagsmith, replacing env-var toggles, or consolidating flag providers.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+.
metadata:
  author: Flagsmith-Workflows-Skillset
  version: "1.0.0"
  workflow: flag-migration
---

# Flagsmith Flag Migration Workflow

Inventory homegrown or competitor feature flags, build an idempotent provisioning plan, refactor SDK call sites with defensive fallbacks, and verify Flagsmith evaluation parity.

## Token-Efficiency Rules

- Always run `scripts/inventory_legacy_flags.py` first to produce a compact JSON inventory instead of reading every config or source file into context.
- Filter existing Flagsmith features with `--jq '[.[] | .name]'` to skip already-migrated flags idempotently.
- Read [references/provider-mapping.md](references/provider-mapping.md) only for the specific source provider detected in Step 1.

## Step 1: Inventory Existing Flags

Scan the repository for homegrown toggles (`FEATURE_*`, `FF_*`, `ENABLE_*`) and competitor SDKs:

```bash
python skills/flagsmith-flag-migration/scripts/inventory_legacy_flags.py --repo .
```

Inspect existing Flagsmith features to prevent duplicate creation errors:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith feature list --include-archived --jq '[.[] | {name: .name, type: .type}]'
```

## Step 2: Normalize Names & Build Provisioning Plan (Approval Gate)

Normalize discovered keys to Flagsmith-friendly `snake_case` (or preserve exact existing keys if backward compatibility is required) and present the migration plan to the user:
- Source key & provider → Target Flagsmith feature name
- Default state (`off` by default unless actively enabled in legacy config)
- Target environment (**stage in `Development` first**; require explicit approval before touching `Production`)
- Proposed code refactor strategy (Flagsmith SDK or OpenFeature + Flagsmith provider)

Wait for explicit human confirmation before provisioning or editing code.

## Step 3: Provision Features Idempotently

Create missing features via Flagsmith CLI (skipping any names already returned in Step 1):

```bash
# Boolean toggle
flagsmith feature create <flag_name> --description "Migrated from <source_provider>:<legacy_key>" --jq '{id: .id, name: .name}'

# Or feature with default remote-config value
flagsmith feature create <flag_name> --value "<default_val>" --description "Migrated from <source_provider>" --jq '{id: .id, name: .name}'
```

Set initial environment states in Development:

```bash
flagsmith flag enable <flag_name> -e <dev_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

For targeted rules/cohorts migrated from another provider, convert rules into a Flagsmith segment (`flagsmith segment create <seg> --rules @rules.json --feature <flag_name>`) and apply `flagsmith flag update <flag_name> --segment <seg> --enable -e <dev_env_key>`.

## Step 4: Refactor Call Sites Safely

Replace legacy checks with Flagsmith SDK (or OpenFeature) calls **preserving exact legacy fallback defaults** if Flagsmith is unreachable. Keep temporary fallback env/config reads behind a compatibility guard if rolling out zero-downtime across replicas.

Run the repository's unit/integration tests after refactoring.

## Step 5: Verify Parity via `flagsmith evaluate`

Verify every migrated flag resolves identically to the legacy setup before opening a PR or promoting to Production:

```bash
flagsmith evaluate <flag_name> -e <dev_env_key> --jq '{enabled: .enabled, value: .value}'
# For flags expected ON in Dev, gate with --test:
flagsmith evaluate <flag_name> -e <dev_env_key> --test
```

Print a migration checklist covering:
1. Migrated feature count vs. skipped duplicates
2. Exact Production provisioning commands (held for separate human approval)
3. Follow-up cleanup note to remove legacy SDK dependencies once Production parity is confirmed.
