---
name: flagsmith-safe-rollout
description: Executes an end-to-end safe feature release workflow with the Flagsmith CLI, from feature creation and defensive code instrumentation through local evaluation, canary segment targeting, production approval gates, and ready-to-run rollback. Use when shipping a new feature behind a Flagsmith flag, setting up a gradual or percentage rollout, gating a deployment in CI, or promoting a flag safely to production.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+, git, and Python 3.9+. Optional gh CLI for PR annotations.
metadata:
  author: Flagsmith-Workflows-Skillset
  version: "1.0.0"
  workflow: safe-rollout
---

# Flagsmith Safe Rollout Workflow

Ship code behind a Flagsmith feature flag, verify behavior locally, roll out gradually via segments or variant weights, enforce a human approval gate before mutating production, and keep a 1-command rollback ready.

## Token-Efficiency Rules

- Always pass `--jq <expr>` (which implies `--json`) when reading from `flagsmith`. Never dump unfiltered `flagsmith flag list` or `flagsmith environment document` output into context.
- Read [references/rollout-patterns.md](references/rollout-patterns.md) only when you need segment rule JSON schemas, variant JSON syntax, or defensive SDK snippets.

## Step 1: Verify Context & Environment Classification

Check authentication and current project/environment binding without prompting:

```bash
flagsmith auth status --jq '{user: .email, api_url: .apiUrl}'
flagsmith config --jq '{org: .organisation.value, project: .project.name, env: .environment.name}'
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
```

- If `flagsmith.json` is missing, bind non-production first (`flagsmith init --project <proj>`) or pass `-p <proj> -e <env-key>`.
- Classify any environment whose name matches `prod`, `production`, `live`, or `main` (case-insensitive) as **PROTECTED**. Never mutate a PROTECTED environment without Step 5's explicit human confirmation (and never pass `--yes` on Production before approval).

## Step 2: Create the Feature (Off by Default)

Create the feature once at the project level so every environment starts disabled:

```bash
# Standard boolean/config feature (disabled by default)
flagsmith feature create <feature_name> --description "<purpose and owner>" --jq '{id: .id, name: .name, type: .type}'

# Or multivariate feature (weights must sum to 100)
flagsmith feature create <feature_name> --description "<purpose>" --variants @variants.json --jq '{id: .id, name: .name, variants: [.variants[]? | {value: .value, weight: .weight}]}'
```

Confirm weights or build a segment rule payload deterministically before applying:

```bash
python skills/flagsmith-safe-rollout/scripts/rollout_preflight.py plan --feature <feature_name> --env <env_name> --action enable --segment beta-users
```

## Step 3: Instrument Code With Defensive Defaults

Wrap the new code path so that:
1. If Flagsmith is disabled, unreachable, or times out, the application falls back to the **safe legacy path** (`default_enabled = false`).
2. Long-lived vs. short-lived intent is clear in the feature description so future debt cleanup knows whether the flag is temporary.
3. Run the repository's unit/integration tests for both flag-on and flag-off paths.

## Step 4: Stage & Verify Locally (`evaluate`)

Test flag resolution as an SDK would before touching production:

```bash
# Enable in non-prod / Development environment first (--yes skips interactive prompt on non-prod)
flagsmith flag enable <feature_name> -e <dev_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'

# Verify default, targeted segment, and identity evaluations
flagsmith evaluate <feature_name> -e <dev_env_key> --jq '{enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <dev_env_key> --identity test-user-1 --trait plan=beta --jq '{enabled: .enabled, value: .value}'

# Optional CI gate: exits non-zero if flag resolves disabled
flagsmith evaluate <feature_name> -e <dev_env_key> --test
```

For canary / gradual rollout, create a feature-scoped segment (see [references/rollout-patterns.md](references/rollout-patterns.md)) and enable only for that segment:

```bash
flagsmith segment create <feature_name>-canary --feature <feature_name> --rules @rules.json --jq '{id: .id, name: .name}'
flagsmith flag enable <feature_name> --segment <feature_name>-canary -e <target_env_key> --yes --jq '{feature: .feature, enabled: .enabled}'
```

## Step 5: Production Safety Gate (Mandatory Approval)

Before ANY write against a **PROTECTED** (`Production`) environment:

1. Run the pre-flight script to print the exact planned mutation, target environment, and **1-command rollback**:

   ```bash
   python skills/flagsmith-safe-rollout/scripts/rollout_preflight.py plan --feature <feature_name> --env Production --action enable --segment <feature_name>-canary
   ```

2. Present the diff summary and rollback command to the user and **wait for explicit confirmation**. Never pass `--yes` on a production mutation without prior user approval.

## Step 6: Apply, Re-Verify Live, and Emit Rollback Card

After explicit confirmation, apply the production change, verify live evaluation immediately, and print the rollback command for the operator:

```bash
flagsmith flag enable <feature_name> -e <prod_env_key> --yes --jq '{feature: .feature, enabled: .enabled, value: .value}'
flagsmith evaluate <feature_name> -e <prod_env_key> --identity canary-check --trait plan=beta --jq '{enabled: .enabled, value: .value}'
```

Always conclude by printing:
- Verified state (`flagsmith evaluate` output)
- Immediate rollback command (`flagsmith flag disable <feature_name> -e <prod_env_key>` or `flagsmith flag delete <feature_name> --segment <seg> -e <prod_env_key>`)
- Next rollout stage (`25% -> 50% -> 100%` or debt-cleanup follow-up).
