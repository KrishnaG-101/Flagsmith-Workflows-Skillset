# Experiment Brief: `<feature_name>`

- **Hypothesis:** `<What changes, for whom, and which metric should improve>`
- **Primary Metric:** `<e.g. checkout_completed conversion rate>`
- **Target Environment:** `<Development / Production>`
- **Audience Segment:** `<All users / segment_name>`

## Variant Allocation (Sum = 100%)
| Variant | Value | Weight (%) |
| :--- | :--- | :--- |
| Control | `<control_val>` | `50` |
| Treatment | `<treatment_val>` | `50` |

## Safety & Rollback
- **Kill-Switch:** `flagsmith flag disable <feature_name> -e <env_sdk_key> --yes`
- **Winner Rollout:** `flagsmith flag update <feature_name> --weight <winner_id_or_key>=100 --weight <loser_id_or_key>=0 -e <env_sdk_key> --yes`
