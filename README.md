# Flagsmith Workflows Skillset

Portable, token-efficient **Agent Skills** (`agentskills.io` / `skills.sh` compatible) that guide coding agents through **complete end-to-end Flagsmith CLI v2+ workflows** — from safe feature rollouts and A/B experiments to incident kill-switches, flag debt cleanup, and provider migrations.

Built for **Toggle Wars: The Flagsmith Experimentation Hackathon (Track 4 — Flagsmith Agent Skills)** and designed to run on **Antigravity**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini CLI**, and **Codex**.

---

## Included End-to-End Skills

| Skill | Workflow Scope | Key Flagsmith CLI Commands | Built-In Safety Guardrails |
| :--- | :--- | :--- | :--- |
| [`flagsmith-safe-rollout`](skills/flagsmith-safe-rollout/SKILL.md) | Feature creation → defensive SDK code → local evaluation → canary segment rollout → prod approval → rollback | `auth status`, `config`, `environment list`, `feature create`, `segment create`, `flag enable/update`, `evaluate --test` | Environment classification (`PROTECTED` on prod), weight sum validation, explicit human approval gate, 1-command rollback |
| [`flagsmith-debt-cleanup`](skills/flagsmith-debt-cleanup/SKILL.md) | Stale/orphaned audit → dead-code unwrapping → test verification → `gh pr create` → post-deploy archive | `feature list --jq`, `flag list --jq`, `flag list --feature`, `feature update --archive` | Protects long-lived/kill-switch flags, reversible `--archive` (never hard delete), blocks archiving before PR merge/deploy |
| [`flagsmith-incident-triage`](skills/flagsmith-incident-triage/SKILL.md) | Symptom/git trace → live state & override inspection → `evaluate` reproduction → kill-switch → incident issue | `flag get`, `flag list --feature`, `evaluate --identity`, `flag disable`, `flag delete --segment`, `environment document --jq`, `api` | Pre-mitigation snapshot, explicit human approval before prod kill-switch, post-mitigation `evaluate` check, restore command |
| [`flagsmith-experiment-rollout`](skills/flagsmith-experiment-rollout/SKILL.md) | Plain-English hypothesis → offline variant dry-run → multivariate split → deterministic bucketing → 100% winner rollout | `feature create --variants`, `flag update --weight`, `segment create`, `evaluate --identity`, `api .../experiments/` | Offline variant split validation (`sum == 100`), approval gate before provisioning and before prod winner promotion |
| [`flagsmith-flag-migration`](skills/flagsmith-flag-migration/SKILL.md) | Inventory env-vars & competitor SDKs → idempotent Flagsmith provisioning → defensive refactor → parity check | `feature list --include-archived`, `feature create`, `segment create`, `flag enable/update`, `evaluate --test` | Duplicate-safe provisioning, stages in Development first, preserves legacy fallback defaults until prod parity verified |

---

## Setup Steps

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

Create a free account at [app.flagsmith.com](https://app.flagsmith.com) (or point `--api-url` / `FLAGSMITH_API_URL` at a self-hosted instance), then run:

```bash
flagsmith login
flagsmith init
```

`flagsmith init` writes a non-secret `flagsmith.json` binding your directory to an organisation, project, and default environment.

### 3. Install These Skills Into Your Agent

Using `npx skills` (`skills.sh`):
```bash
# Install all 5 skills
npx skills add KrishnaG-101/Flagsmith-Workflows-Skillset --all

# Or install a single self-contained skill
npx skills add KrishnaG-101/Flagsmith-Workflows-Skillset --skill flagsmith-safe-rollout
```

Or copy any `skills/<skill-name>/` directory into `.agents/skills/` (workspace) or `~/.agents/skills/` (global). Claude Code users can also add this repository via `/plugin marketplace add KrishnaG-101/Flagsmith-Workflows-Skillset` (configured in `.claude-plugin/marketplace.json`).

---

## How Flagsmith Was Used & Architecture

1. **CLI-First Execution (`Flagsmith/flagsmith-cli` v2.0.0):** Every skill drives the next-generation Go CLI (`feature`, `flag`, `segment`, `environment`, `evaluate`, `api`, `auth`, `config`, `init`) rather than brittle manual dashboard clicks.
2. **3-Tier Progressive Disclosure:**
   - **Level 1 (Discovery):** Compact YAML frontmatter (`name` + third-person `description` triggers).
   - **Level 2 (Instructions):** Concise `<110`-line `SKILL.md` workflows.
   - **Level 3 (On-Demand):** Detailed JSON schemas & SDK snippets in `references/`, templates in `assets/`, and zero-dependency Python 3 helpers in `scripts/`.
3. **Production Safety Model:**
   - Environment protection checks flag `Production` / `prod` / `live` / `main` environments before any write.
   - Mandatory human-in-the-loop approval gates precede production mutations and experiment provisioning.
   - Reversible actions (`--archive` over `delete`, ready-to-run rollback commands, post-change `flagsmith evaluate` verification).

---

## Token-Efficiency Benchmarks

Run the built-in validator and token estimator anytime:

```bash
python scripts/validate_skills.py
python scripts/benchmark_tokens.py
# Or include live authenticated Flagsmith CLI comparisons:
python scripts/benchmark_tokens.py --live
```

Observed output from `python scripts/benchmark_tokens.py --live`:

- **Total Level 1 startup discovery footprint (all 5 skills):** `~850 tokens` (`157–187` tokens/skill)
- **Level 2 activated `SKILL.md` footprint:** `896–1,306 tokens` (`77–106` lines/skill)
- **CLI `--json --jq` output reduction:**
  - `flag list` (25-flag simulated workspace): `3,236 tokens → 417 tokens` (**87.1% reduction**)
  - `environment document` single-flag slice: `2,116 tokens → 22 tokens` (**99.0% reduction**)
  - Live Flagsmith Cloud (`flag list` / `feature list`): **75.4% – 81.2% reduction** even on a single-feature project

---

## Verification & Testing

- **Tested Agent & Model:** Antigravity IDE with **Gemini 4 Hydrogen (High)**
- **Spec Validation:** Verified via `python scripts/validate_skills.py` (checks `agentskills.io` frontmatter rules, directory matching, `<500`-line limit, third-person descriptions, and relative links).

---

## License

[Apache-2.0](LICENSE)
