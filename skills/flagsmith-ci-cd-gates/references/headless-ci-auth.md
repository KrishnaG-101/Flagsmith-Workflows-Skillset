# Headless Flagsmith CLI Authentication in CI

## Environment Variables & Global Flags
- `FLAGSMITH_API_KEY`: Admin API key for CI runners (store as encrypted repository/environment secret).
- `FLAGSMITH_ENVIRONMENT`: Client-side environment SDK key (overrides `flagsmith.json`).
- `FLAGSMITH_PROJECT`: Project ID or name.
- `FLAGSMITH_API_URL`: Custom API base URL for self-hosted Flagsmith instances.
- `--no-input`: Fails immediately instead of prompting or opening a browser if auth or inputs are missing.

## Resolution Order
Flags override environment variables, which override `flagsmith.json` (`--environment` > `FLAGSMITH_ENVIRONMENT` > `flagsmith.json`).

## Example CI Verification Command
```bash
flagsmith auth status --no-input --jq '{kind: .kind, api: .apiUrl}'
```
