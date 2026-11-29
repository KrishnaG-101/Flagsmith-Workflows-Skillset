---
name: flagsmith-project-onboarding
description: Onboards a repository or microservice to Flagsmith from scratch by checking organisation and project setup, creating or binding environments, configuring secret hygiene, wiring an SDK with safe defaults, and verifying a first flag evaluation. Use when setting up Flagsmith in a new repository, creating Flagsmith projects or environments via CLI, or standardizing flag naming conventions.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+ and git.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: project-onboarding
---

# Flagsmith Project Onboarding

Bootstrap a repository with Flagsmith cleanly from scratch: verify org/project setup, bind `Development` as the default environment, enforce naming & secret hygiene, and verify an end-to-end flag evaluation.

## Step 1: Verify Auth, Organisation & Project

Check authentication and existing organisations/projects:

```bash
flagsmith auth status --jq '{email: .email, apiUrl: .apiUrl}'
flagsmith organisation list --jq '[.[] | {id: .id, name: .name}]'
flagsmith project list --jq '[.[] | {id: .id, name: .name}]'
```

If creating a new project, enforce clean `snake_case` feature naming with `--feature-name-regex`:

```bash
flagsmith project create <project_name> --organisation <org_name_or_id> --feature-name-regex '^[a-z][a-z0-9_]*$' --jq '{id: .id, name: .name}'
```

## Step 2: Bind Repository to `Development` (Never `Production`)

Run `flagsmith init` (or create environments explicitly) and verify `flagsmith.json` binds to `Development`:

```bash
flagsmith environment list -p <project_name> --jq '[.[] | {name: .name, api_key: .api_key}]'
# Create Staging if missing
flagsmith environment create Staging -p <project_name> --description "Pre-production verification" --jq '{name: .name, api_key: .api_key}'
```

Confirm `flagsmith config` resolves to `Development`:

```bash
flagsmith config --jq '{project: .project.name, env: .environment.name, api: .apiUrl.value}'
```

## Step 3: Enforce `.gitignore` & Secret Hygiene

- `flagsmith.json` contains only non-secret project ID and client-side environment key and may be committed or kept local per team preference.
- Append [assets/flagsmith-gitignore.snippet](assets/flagsmith-gitignore.snippet) to `.gitignore` so `.env*`, server-side `ser.*` keys, and temporary Flagsmith snapshots are never committed.

## Step 4: Smoke-Test First Flag Evaluation

Create a test toggle, verify `Development` evaluation, and clean up or keep as the service's health flag:

```bash
flagsmith feature create onboarding_smoke_check --description "Initial Flagsmith SDK verification" --jq '{id: .id, name: .name}'
flagsmith flag enable onboarding_smoke_check --yes --jq '{feature: .feature, enabled: .enabled}'
flagsmith evaluate onboarding_smoke_check --test
```

Document the environment SDK keys (`Development`, `Staging`, `Production`) in the project's onboarding notes without pasting any `ser.*` server keys.
