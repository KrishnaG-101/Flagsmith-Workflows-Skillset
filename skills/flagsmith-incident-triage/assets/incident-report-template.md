# Incident Mitigation Report: `<feature_name>`

- **Detected At:** `<YYYY-MM-DD HH:MM UTC>`
- **Environment:** `<env_name>`
- **Controlling Flag:** `<feature_name>`
- **Suspected Code / Commit:** `<file:line>` / `<git_sha>`

## State Snapshot (Before → After)
- **Before:** `enabled=<true/false>`, `value=<val>`, `overrides=<summary>`
- **Mitigation Executed:** `<exact flagsmith CLI command>`
- **Verified Evaluation After:** `flagsmith evaluate <feature_name> ...` → `<output>`

## Follow-Up Checklist
- [ ] Root cause fixed and covered by regression test
- [ ] Re-enable in Staging and verify via `flagsmith evaluate --test`
- [ ] Restore command (only after fix verified): `<restore flagsmith command>`
