---
name: flagsmith-experiment-rollout
description: Translates a plain-English hypothesis into a Flagsmith multivariate A/B test, prepares variants, segment targeting, split weights, and exposure/conversion instrumentation for human approval before applying, and rolls the winning variant out to 100% of users. Use when designing an A/B test or multivariate experiment, checking experiment splits, or promoting a winning variant to production.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+ and Python 3.9+. Experiment endpoints require Flagsmith Experimentation enabled or fall back to multivariate split + custom metric events.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: experiment-rollout
---

# Flagsmith Experimentation & Winner Rollout

Turn a plain-English hypothesis into a multivariate Flagsmith experiment with human approval before provisioning, verify deterministic user bucketing, and promote the winning variant to 100%.

## Step 1: Capture Hypothesis & Prepare Offline Dry-Run

Gather from the user:
- **Feature key** (must not be attached to another active experiment)
- **Hypothesis** (change, target metric, expected outcome)
- **Variants & weights** (e.g., `control=50`, `treatment=50`, summing to `100`)
- **Target environment** (stage in `Development` first) and optional **segment**

Generate and validate the variants file offline:

```bash
python skills/flagsmith-experiment-rollout/scripts/experiment_planner.py plan \
  --feature checkout_banner \
  --hypothesis "Showing free shipping threshold lifts checkout conversion" \
  --variants control=50 treatment=50 \
  --out-variants variants.json
```

## Step 2: Approval Gate Before Provisioning

Present the prepared configuration (feature name, variant values & splits, target environment, instrumentation plan, and rollback command) using [assets/experiment-brief-template.md](assets/experiment-brief-template.md) and wait for explicit confirmation before creating Flagsmith resources.

## Step 3: Provision Multivariate Feature & Split Weights

Create the feature and enable the split in the target environment. Note that `flag update --weight` addresses variants by numeric `id` or by variant `key` (set via `feature variant add --key`):

```bash
flagsmith feature create <feature_name> --description "<hypothesis>" --variants '@variants.json' --jq '{id: .id, name: .name, variants: [.variants[]? | {id: .id, value: .value, weight: .weight}]}'

flagsmith flag update <feature_name> --enable --weight <id_or_key_1>=50 --weight <id_or_key_2>=50 -e <target_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

If targeting a specific audience, create a feature-scoped segment (`flagsmith segment create <seg> --rules '@rules.json' --feature <feature_name>`) and include `--segment <seg>`.

## Step 4: Instrument Code & Verify Deterministic Bucketing

1. Wire exposure and conversion tracking per [references/experiment-api-and-sdk.md](references/experiment-api-and-sdk.md).
2. Verify deterministic hashing via `flagsmith evaluate`:

```bash
flagsmith evaluate <feature_name> -e <target_env_key> --identity user-alpha --jq '{enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity user-alpha --jq '{enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity user-beta --jq '{enabled: .enabled, value: .value}'
```

Confirm `user-alpha` receives the same variant consistently across calls.

## Step 5: Inspect Experiment Status (`flagsmith api`)

Query experiment records if Flagsmith Experimentation is active on the environment:

```bash
flagsmith api "api/v1/environments/<target_env_key>/experiments/" --jq '[.results[]? | {id, name, status, feature}]'
```

If metrics live in an external analytics pipeline, review the conversion comparison with the user before Step 6.

## Step 6: Promote Winner to 100% (With Production Approval Gate)

Once the user confirms the winning variant:

1. Show the exact production update (`<winner>=100`, `<loser>=0`) and rollback command (`--weight <control>=50 --weight <treatment>=50` or `flag disable`), and wait for explicit approval.
2. Promote the winning variant and verify live:

```bash
flagsmith flag update <feature_name> --weight <winner_id_or_key>=100 --weight <loser_id_or_key>=0 -e <prod_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
flagsmith evaluate <feature_name> -e <prod_env_key> --identity verify-winner --jq '{enabled: .enabled, value: .value}'
```

3. Follow up with `flagsmith-debt-cleanup` once stabilized to remove the losing code path and archive the flag.
