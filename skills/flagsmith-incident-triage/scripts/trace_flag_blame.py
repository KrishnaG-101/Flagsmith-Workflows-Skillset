#!/usr/bin/env python3
"""Trace Flagsmith SDK flag references and recent git changes near a symptom keyword."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".context"}
FLAG_CALL_RE = re.compile(
    r"""(?:hasFeature|has_feature|isFeatureEnabled|is_feature_enabled|getValue|get_feature_value|getFeatureValue|useFlags)\(\s*["']([a-zA-Z0-9_.-]+)["']"""
)


def scan_repo(repo: Path, query: str) -> dict[str, object]:
    q_lower = query.lower()
    flag_hits: dict[str, list[str]] = {}
    query_files: list[str] = []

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
        file_matches_query = q_lower in rel.lower() or q_lower in text.lower()
        if file_matches_query and len(query_files) < 15:
            query_files.append(rel)

        for lineno, line in enumerate(text.splitlines(), 1):
            for match in FLAG_CALL_RE.finditer(line):
                flag = match.group(1)
                entries = flag_hits.setdefault(flag, [])
                if file_matches_query or q_lower in flag.lower():
                    entries.insert(0, f"{rel}:{lineno} [query-match]")
                elif len(entries) < 8:
                    entries.append(f"{rel}:{lineno}")

    git_recent = subprocess.run(
        ["git", "-C", str(repo), "log", "-n", "8", "--oneline"],
        capture_output=True,
        text=True,
        check=False,
    )
    commits = git_recent.stdout.strip().splitlines() if git_recent.returncode == 0 else []

    ranked = sorted(
        (
            {
                "flag": flag,
                "priority_matches": sum(1 for r in refs if "[query-match]" in r),
                "locations": refs[:5],
            }
            for flag, refs in flag_hits.items()
        ),
        key=lambda item: (-int(item["priority_matches"]), str(item["flag"])),
    )

    return {
        "query": query,
        "matching_files": query_files[:10],
        "candidate_flags": ranked[:15],
        "recent_commits": commits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Trace candidate Flagsmith flags for incident triage.")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--query", required=True, help="Error message, route, component, or symptom keyword.")
    args = parser.parse_args()

    result = scan_repo(Path(args.repo).resolve(), args.query)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
