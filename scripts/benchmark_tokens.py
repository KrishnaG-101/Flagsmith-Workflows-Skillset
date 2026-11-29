#!/usr/bin/env python3
"""Measure token footprint across progressive disclosure tiers and --json/--jq outputs.

Uses a deterministic ~4 chars/token estimator (standard LLM BPE rule-of-thumb) so the
benchmark runs offline with zero external packages. Can also benchmark live CLI calls
when --live is passed against an authenticated Flagsmith workspace.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path


def est_tokens(text: str) -> int:
    """Estimate BPE tokens (~4 characters per token, minimum 1 for non-empty)."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def split_frontmatter(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    if len(lines) >= 3 and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return "\n".join(lines[: i + 1]), "\n".join(lines[i + 1 :])
    return "", text


def benchmark_skills(skills_root: Path) -> list[dict[str, int | str]]:
    rows: list[dict[str, int | str]] = []
    for sdir in sorted(p for p in skills_root.iterdir() if p.is_dir()):
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            continue
        raw = skill_md.read_text(encoding="utf-8")
        fm, body = split_frontmatter(raw)
        ref_tokens = sum(
            est_tokens(f.read_text(encoding="utf-8"))
            for f in (sdir / "references").glob("*.md")
        ) if (sdir / "references").is_dir() else 0
        rows.append(
            {
                "skill": sdir.name,
                "l1_tokens": est_tokens(fm),
                "l2_tokens": est_tokens(body),
                "l3_ref_tokens": ref_tokens,
                "lines": len(raw.splitlines()),
            }
        )
    return rows


def sample_payloads() -> list[tuple[str, str, str]]:
    """Representative Flagsmith API/CLI payloads showing raw JSON vs --jq projection."""
    raw_flags = json.dumps(
        [
            {
                "feature": f"feature_flag_{i:02d}",
                "type": "multivariate",
                "description": "Long audit description and rollout notes for engineering team",
                "enabled": (i % 3 == 0),
                "value": f"variant_{i % 2}",
                "segment_overrides": 1,
                "identity_overrides": 0,
                "code_references": 3,
                "lifecycle_stage": "active",
                "variants": [
                    {"id": 40500 + i, "value": "control", "weight": 50},
                    {"id": 40600 + i, "value": "treatment", "weight": 50},
                ],
            }
            for i in range(25)
        ],
        indent=2,
    )
    jq_flags = json.dumps(
        [
            {"name": f"feature_flag_{i:02d}", "enabled": (i % 3 == 0), "val": f"variant_{i % 2}"}
            for i in range(25)
        ]
    )

    raw_env_doc = json.dumps(
        {
            "id": 55,
            "api_key": "ser.REDACTED_EXAMPLE",
            "name": "Production",
            "allow_client_traits": True,
            "feature_states": [
                {
                    "id": 4100 + i,
                    "feature": {"id": 900 + i, "name": f"feature_flag_{i:02d}", "type": "STANDARD"},
                    "enabled": (i % 2 == 0),
                    "feature_state_value": None,
                    "multivariate_feature_state_values": [],
                }
                for i in range(20)
            ],
            "segments": [
                {
                    "id": 300 + s,
                    "name": f"segment_{s}",
                    "rules": [
                        {
                            "type": "ALL",
                            "conditions": [{"operator": "EQUAL", "property": "plan", "value": "pro"}],
                            "rules": [],
                        }
                    ],
                    "feature_states": [],
                }
                for s in range(10)
            ],
        },
        indent=2,
    )
    jq_env_doc = json.dumps(
        {"feature": "feature_flag_04", "enabled": True, "segments": ["segment_0", "segment_1"]}
    )
    return [
        ("flag list (25 flags) vs --jq projection", raw_flags, jq_flags),
        ("environment document vs --jq single-flag slice", raw_env_doc, jq_env_doc),
    ]


def run_live_comparison() -> list[tuple[str, str, str]]:
    """Run live read-only comparisons if user is authenticated with flagsmith CLI."""
    pairs = [
        (
            "live: flagsmith flag list --json vs --jq",
            ["flagsmith", "flag", "list", "--json"],
            ["flagsmith", "flag", "list", "--jq", "[.[] | {feature: .feature, enabled: .enabled, value: .value}]"],
        ),
        (
            "live: flagsmith feature list --json vs --jq",
            ["flagsmith", "feature", "list", "--json"],
            ["flagsmith", "feature", "list", "--jq", "[.[] | {name: .name, type: .type, enabled: .enabled}]"],
        ),
    ]
    results: list[tuple[str, str, str]] = []
    for label, raw_cmd, jq_cmd in pairs:
        r1 = subprocess.run(raw_cmd, capture_output=True, text=True, check=False)
        r2 = subprocess.run(jq_cmd, capture_output=True, text=True, check=False)
        if r1.returncode == 0 and r2.returncode == 0:
            results.append((label, r1.stdout, r2.stdout))
        else:
            results.append((f"{label} (skipped: {r1.stderr.strip() or 'not configured'})", "", ""))
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark Flagsmith skills & --jq token savings.")
    parser.add_argument("--live", action="store_true", help="Also run live flagsmith CLI comparisons.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    rows = benchmark_skills(repo_root / "skills")
    print("=== Progressive Disclosure Skill Token Budget ===")
    total_l1 = 0
    for r in rows:
        total_l1 += int(r["l1_tokens"])
        print(
            f"  {r['skill']:30s} | L1 (startup): {r['l1_tokens']:3d} tok | "
            f"L2 (SKILL.md, {r['lines']:3d} lines): {r['l2_tokens']:4d} tok | "
            f"L3 (refs, on-demand): {r['l3_ref_tokens']:4d} tok"
        )
    print(f"  Total startup discovery cost across {len(rows)} skills: ~{total_l1} tokens\n")

    print("=== CLI Output Token Savings (--json vs --jq) ===")
    comparisons = sample_payloads()
    if args.live:
        comparisons.extend(run_live_comparison())

    for label, raw_out, jq_out in comparisons:
        if not raw_out:
            print(f"  {label}")
            continue
        t_raw = est_tokens(raw_out)
        t_jq = est_tokens(jq_out)
        pct = ((t_raw - t_jq) / t_raw * 100.0) if t_raw else 0.0
        print(f"  {label}: {t_raw} tok -> {t_jq} tok ({pct:.1f}% reduction)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
