---
name: flagsmith-audit-compliance
description: Audits Flagsmith projects across environments for governance, ownership descriptions, stale or unreferenced flags, identity overrides, server SDK key hygiene, and recent audit log changes, producing a structured compliance report. Use when preparing a release audit, security review, or periodic Flagsmith workspace health check.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+ and Python 3.9+.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: audit-compliance
---

# Flagsmith Governance & Compliance Audit

Produce an actionable governance and security snapshot across all environments in a Flagsmith project without modifying any live flags.

## Step 1: Collect Environment, Feature & Key Inventories (Read-Only)

Gather environments, project features, and production flag states:

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key, hide_disabled: .hide_disabled_flags}]'
flagsmith feature list --jq '[.[] | {id: .id, name: .name, type: .type, description: .description, enabled: .enabled}]' > .audit-features.tmp.json
flagsmith flag list -e <prod_env_key> --jq '[.[] | {feature: .feature, enabled: .enabled, value: .value, segment_overrides: .segment_overrides, identity_overrides: .identity_overrides, code_references: .code_references, lifecycle_stage: .lifecycle_stage}]' > .audit-prod.tmp.json
```

Check server-side SDK keys on Production:

```bash
flagsmith environment key list Production --jq '[.[] | {id: .id, name: .name, active: .active, created: .created_at}]'
```

## Step 2: Run Governance Checks

Summarize compliance findings (missing descriptions, active identity overrides in production, unreferenced flags, stale lifecycle stages) and remove temporary `.audit-*.tmp.json` files immediately afterward:

```bash
python skills/flagsmith-audit-compliance/scripts/audit_governance.py --features .audit-features.tmp.json --prod-flags .audit-prod.tmp.json
```

Inspect any flagged identity overrides or recent audit trail entries:

```bash
flagsmith flag list --feature <flagged_feature> --identities -e <prod_env_key> --jq '[.[] | {identity: .identity, enabled: .enabled}]'
flagsmith api "api/v1/audit/" --jq '[.results[:10][]? | {created: .created_date, author: .author.email, log: .log}]'
```

## Step 3: Render Compliance Report

Populate [assets/governance-report-template.md](assets/governance-report-template.md) with:
- Total features, lifecycle breakdown, and features missing owner/purpose descriptions
- Production identity overrides requiring review
- Server-side SDK key inventory
- Recommended follow-up actions (`flagsmith-debt-cleanup` for stale flags, `flagsmith-env-promotion` for drift).
