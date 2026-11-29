#!/usr/bin/env python3
"""Summarize Flagsmith feature governance findings from CLI JSON exports."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load_list(path: str) -> list[dict[str, object]]:
    raw = Path(path).read_bytes()
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig")
    data = json.loads(text)
    return [i for i in data if isinstance(i, dict)] if isinstance(data, list) else []


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Flagsmith governance compliance.")
    parser.add_argument("--features", required=True)
    parser.add_argument("--prod-flags", required=True)
    args = parser.parse_args()

    features = load_list(args.features)
    prod = load_list(args.prod_flags)

    missing_desc = [str(f.get("name")) for f in features if not str(f.get("description") or "").strip()]
    prod_identity_overrides = [
        {"feature": f.get("feature"), "count": f.get("identity_overrides")}
        for f in prod
        if int(f.get("identity_overrides") or 0) > 0
    ]
    zero_code_refs = [
        str(f.get("feature"))
        for f in prod
        if int(f.get("code_references") or 0) == 0 and bool(f.get("enabled"))
    ]
    lifecycle_counts: dict[str, int] = {}
    for f in prod:
        stage = str(f.get("lifecycle_stage") or "unknown")
        lifecycle_counts[stage] = lifecycle_counts.get(stage, 0) + 1

    print(
        json.dumps(
            {
                "total_features": len(features),
                "missing_descriptions": missing_desc,
                "prod_identity_overrides": prod_identity_overrides,
                "enabled_without_code_refs": zero_code_refs,
                "lifecycle_breakdown": lifecycle_counts,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
