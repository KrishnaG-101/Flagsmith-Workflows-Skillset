---
name: flagsmith-safe-rollout
description: Executes an end-to-end feature release workflow with the Flagsmith CLI, from feature creation and defensive SDK instrumentation through local evaluation, canary segment targeting, production approval gates, and ready-to-run rollback. Use when shipping a new feature behind a Flagsmith flag, setting up a gradual or percentage rollout, gating a deployment in CI, or promoting a flag safely to production.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+. Optional gh CLI for PR annotations.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: safe-rollout
---

# Flagsmith Safe Rollout

Ship new code behind a Flagsmith feature flag, verify SDK behavior locally, roll out gradually via segments or variant weights, gate production changes behind human confirmation, and keep a single-command rollback ready.

## Step 1: Verify Context & Classify Environments

Inspect active authentication, project binding, and available environments:

```bash
flagsmith auth status --jq '{user: .email, api_url: .apiUrl}'
flagsmith config --jq '{org: .organisation.value, project: .project.name, env: .environment.name}'
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
```

- If `flagsmith.json` is absent, bind a non-production environment (`flagsmith init --project <proj>`) or pass `-p <proj> -e <env-key>`.
- Treat any environment matching `prod`, `production`, `live`, or `main` (case-insensitive) as **PROTECTED**. Never mutate a protected environment or pass `--yes` against it without explicit human confirmation in Step 5.

## Step 2: Create the Feature (Disabled by Default)

Define the feature once at the project level so every environment starts off:

```bash
# Standard boolean or remote-config feature
flagsmith feature create <feature_name> --description "<purpose and owner>" --jq '{id: .id, name: .name, type: .type}'

# Multivariate feature (weights must sum to 100)
flagsmith feature create <feature_name> --description "<purpose>" --variants '@variants.json' --jq '{id: .id, name: .name, variants: [.variants[]? | {id: .id, value: .value, weight: .weight}]}'
```

Consult [references/rollout-patterns.md](references/rollout-patterns.md) for segment rule schemas, variant JSON syntax, and defensive SDK examples.

## Step 3: Instrument Code With Defensive Defaults

1. Guard the new behavior so disabled, timed-out, or unreachable Flagsmith evaluations safely fall back to the legacy code path (`fallback: false`).
2. Document in the feature description whether the flag is short-lived (release toggle) or long-lived (kill switch / ops config).
3. Run unit and integration tests for both flag-on and flag-off execution paths.

## Step 4: Stage & Verify in Development (`evaluate`)

Enable the feature in `Development` (pass `--yes` in non-production after verifying the target environment) and test SDK evaluation:

```bash
flagsmith flag enable <feature_name> -e <dev_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'

flagsmith evaluate <feature_name> -e <dev_env_key> --jq '{enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <dev_env_key> --identity test-user-1 --trait plan=beta --jq '{enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <dev_env_key> --test
```

For a canary rollout, generate segment rules and attach a feature-scoped segment override:

```bash
python skills/flagsmith-safe-rollout/scripts/rollout_preflight.py rules --trait is_beta --value true --out rules.json
flagsmith segment create <feature_name>-canary --feature <feature_name> --rules '@rules.json' --jq '{id: .id, name: .name}'
flagsmith flag enable <feature_name> --segment <feature_name>-canary -e <dev_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

## Step 5: Production Safety Gate

Before applying any change to a **PROTECTED** (`Production`) environment:

1. Generate the pre-flight summary and rollback command:

   ```bash
   python skills/flagsmith-safe-rollout/scripts/rollout_preflight.py plan --feature <feature_name> --env Production --action enable --segment <feature_name>-canary
   ```

2. Present the planned mutation, target environment, and rollback command to the user and wait for explicit approval.

## Step 6: Apply, Verify Live & Record Rollback

After explicit approval, apply the change, confirm live SDK resolution immediately, and provide the rollback card from [assets/rollout-checklist.md](assets/rollout-checklist.md):

```bash
flagsmith flag enable <feature_name> -e <prod_env_key> --yes --jq '{feature: .feature, enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <prod_env_key> --identity canary-check --trait is_beta=true --jq '{enabled: .enabled, value: .value}'
```

Always leave the operator with:
- Verified `flagsmith evaluate` output
- Immediate rollback command (`flagsmith flag disable <feature_name> -e <prod_env_key> --yes` or `flagsmith flag delete <feature_name> --segment <seg> -e <prod_env_key> --yes`)
- Next rollout increment (`10% -> 50% -> 100%`) or cleanup follow-up.
