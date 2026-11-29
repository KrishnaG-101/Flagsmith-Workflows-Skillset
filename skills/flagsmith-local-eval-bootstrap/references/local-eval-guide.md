# Flagsmith Local Evaluation & Hydration Reference

## Server-Side Local Evaluation (Python)
```python
from flagsmith import Flagsmith

flagsmith = Flagsmith(
    environment_key=os.environ["FLAGSMITH_SERVER_KEY"],  # ser.* key
    enable_local_evaluation=True,
    environment_refresh_interval_seconds=60,
)
flags = flagsmith.get_identity_flags(identifier=user_id, traits={"plan": "pro"})
```

## Server-Side Local Evaluation (Node.js)
```ts
import Flagsmith from "flagsmith-nodejs";

const flagsmith = new Flagsmith({
  environmentKey: process.env.FLAGSMITH_SERVER_KEY!,
  enableLocalEvaluation: true,
  environmentRefreshIntervalSeconds: 60,
});
```

## Frontend SSR Hydration (`flagsmith evaluate --js`)
```ts
import flagsmith from "flagsmith";
import initialState from "./flagsmith-state.json";

await flagsmith.init({
  environmentID: process.env.NEXT_PUBLIC_FLAGSMITH_ENV_KEY!,
  state: initialState,
});
```
