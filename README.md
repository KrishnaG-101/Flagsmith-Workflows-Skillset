# Flagsmith Workflows Skillset

Portable **Agent Skills** (`agentskills.io` / `skills.sh` compatible) that guide AI coding agents through **end-to-end Flagsmith CLI (`v2+`) workflows**—from safe canary rollouts and A/B experiments to incident triage, flag debt cleanup, environment promotion, CI/CD gates, and governance audits.

Designed to work across **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, and **Codex**.

---

## Skills Catalog (12 End-to-End Workflows)

### Release & Feature Lifecycle
| Skill | Workflow Scope | Key Flagsmith CLI Commands |
| :--- | :--- | :--- |
| [`flagsmith-safe-rollout`](skills/flagsmith-safe-rollout/SKILL.md) | Feature creation → defensive SDK code → local evaluation → canary segment rollout → production approval gate → instant rollback | `feature create`, `segment create`, `flag enable/update`, `evaluate --test` |
| [`flagsmith-debt-cleanup`](skills/flagsmith-debt-cleanup/SKILL.md) | Stale/orphaned audit → dead-code unwrapping → test verification → `gh pr create` → post-deploy archive | `feature list`, `flag list`, `flag list --feature`, `feature update --archive` |
| [`flagsmith-incident-triage`](skills/flagsmith-incident-triage/SKILL.md) | Symptom & git trace → live override & audit inspection → `evaluate` reproduction → kill-switch → follow-up issue | `flag get`, `flag list --feature`, `evaluate --identity`, `flag disable`, `api` |
| [`flagsmith-flag-migration`](skills/flagsmith-flag-migration/SKILL.md) | Inventory env-vars & competitor SDKs (LaunchDarkly, Unleash, PostHog, Statsig, Split) → idempotent provisioning → refactor → parity check | `feature list --include-archived`, `feature create`, `segment create`, `evaluate --test` |

### Experimentation, Targeting & Configuration
| Skill | Workflow Scope | Key Flagsmith CLI Commands |
| :--- | :--- | :--- |
| [`flagsmith-experiment-rollout`](skills/flagsmith-experiment-rollout/SKILL.md) | Plain-English hypothesis → offline variant validation → multivariate split → deterministic bucketing checks → 100% winner rollout | `feature create --variants`, `flag update --weight`, `evaluate --identity`, `api` |
| [`flagsmith-segment-targeting`](skills/flagsmith-segment-targeting/SKILL.md) | Nested `ALL`/`ANY`/`NONE` + `PERCENTAGE_SPLIT` rules → segment overrides → override priority ordering → multi-trait verification | `segment list/get/create/update`, `flag update --segment`, `flag reorder`, `evaluate --trait` |
| [`flagsmith-remote-config`](skills/flagsmith-remote-config/SKILL.md) | Typed dynamic config (`string`, `integer`, `boolean`, JSON) → offline validation → staged update → instant rollback card | `feature get`, `flag get/update --value --type`, `evaluate` |

### Environments, CI/CD & Governance
| Skill | Workflow Scope | Key Flagsmith CLI Commands |
| :--- | :--- | :--- |
| [`flagsmith-env-promotion`](skills/flagsmith-env-promotion/SKILL.md) | Cross-environment drift diff (`Development → Staging → Production`) → preview env cloning → confirmed promotion & rollback plan | `environment list/clone`, `flag list`, `flag update`, `evaluate` |
| [`flagsmith-ci-cd-gates`](skills/flagsmith-ci-cd-gates/SKILL.md) | Headless `FLAGSMITH_API_KEY` / `--no-input` auth → deploy assertions → PR flag snapshots → GitHub Actions workflow template | `config --no-input`, `evaluate --test`, `evaluate --js`, `flag list` |
| [`flagsmith-local-eval-bootstrap`](skills/flagsmith-local-eval-bootstrap/SKILL.md) | Server-side SDK keys → local-evaluation environment document → SSR/edge hydration state → offline fallback checks | `environment key list/create`, `environment document`, `evaluate --js` |
| [`flagsmith-project-onboarding`](skills/flagsmith-project-onboarding/SKILL.md) | Org/project creation with naming regex → `Development` binding → `.gitignore` secret hygiene → first-flag smoke test | `organisation list`, `project create`, `environment create`, `init`, `config` |
| [`flagsmith-audit-compliance`](skills/flagsmith-audit-compliance/SKILL.md) | Cross-env governance check → undocumented features, prod identity overrides, server key hygiene & audit logs → compliance report | `environment list`, `environment key list`, `feature list`, `flag list --identities`, `api` |

---

## Setup & Installation

### 1. Install Flagsmith CLI (`v2.0.0+`)

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/Flagsmith/flagsmith-cli/main/install.ps1 | iex
```

**macOS / Linux (Homebrew):**
```bash
brew install Flagsmith/tap/flagsmith
```

**Shell Script (macOS / Linux):**
```bash
curl -fsSL https://get.flagsmith.com | sh
```

### 2. Authenticate & Bind a Project

Log in against [app.flagsmith.com](https://app.flagsmith.com) (or set `--api-url` / `FLAGSMITH_API_URL` for a self-hosted instance) and bind your repository to `Development`:

```bash
flagsmith login
flagsmith init
```

`flagsmith init` creates a non-secret `flagsmith.json` linking your directory to a Flagsmith project and default environment.

### 3. Install Skills Into Your Agent

Install all 12 skills or pick individual self-contained skills via `npx skills`:

```bash
# Install the complete skillset
npx skills add KrishnaG-101/Flagsmith-Workflows-Skillset --all

# Install a single skill
npx skills add KrishnaG-101/Flagsmith-Workflows-Skillset --skill flagsmith-safe-rollout
```

Alternatively, copy any `skills/<skill-name>/` directory into `.agents/skills/` (project) or `~/.agents/skills/` (global), or add this repository in Claude Code via:

```bash
/plugin marketplace add KrishnaG-101/Flagsmith-Workflows-Skillset
```

---

## Production Safety Model

- **Non-production defaults:** Skills expect `flagsmith.json` to target `Development`, never `Production`.
- **Protected environment gates:** Any environment matching `prod`, `production`, `live`, or `main` triggers an explicit diff review and requires human confirmation before `--yes` or write mutations are executed.
- **Reversible operations:** Cleanup workflows use `flagsmith feature update --archive` only after code is merged and deployed, and rollout/promotion workflows emit single-command rollbacks alongside `flagsmith evaluate` verification checks.

---

## Validation

Validate all skill manifests, YAML frontmatter, line budgets, and relative links locally:

```bash
python scripts/validate_skills.py
```

---

## License

[Apache-2.0](LICENSE)
