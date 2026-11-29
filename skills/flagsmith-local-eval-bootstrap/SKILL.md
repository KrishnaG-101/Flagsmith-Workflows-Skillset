---
name: flagsmith-local-eval-bootstrap
description: Configures Flagsmith local SDK evaluation, server-side SDK keys, environment document snapshots, and SSR/frontend state hydration using the Flagsmith CLI. Use when setting up local evaluation mode, managing server-side SDK keys, bootstrapping frontend SDKs, or adding offline-resilient flag fallbacks.
license: Apache-2.0
compatibility: Requires flagsmith CLI v2+.
metadata:
  author: flagsmith-skills
  version: "1.0.0"
  workflow: local-eval-bootstrap
---

# Flagsmith Local Evaluation & State Bootstrapping

Set up zero-network-latency local SDK evaluation on servers and instant SSR/edge hydration on frontends while keeping server-side keys out of source control.

## Step 1: Verify Environment & Server-Side SDK Keys

Inspect existing environments and server-side keys (never commit `ser.*` keys to git):

```bash
flagsmith environment list --jq '[.[] | {name: .name, api_key: .api_key}]'
flagsmith environment key list "<env_name>" --jq '[.[] | {id: .id, name: .name, active: .active}]'
```

If a new server-side key is required, mint it once and store it in your secret manager or `.env` (its secret value is displayed only at creation time):

```bash
flagsmith environment key create "<env_name>" --name "<service_name>"
```

## Step 2: Export Environment Document & Frontend Hydration State

1. Inspect or snapshot the local-evaluation environment document:

   ```bash
   # Verify document structure without dumping full payload
   flagsmith environment document "<env_name>" --jq '{env: .name, features: (.feature_states | length), segments: (.segments | length)}'

   # Export local fallback/cache file (ignore in git if environment-specific)
   flagsmith environment document "<env_name>" > flagsmith-env-doc.json
   ```

2. Export client-side hydration JSON for SSR or edge injection:

   ```bash
   flagsmith evaluate --js -e <env_sdk_key> > flagsmith-state.json
   ```

## Step 3: Wire Local Evaluation & Offline Fallbacks

Configure the SDK per [references/local-eval-guide.md](references/local-eval-guide.md):
- **Server SDKs:** Pass the `ser.*` key, enable `enable_local_evaluation` (polling environment document on an interval), and configure sane default handlers if the initial fetch fails.
- **Frontend / SSR:** Hydrate `flagsmith.setState(bootstrappedState)` at startup so initial render has zero flicker.

## Step 4: Verify Local vs. Remote Evaluation Parity

Compare CLI SDK evaluation against key flags before deploying:

```bash
flagsmith evaluate <feature_name> -e <env_sdk_key> --identity smoke-user --trait plan=pro --jq '{enabled: .enabled, value: .value}'
```

Confirm `.gitignore` excludes `.env*` and any exported server documents containing sensitive rules or keys.
