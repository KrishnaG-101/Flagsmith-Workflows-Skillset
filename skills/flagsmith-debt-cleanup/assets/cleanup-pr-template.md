## Flagsmith Flag Cleanup: `<feature_name>`

### Flagsmith Audit Snapshot
- **Feature Name:** `<feature_name>`
- **Production State:** `<enabled/disabled>` (value: `<value>`)
- **Last Code Touch:** `<YYYY-MM-DD>` (`<days_old>` days old)
- **Kept Code Path:** `<new_path / legacy_path>`

### Verification
- [ ] All references to `<feature_name>` removed from application code (`git grep <feature_name>` empty)
- [ ] Unit / integration tests pass after unwrapping conditional logic
- [ ] Unrelated code and comments preserved

### Post-Merge Flagsmith Cleanup (Run ONLY After Deploy)
```bash
flagsmith feature update <feature_name> --archive
```
Rollback if needed:
```bash
flagsmith feature update <feature_name> --unarchive
```
