---
name: flagsmith-experiment-rollout
description: Translates a plain-English hypothesis into a Flagsmith multivariate A/B test, prepares variants, segment targeting, split weights, and exposure/conversion instrumentation for human approval before applying, and rolls the winning variant out to 100% of users. Use when designing an A/B test or multivariate experiment, checking experiment splits, or promoting a winning variant to production.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+ and Python 3.9+. Experiment endpoints require Flagsmith Experimentation enabled or fall back to multivariate split + custom metric events.
metadata:
  author: Flagsmith-Workflows-Skillset
  version: "1.0.0"
  workflow: experiment-rollout
---

# Flagsmith Experimentation & Winner Rollout Workflow

Turn a plain-English hypothesis into a reproducible multivariate Flagsmith experiment with human approval before provisioning, verify deterministic bucketing, and promote the winning variant to 100%.

## Token-Efficiency Rules

- Use `scripts/experiment_planner.py` to generate valid `variants.json` and check split math offline before calling the CLI.
- Always filter CLI outputs with `--jq`. Load [references/experiment-api-and-sdk.md](references/experiment-api-and-sdk.md) only when wiring SDK exposure/conversion events or calling `flagsmith api` experiment endpoints.

## Step 1: Capture Hypothesis & Design Plan (Dry Run First)

Extract from the user's request:
- **Feature key** (must NOT already be tied to an active Flagsmith experiment)
- **Hypothesis** (what changes, expected metric lift, and success criteria)
- **Variants & weights** (e.g., `control=50`, `treatment=50`, summing to `100`)
- **Target environment** (stage in `Development` before `Production`) and optional **segment**

Generate and validate the plan offline first:

```bash
python skills/flagsmith-experiment-rollout/scripts/experiment_planner.py plan \
  --feature checkout_banner \
  --hypothesis "Showing free shipping threshold lifts checkout conversion" \
  --variants control=50 treatment=50 \
  --out-variants variants.json
```

## Step 2: Approval Gate Before Provisioning

Present the prepared dry-run summary (feature name, variant values & splits, target environment, metric/instrumentation plan, and rollback command) to the user and **wait for explicit approval** before creating or mutating Flagsmith resources.

## Step 3: Provision Multivariate Feature & Split Weights

After approval, create the multivariate feature and apply the traffic split:

```bash
flagsmith feature create <feature_name> --description "<hypothesis>" --variants '@variants.json' --jq '{id: .id, name: .name, variants: [.variants[]? | {id, key, value, weight}]}'

# Enable and set explicit weights using variant IDs (or keys if added via `feature variant add --key`)
flagsmith flag update <feature_name> --enable --weight <id_or_key_1>=50 --weight <id_or_key_2>=50 -e <target_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

If targeting a subset of users, create a segment first (`flagsmith segment create <seg> --rules @rules.json --feature <feature_name>`) and scope `--segment <seg>` on `flagsmith flag update`.

## Step 4: Instrument Code & Verify Deterministic Bucketing

1. Instrument the application to read the variant value and emit **exposure** and **conversion** events (see [references/experiment-api-and-sdk.md](references/experiment-api-and-sdk.md)).
2. Verify deterministic hashing across distinct test identities via `flagsmith evaluate`:

```bash
flagsmith evaluate <feature_name> -e <target_env_key> --identity user-alpha --jq '{enabled: .enabled, variant: .value}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity user-alpha --jq '{enabled: .enabled, variant: .value}'
flagsmith evaluate <feature_name> -e <target_env_key> --identity user-beta --jq '{enabled: .enabled, variant: .value}'
```

Confirm `user-alpha` receives the exact same variant across repeated calls while different identities distribute across variants.

## Step 5: Inspect Experiment Status (`flagsmith api`)

Check configured environment warehouse/experiments if available on the Flagsmith instance:

```bash
flagsmith api "api/v1/environments/<target_env_key>/experiments/" --jq '[.results[]? | {id, name, status, feature}]'
```

If the workspace uses external analytics or a plan without Flagsmith Managed Experimentation, summarize conversion metrics from the user's analytics source before Step 6.

## Step 6: Promote Winner to 100% (With Prod Approval Gate)

Once the user confirms the winning variant:

1. Show the production diff (`<winner>=100`, `<loser>=0`) and rollback command (`--weight <control>=50 --weight <treatment>=50` or `flag disable`), and confirm explicitly.
2. Promote the winner:

```bash
flagsmith flag update <feature_name> --weight <winner_id_or_key>=100 --weight <loser_id_or_key>=0 -e <prod_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
flagsmith evaluate <feature_name> -e <prod_env_key> --identity verify-winner --jq '{enabled: .enabled, value: .value}'
```

3. Recommend running `flagsmith-debt-cleanup` to remove the losing code branch and archive the experiment flag once stabilized.
