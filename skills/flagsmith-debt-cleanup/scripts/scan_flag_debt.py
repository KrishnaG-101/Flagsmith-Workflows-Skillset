#!/usr/bin/env python3
"""Cross-reference Flagsmith features/states with codebase references and git age."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
from pathlib import Path

PERMANENT_HINTS = ("permanent", "kill-switch", "kill_switch", "long-lived", "remote-config", "ops")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".context"}


def load_json(path: str | None) -> list[dict[str, object]]:
    if not path:
        return []
    p = Path(path)
    if not p.is_file():
        return []
    raw = p.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig")
    data = json.loads(text)
    return data if isinstance(data, list) else []


def git_last_touch(repo: Path, needle: str) -> str | None:
    res = subprocess.run(
        ["git", "-C", str(repo), "log", "-1", "--format=%cs", "-S", needle],
        capture_output=True,
        text=True,
        check=False,
    )
    val = res.stdout.strip()
    return val if res.returncode == 0 and val else None


def find_code_refs(repo: Path, needle: str) -> list[str]:
    hits: list[str] = []
    for path in repo.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() in {".png", ".jpg", ".zip", ".exe", ".pdf"}:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if needle in line:
                hits.append(f"{path.relative_to(repo)}:{lineno}")
                if len(hits) >= 20:
                    return hits
    return hits


def classify(feature: dict[str, object], prod_state: dict[str, object] | None, refs: list[str], age_days: int | None, stale_days: int) -> str:
    name = str(feature.get("name", ""))
    desc = str(feature.get("desc") or feature.get("description") or "").lower()
    if any(hint in name.lower() or hint in desc for hint in PERMANENT_HINTS):
        return "LONG_LIVED_SKIP"
    if feature.get("archived") or feature.get("is_archived"):
        return "ALREADY_ARCHIVED"
    if not refs:
        return "ORPHANED_IN_FLAGSMITH"
    if age_days is not None and age_days >= stale_days and prod_state is not None:
        return "STALE_CANDIDATE"
    return "ACTIVE"


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Flagsmith flag debt in a repository.")
    parser.add_argument("--features", required=True, help="JSON list from `flagsmith feature list --jq ...`")
    parser.add_argument("--prod-flags", default="", help="JSON list from `flagsmith flag list --jq ...`")
    parser.add_argument("--repo", default=".", help="Repository path to scan")
    parser.add_argument("--stale-days", type=int, default=30)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    features = load_json(args.features)
    prod_map = {str(item.get("feature")): item for item in load_json(args.prod_flags)}
    today = dt.date.today()

    report: list[dict[str, object]] = []
    for feat in features:
        name = str(feat.get("name", ""))
        if not name:
            continue
        refs = find_code_refs(repo, name)
        last_touch = git_last_touch(repo, name)
        age_days = None
        if last_touch:
            try:
                age_days = (today - dt.date.fromisoformat(last_touch)).days
            except ValueError:
                age_days = None
        prod = prod_map.get(name)
        status = classify(feat, prod, refs, age_days, args.stale_days)
        report.append(
            {
                "name": name,
                "status": status,
                "prod_enabled": prod.get("enabled") if prod else None,
                "code_refs_count": len(refs),
                "sample_refs": refs[:5],
                "last_git_touch": last_touch,
                "age_days": age_days,
            }
        )

    print(json.dumps({"stale_days_threshold": args.stale_days, "flags": report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
