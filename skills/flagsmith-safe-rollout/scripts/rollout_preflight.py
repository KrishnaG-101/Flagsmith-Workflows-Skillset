#!/usr/bin/env python3
"""Pre-flight validator, rule builder, and rollback-plan generator for safe rollouts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROTECTED_ENV_TOKENS = ("prod", "production", "live", "main")


def is_protected_env(env_name: str) -> bool:
    lowered = env_name.strip().lower()
    return any(token == lowered or token in lowered.split("-") or token in lowered.split("_") for token in PROTECTED_ENV_TOKENS)


def build_rules_json(trait: str | None, value: str | None, percentage: int | None) -> dict[str, object]:
    conditions: list[dict[str, object]] = []
    if trait and value is not None:
        conditions.append({"operator": "EQUAL", "property": trait, "value": value})
    if percentage is not None:
        if not 0 <= percentage <= 100:
            raise ValueError(f"Percentage must be between 0 and 100, got {percentage}")
        conditions.append({"operator": "PERCENTAGE_SPLIT", "property": "", "value": str(percentage)})
    if not conditions:
        raise ValueError("Provide --trait/--value and/or --percentage to build segment rules")
    return {"type": "ALL", "rules": [], "conditions": conditions}


def validate_weights(weights: list[str]) -> dict[str, float]:
    parsed: dict[str, float] = {}
    for item in weights:
        if "=" not in item:
            raise ValueError(f"Invalid weight {item!r}; expected key=percentage")
        key, raw_pct = item.split("=", 1)
        pct = float(raw_pct)
        if pct < 0 or pct > 100:
            raise ValueError(f"Weight for {key!r} out of range: {pct}")
        parsed[key.strip()] = pct
    total = sum(parsed.values())
    if abs(total - 100.0) > 1e-6:
        raise ValueError(f"Variant weights must sum to 100.0, got {total}")
    return parsed


def cmd_plan(args: argparse.Namespace) -> int:
    protected = is_protected_env(args.env)
    env_flag = f"-e {args.env_key}" if args.env_key else "-e <env_sdk_key>"

    if args.weights:
        try:
            parsed = validate_weights(args.weights)
        except ValueError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}))
            return 1
        weight_args = " ".join(f"--weight {k}={v:g}" for k, v in parsed.items())
        apply_cmd = f"flagsmith flag update {args.feature} {weight_args} {env_flag}"
        rollback_cmd = f"flagsmith flag disable {args.feature} {env_flag}"
    elif args.action == "enable":
        seg = f" --segment {args.segment}" if args.segment else ""
        apply_cmd = f"flagsmith flag enable {args.feature}{seg} {env_flag}"
        rollback_cmd = (
            f"flagsmith flag delete {args.feature}{seg} {env_flag}"
            if args.segment
            else f"flagsmith flag disable {args.feature} {env_flag}"
        )
    else:
        apply_cmd = f"flagsmith flag disable {args.feature} {env_flag}"
        rollback_cmd = f"flagsmith flag enable {args.feature} {env_flag}"

    report = {
        "ok": True,
        "feature": args.feature,
        "environment": args.env,
        "protected_env": protected,
        "requires_human_approval": protected,
        "apply_command": apply_cmd,
        "rollback_command": rollback_cmd,
        "verify_command": f"flagsmith evaluate {args.feature} {env_flag} --jq '{{enabled: .enabled, value: .value}}'",
    }
    print(json.dumps(report, indent=2))
    return 0


def cmd_rules(args: argparse.Namespace) -> int:
    try:
        payload = build_rules_json(args.trait, args.value, args.percentage)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1
    out = json.dumps(payload, indent=2)
    if args.out:
        Path(args.out).write_text(out + "\n", encoding="utf-8")
    else:
        print(out)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe rollout pre-flight helper for Flagsmith CLI.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="Validate rollout parameters and emit apply/rollback plan.")
    p_plan.add_argument("--feature", required=True)
    p_plan.add_argument("--env", required=True)
    p_plan.add_argument("--env-key", default="")
    p_plan.add_argument("--action", choices=["enable", "disable"], default="enable")
    p_plan.add_argument("--segment", default="")
    p_plan.add_argument("--weights", nargs="*", default=[])
    p_plan.set_defaults(func=cmd_plan)

    p_rules = sub.add_parser("rules", help="Generate Flagsmith segment rules JSON.")
    p_rules.add_argument("--trait", default=None)
    p_rules.add_argument("--value", default=None)
    p_rules.add_argument("--percentage", type=int, default=None)
    p_rules.add_argument("--out", default="")
    p_rules.set_defaults(func=cmd_rules)

    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
