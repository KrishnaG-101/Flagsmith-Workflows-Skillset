#!/usr/bin/env python3
"""Validate typed Flagsmith remote config values and generate apply/rollback commands."""

from __future__ import annotations

import argparse
import json
import sys


def validate_value(kind: str, raw: str) -> tuple[str, str]:
    if kind == "integer":
        int(raw)
        return "integer", raw
    if kind == "boolean":
        lowered = raw.strip().lower()
        if lowered not in {"true", "false"}:
            raise ValueError(f"Boolean value must be 'true' or 'false', got {raw!r}")
        return "boolean", lowered
    if kind == "json":
        parsed = json.loads(raw)
        return "string", json.dumps(parsed, separators=(",", ":"))
    return "string", raw


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Flagsmith remote config value.")
    parser.add_argument("--type", choices=["string", "integer", "boolean", "json"], required=True)
    parser.add_argument("--value", required=True)
    parser.add_argument("--previous", default="")
    parser.add_argument("--feature", required=True)
    parser.add_argument("--env", default="Development")
    parser.add_argument("--env-key", default="<env_sdk_key>")
    args = parser.parse_args()

    try:
        cli_type, normalized = validate_value(args.type, args.value)
    except (ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1

    protected = any(t in args.env.lower() for t in ("prod", "live", "main"))
    apply_cmd = f"flagsmith flag update {args.feature} --enable --value {json.dumps(normalized)} --type {cli_type} -e {args.env_key} --yes"
    rollback_cmd = (
        f"flagsmith flag update {args.feature} --value {json.dumps(args.previous)} --type {cli_type} -e {args.env_key} --yes"
        if args.previous
        else f"flagsmith flag disable {args.feature} -e {args.env_key} --yes"
    )
    print(
        json.dumps(
            {
                "ok": True,
                "cli_type": cli_type,
                "normalized_value": normalized,
                "requires_human_approval": protected,
                "apply_command": apply_cmd,
                "rollback_command": rollback_cmd,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
