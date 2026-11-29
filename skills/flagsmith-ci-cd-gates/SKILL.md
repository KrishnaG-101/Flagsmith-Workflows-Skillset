---
name: flagsmith-ci-cd-gates
description: Configures Flagsmith CLI checks inside CI/CD pipelines using headless authentication, flag-gated deployment assertions, pull-request flag summaries, and static frontend state exports. Use when integrating Flagsmith into GitHub Actions or CI pipelines, gating deploys on a feature flag, or exporting build-time flag snapshots.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+ and git. Optional gh CLI for pull-request comments.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: ci-cd-gates
---

# Flagsmith CI/CD Gates

Automate Flagsmith flag assertions, pull-request state checks, and build-time flag exports inside CI/CD workflows without interactive prompts.

## Step 1: Verify Headless Configuration & Secret Hygiene

Ensure `flagsmith.json` (project + default non-prod environment) is safe to commit, while Admin API credentials live strictly in CI secrets (`FLAGSMITH_API_KEY` or environment-scoped secrets). Read [references/headless-ci-auth.md](references/headless-ci-auth.md) for environment variable precedence and `--no-input` flags.

Verify local headless config:

```bash
flagsmith config --no-input --jq '{project: .project.name, env: .environment.name, api: .apiUrl.value}'
flagsmith environment list --no-input --jq '[.[] | {name: .name, api_key: .api_key}]'
```

## Step 2: Gate Deployments With `flagsmith evaluate --test`

Use `--test` to fail the pipeline step (non-zero exit code) when a required feature flag is disabled:

```bash
flagsmith evaluate <release_gate_flag> -e "$FLAGSMITH_ENVIRONMENT" --no-input --test
```

For targeted smoke tests (e.g., staging canary cohort), pass `--identity` and `--trait`:

```bash
flagsmith evaluate <release_gate_flag> -e "$FLAGSMITH_ENVIRONMENT" --identity ci-smoke --trait tier=internal --no-input --test
```

## Step 3: Export Build-Time State & Summary Artifacts

1. Export frontend/SSR hydration JSON during build when needed:

   ```bash
   flagsmith evaluate --js -e "$FLAGSMITH_ENVIRONMENT" --no-input > flagsmith-state.json
   ```

2. Generate a compact PR flag snapshot for reviewers:

   ```bash
   flagsmith flag list -e "$FLAGSMITH_ENVIRONMENT" --no-input --jq '[.[] | {feature: .feature, enabled: .enabled, value: .value}]'
   ```

## Step 4: Scaffold & Validate the Pipeline Workflow

Copy and adapt [assets/flagsmith-ci-gate.yml](assets/flagsmith-ci-gate.yml) into `.github/workflows/flagsmith-gate.yml`:
1. Confirm no Admin API keys are hardcoded or committed.
2. Run a dry-run local evaluation (`flagsmith evaluate <flag> --no-input --jq '{enabled, value}'`) to confirm the workflow's exact feature key and environment key match Flagsmith.
3. Never auto-mutate Production flags from CI without an explicit protected-environment approval job.
