#!/usr/bin/env python3
"""Scan a repository for homegrown and competitor feature flags for Flagsmith migration."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".context"}

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("env_var", re.compile(r"""(?:process\.env\.|os\.environ(?:\.get)?\(|os\.getenv\()["']?((?:FEATURE|FF|ENABLE)_[A-Z0-9_]+)["']?""")),
    ("launchdarkly", re.compile(r"""(?:variation|boolVariation|stringVariation|jsonVariation)\(\s*["']([a-zA-Z0-9_.-]+)["']""")),
    ("unleash", re.compile(r"""(?:isEnabled|getVariant)\(\s*["']([a-zA-Z0-9_.-]+)["']""")),
    ("posthog", re.compile(r"""(?:isFeatureEnabled|getFeatureFlag|get_feature_flag)\(\s*["']([a-zA-Z0-9_.-]+)["']""")),
    ("statsig", re.compile(r"""(?:checkGate|check_gate|getConfig|get_experiment)\([^,]+,\s*["']([a-zA-Z0-9_.-]+)["']""")),
    ("split", re.compile(r"""getTreatment\([^,]+,\s*["']([a-zA-Z0-9_.-]+)["']""")),
]


def normalize_flag_name(raw: str) -> str:
    cleaned = re.sub(r"^(?:FEATURE|FF|ENABLE)_", "", raw)
    return re.sub(r"[^a-z0-9_]+", "_", cleaned.lower()).strip("_")


def scan(repo: Path) -> dict[str, object]:
    found: dict[tuple[str, str], dict[str, object]] = {}

    for path in repo.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".zip", ".exe", ".pdf"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        rel = str(path.relative_to(repo))
        for lineno, line in enumerate(text.splitlines(), 1):
            for provider, regex in PATTERNS:
                for match in regex.finditer(line):
                    raw_key = match.group(1)
                    key = (provider, raw_key)
                    entry = found.setdefault(
                        key,
                        {
                            "legacy_key": raw_key,
                            "suggested_flagsmith_name": normalize_flag_name(raw_key),
                            "provider": provider,
                            "occurrences": 0,
                            "locations": [],
                        },
                    )
                    entry["occurrences"] = int(entry["occurrences"]) + 1
                    locs = entry["locations"]
                    assert isinstance(locs, list)
                    if len(locs) < 5:
                        locs.append(f"{rel}:{lineno}")

    items = sorted(found.values(), key=lambda x: (str(x["provider"]), str(x["legacy_key"])))
    return {
        "total_unique_flags": len(items),
        "providers_detected": sorted({str(i["provider"]) for i in items}),
        "inventory": items,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory legacy or competitor feature flags.")
    parser.add_argument("--repo", default=".", help="Repository root to scan")
    args = parser.parse_args()

    print(json.dumps(scan(Path(args.repo).resolve()), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
