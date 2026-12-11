from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
REGISTRY_PATH = SKILLS_DIR / "registry.json"


def parse_frontmatter(text: str, path: Path) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        raise SystemExit(f"{path}: missing YAML frontmatter")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line or line.startswith(" "):
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip('"')
    return fields


def main() -> None:
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    entries = registry.get("skills", [])
    if len(entries) != 3:
        raise SystemExit("skills/registry.json must contain exactly three skills")

    expected_tools: set[str] = set()
    for entry in entries:
        name = entry["name"]
        entrypoint = SKILLS_DIR / entry["entrypoint"]
        openai_yaml = SKILLS_DIR / name / "agents" / "openai.yaml"
        if not entrypoint.is_file() or not openai_yaml.is_file():
            raise SystemExit(f"{name}: missing SKILL.md or agents/openai.yaml")
        text = entrypoint.read_text(encoding="utf-8")
        if "TODO" in text:
            raise SystemExit(f"{name}: unfinished TODO remains")
        frontmatter = parse_frontmatter(text, entrypoint)
        if frontmatter.get("name") != name:
            raise SystemExit(f"{name}: frontmatter name does not match directory")
        description = frontmatter.get("description", "")
        if not description.startswith("Use when "):
            raise SystemExit(f"{name}: description must start with 'Use when '")
        if entry.get("version") != "0.1.0" or entry.get("status") != "prototype":
            raise SystemExit(f"{name}: registry version/status mismatch")
        tools = entry.get("mcp_tools", [])
        if not tools:
            raise SystemExit(f"{name}: no MCP tool declared")
        expected_tools.update(tools)

    if expected_tools != {"jd_judgment", "mock_interview", "project_deep_dive"}:
        raise SystemExit(f"unexpected MCP tool registry: {sorted(expected_tools)}")
    print("Validated 3 skills and exactly 3 MCP tool mappings.")


if __name__ == "__main__":
    main()
