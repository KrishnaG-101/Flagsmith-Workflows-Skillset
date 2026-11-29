#!/usr/bin/env python3
"""Compare two Flagsmith environment flag exports and emit promotion + rollback commands."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_flags(path: str) -> dict[str, dict[str, object]]:
    raw = Path(path).read_bytes()
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig")
    items = json.loads(text)
    if not isinstance(items, list):
        return {}
    return {str(i["feature"]): i for i in items if isinstance(i, dict) and "feature" in i}


def build_update_cmd(feature: str, state: dict[str, object], env_key: str) -> str:
    parts = ["flagsmith", "flag", "update", feature]
    parts.append("--enable" if state.get("enabled") else "--disable")
    val = state.get("value")
    if val is not None:
        parts.extend(["--value", json.dumps(str(val))])
    variants = state.get("variants") or []
    if isinstance(variants, list):
        for v in variants:
            if isinstance(v, dict) and v.get("weight") is not None:
                ref = v.get("key") or v.get("id")
                if ref is not None:
                    parts.extend(["--weight", f"{ref}={v['weight']}"])
    parts.extend(["-e", env_key, "--yes"])
    return " ".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description="Diff two Flagsmith environments.")
    parser.add_argument("--source", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--target-env", default="Target")
    parser.add_argument("--target-key", default="<target_env_key>")
    parser.add_argument("--feature", default="", help="Optional single feature to filter.")
    args = parser.parse_args()

    src = load_flags(args.source)
    dst = load_flags(args.target)
    protected = any(t in args.target_env.lower() for t in ("prod", "live", "main"))

    diffs: list[dict[str, object]] = []
    for name in sorted(src):
        if args.feature and name != args.feature:
            continue
        s = src[name]
        d = dst.get(name)
        if d is None:
            diffs.append({"feature": name, "reason": "missing_in_target", "apply": build_update_cmd(name, s, args.target_key)})
            continue
        changed = (
            s.get("enabled") != d.get("enabled")
            or s.get("value") != d.get("value")
            or s.get("variants") != d.get("variants")
            or s.get("segment_overrides") != d.get("segment_overrides")
        )
        if changed:
            diffs.append(
                {
                    "feature": name,
                    "source": {"enabled": s.get("enabled"), "value": s.get("value"), "segment_overrides": s.get("segment_overrides")},
                    "target": {"enabled": d.get("enabled"), "value": d.get("value"), "segment_overrides": d.get("segment_overrides")},
                    "apply_command": build_update_cmd(name, s, args.target_key),
                    "rollback_command": build_update_cmd(name, d, args.target_key),
                }
            )

    print(
        json.dumps(
            {
                "target_env": args.target_env,
                "requires_human_approval": protected,
                "drift_count": len(diffs),
                "diffs": diffs,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
