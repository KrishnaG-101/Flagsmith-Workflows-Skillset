---
name: flagsmith-segment-targeting
description: Designs, creates, updates, and tests Flagsmith user segments, rule trees, segment overrides, and override priority ordering using the Flagsmith CLI. Use when targeting beta testers, country/plan cohorts, percentage splits, or resolving conflicting segment override priorities.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: segment-targeting
---

# Flagsmith Segment Targeting & Priority Ordering

Build trait-based or percentage-based user segments, attach overrides to features, set deterministic evaluation priority, and verify cohort behavior with `flagsmith evaluate`.

## Step 1: Audit Existing Segments & Feature Overrides

Inspect project segments (including feature-scoped segments) and existing override order before creating duplicates:

```bash
flagsmith segment list --include-feature-specific --jq '[.[] | {id: .id, name: .name, feature: .feature}]'
flagsmith flag list --feature <feature_name> -e <target_env_key> --jq '[.[] | {segment: .segment, enabled: .enabled, value: .value}]'
```

To inspect an existing segment's rule tree before editing:

```bash
flagsmith segment get <segment_name_or_id> --jq '{id: .id, name: .name, rules: .rules}'
```

## Step 2: Author Segment Rule Tree (`@rules.json`)

Write a single JSON rule object matching Flagsmith's `SegmentRule` schema (see [references/rule-operators.md](references/rule-operators.md) for nested `ALL`/`ANY`/`NONE` groups and operators like `EQUAL`, `IN`, `REGEX`, `PERCENTAGE_SPLIT`).

Create or update the segment (note `--feature` scopes it to one feature instead of project-wide):

```bash
# Project-wide reusable segment
flagsmith segment create <segment_name> --rules '@rules.json' --description "<cohort description>" --jq '{id: .id, name: .name}'

# Or update an existing segment's rule tree
flagsmith segment update <segment_name> --rules '@rules.json' --jq '{id: .id, name: .name}'
```

## Step 3: Attach Override & Set Priority Order

Before mutating Production, confirm the target environment (`flagsmith environment list --jq '[.[] | {name, api_key}]'`) and require explicit human approval for Production.

Apply the segment override and order priorities when multiple segments match the same feature (`0` / first argument wins):

```bash
flagsmith flag update <feature_name> --segment <segment_name> --enable --value "<override_val>" -e <target_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'

# Re-order multiple segment overrides (highest priority first)
flagsmith flag reorder <feature_name> <highest_priority_seg> <fallback_seg> -e <target_env_key> --yes
```

## Step 4: Verify Cohort Resolution With `evaluate`

Test both matching and non-matching trait combinations using transient evaluations (omit `--persist` so test traits are not saved):

```bash
flagsmith evaluate <feature_name> -e <target_env_key> --identity test-match --trait plan=pro --trait country=IN --jq '{enabled: .enabled, value: .value, reason: .reason}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity test-miss --trait plan=free --trait country=US --jq '{enabled: .enabled, value: .value, reason: .reason}'
```

Verify that priority ordering resolves conflicts as expected and leave the rollback command ready (`flagsmith flag delete <feature_name> --segment <segment_name> -e <target_env_key> --yes`).
