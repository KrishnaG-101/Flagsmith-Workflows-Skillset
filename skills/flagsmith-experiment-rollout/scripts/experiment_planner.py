#!/usr/bin/env python3
"""Offline dry-run planner for Flagsmith multivariate experiments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def parse_variants(raw_variants: list[str]) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    total = 0.0
    for entry in raw_variants:
        if "=" not in entry:
            raise ValueError(f"Expected variant=weight, got {entry!r}")
        key, raw_weight = entry.split("=", 1)
        weight = float(raw_weight)
        if weight < 0 or weight > 100:
            raise ValueError(f"Weight for {key!r} must be 0..100, got {weight}")
        total += weight
        key_clean = key.strip()
        items.append({"key": key_clean, "value": key_clean, "weight": weight})
    if len(items) < 2:
        raise ValueError("An experiment requires at least 2 variants (e.g. control=50 treatment=50)")
    if abs(total - 100.0) > 1e-6:
        raise ValueError(f"Variant weights must sum to 100, got {total}")
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description="Plan and validate Flagsmith experiment configs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="Validate variants and emit dry-run commands.")
    p_plan.add_argument("--feature", required=True)
    p_plan.add_argument("--hypothesis", required=True)
    p_plan.add_argument("--variants", nargs="+", required=True)
    p_plan.add_argument("--env-key", default="<target_env_key>")
    p_plan.add_argument("--out-variants", default="")

    args = parser.parse_args()
    try:
        variants = parse_variants(args.variants)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1

    if args.out_variants:
        Path(args.out_variants).write_text(json.dumps(variants, indent=2) + "\n", encoding="utf-8")

    weights_cli = " ".join(f"--weight {v['key']}={v['weight']:g}" for v in variants)
    winner_hint = variants[1]["key"]
    loser_hint = variants[0]["key"]

    summary = {
        "ok": True,
        "feature": args.feature,
        "hypothesis": args.hypothesis,
        "variants": variants,
        "dry_run_commands": {
            "create_feature": f'flagsmith feature create {args.feature} --description "{args.hypothesis}" --variants @{args.out_variants or "variants.json"}',
            "enable_split": f"flagsmith flag update {args.feature} --enable {weights_cli} -e {args.env_key}",
            "promote_winner_example": f"flagsmith flag update {args.feature} --weight {winner_hint}=100 --weight {loser_hint}=0 -e {args.env_key}",
            "rollback": f"flagsmith flag disable {args.feature} -e {args.env_key}",
        },
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
