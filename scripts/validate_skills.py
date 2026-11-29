#!/usr/bin/env python3
"""Validate all Flagsmith Agent Skills against the agentskills.io specification."""

from __future__ import annotations

import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
MAX_NAME_LEN = 64
MAX_DESC_LEN = 1024
MAX_COMPAT_LEN = 500
MAX_BODY_LINES = 500


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Parse simple YAML frontmatter from SKILL.md without external dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---'")

    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'")

    data: dict[str, object] = {}
    current_map: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("  ") and current_map is not None:
            if ":" not in raw:
                raise ValueError(f"Invalid nested YAML line: {raw!r}")
            k, v = raw.strip().split(":", 1)
            nested = data[current_map]
            assert isinstance(nested, dict)
            nested[k.strip()] = v.strip().strip('"').strip("'")
            continue
        current_map = None
        if ":" not in raw:
            raise ValueError(f"Invalid YAML line: {raw!r}")
        k, v = raw.split(":", 1)
        key = k.strip()
        val = v.strip()
        if not val:
            data[key] = {}
            current_map = key
        else:
            data[key] = val.strip('"').strip("'")

    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def validate_skill(skill_dir: Path) -> list[str]:
    """Return a list of validation errors for one skill directory."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_dir.name}: missing SKILL.md"]

    content = skill_md.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(content)
    except ValueError as exc:
        return [f"{skill_dir.name}: {exc}"]

    name = fm.get("name")
    if not isinstance(name, str) or not name:
        errors.append(f"{skill_dir.name}: missing required 'name'")
    else:
        if len(name) > MAX_NAME_LEN:
            errors.append(f"{skill_dir.name}: name exceeds {MAX_NAME_LEN} chars")
        if not NAME_RE.match(name):
            errors.append(f"{skill_dir.name}: invalid name {name!r} (lowercase alphanumeric + single hyphens)")
        if name != skill_dir.name:
            errors.append(f"{skill_dir.name}: frontmatter name {name!r} != directory name {skill_dir.name!r}")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{skill_dir.name}: missing required 'description'")
    else:
        if len(desc) > MAX_DESC_LEN:
            errors.append(f"{skill_dir.name}: description exceeds {MAX_DESC_LEN} chars ({len(desc)})")
        if "<" in desc or ">" in desc:
            errors.append(f"{skill_dir.name}: description must not contain XML tags")
        lowered = desc.lower()
        if re.search(r"\b(i can|i will|you can|we can)\b", lowered):
            errors.append(f"{skill_dir.name}: description should be written in third person")

    compat = fm.get("compatibility")
    if isinstance(compat, str) and len(compat) > MAX_COMPAT_LEN:
        errors.append(f"{skill_dir.name}: compatibility exceeds {MAX_COMPAT_LEN} chars")

    body_lines = body.splitlines()
    if len(body_lines) > MAX_BODY_LINES:
        errors.append(f"{skill_dir.name}: SKILL.md body is {len(body_lines)} lines (max {MAX_BODY_LINES})")

    for match in LINK_RE.finditer(content):
        target = match.group(1).strip()
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target_path = target.split("#", 1)[0]
        if target_path and not (skill_dir / target_path).exists():
            errors.append(f"{skill_dir.name}: broken relative link {target!r}")

    return errors


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    skills_root = repo_root / "skills"
    if not skills_root.is_dir():
        print("ERROR: skills/ directory not found", file=sys.stderr)
        return 1

    skill_dirs = sorted(p for p in skills_root.iterdir() if p.is_dir())
    if not skill_dirs:
        print("ERROR: no skill directories found under skills/", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    print(f"Validating {len(skill_dirs)} skills in {skills_root}...")
    for sdir in skill_dirs:
        errs = validate_skill(sdir)
        if errs:
            all_errors.extend(errs)
            print(f"  [FAIL] {sdir.name}")
            for e in errs:
                print(f"         - {e}")
        else:
            lines = len((sdir / "SKILL.md").read_text(encoding="utf-8").splitlines())
            print(f"  [PASS] {sdir.name} ({lines} lines)")

    if all_errors:
        print(f"\nValidation failed with {len(all_errors)} error(s).", file=sys.stderr)
        return 1
    print("\nAll skills passed agentskills.io validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
