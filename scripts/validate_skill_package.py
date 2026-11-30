#!/usr/bin/env python3
"""Validate one skill directory before packaging, install, sync, or presentation."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


MAX_DESCRIPTION_LENGTH = 1024
MAX_NAME_LENGTH = 64
MAX_COMPATIBILITY_LENGTH = 500
ALLOWED_FRONTMATTER_PROPERTIES = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---(?:\n|$)", re.S)
BLOCK_SCALAR_RE = re.compile(
    r"^(?P<style>[|>])(?:(?P<chomp>[+-])(?P<indent1>[1-9])?|(?P<indent2>[1-9])(?P<chomp2>[+-])?)?$"
)
RESOURCE_DIRS = ("references", "scripts", "assets", "agents")
PACKAGE_WARNING_NAMES = {"__pycache__", ".DS_Store", "node_modules"}


_DOUBLE_QUOTE_ESCAPES = {
    "0": "\0",
    "a": "\a",
    "b": "\b",
    "t": "\t",
    "\t": "\t",
    "n": "\n",
    "v": "\v",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    " ": " ",
    '"': '"',
    "/": "/",
    "\\": "\\",
    "N": "\u0085",
    "_": "\u00a0",
    "L": "\u2028",
    "P": "\u2029",
}


def _decode_double_quoted(inner: str) -> str:
    out: list[str] = []
    index = 0
    length = len(inner)
    while index < length:
        ch = inner[index]
        if ch != "\\" or index + 1 >= length:
            out.append(ch)
            index += 1
            continue
        nxt = inner[index + 1]
        if nxt in _DOUBLE_QUOTE_ESCAPES:
            out.append(_DOUBLE_QUOTE_ESCAPES[nxt])
            index += 2
        elif nxt == "x" and index + 4 <= length:
            try:
                out.append(chr(int(inner[index + 2 : index + 4], 16)))
                index += 4
            except ValueError:
                out.append(ch)
                index += 1
        elif nxt == "u" and index + 6 <= length:
            try:
                out.append(chr(int(inner[index + 2 : index + 6], 16)))
                index += 6
            except ValueError:
                out.append(ch)
                index += 1
        elif nxt == "U" and index + 10 <= length:
            try:
                out.append(chr(int(inner[index + 2 : index + 10], 16)))
                index += 10
            except ValueError:
                out.append(ch)
                index += 1
        else:
            out.append(ch)
            index += 1
    return "".join(out)


def normalize_scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return _decode_double_quoted(value[1:-1])
    return value


def decode_block_scalar(
    raw_lines: list[str],
    style: str,
    chomp: str,
    explicit_indent: int | None,
) -> str:
    if explicit_indent is not None:
        indent = explicit_indent
    else:
        first_content = next((line for line in raw_lines if line.strip(" ") != ""), None)
        if first_content is None:
            return "\n" * len(raw_lines) if chomp == "+" else ""
        indent = len(first_content) - len(first_content.lstrip(" "))

    stripped: list[str] = []
    for line in raw_lines:
        if line.strip(" ") == "" and len(line) <= indent:
            stripped.append("")
        elif line.startswith(" " * indent):
            stripped.append(line[indent:])
        else:
            stripped.append(line.lstrip(" "))

    end = len(stripped)
    while end > 0 and stripped[end - 1] == "":
        end -= 1
    content = stripped[:end]
    trailing_empty = len(stripped) - end
    if not content:
        return "\n" * len(stripped) if chomp == "+" else ""

    if style == "|":
        body = "\n".join(content)
    else:
        parts: list[str] = []
        empty_run = 0
        prev_more_indented = False
        for line in content:
            if line == "":
                empty_run += 1
                continue
            more_indented = line[0] in {" ", "\t"}
            if not parts:
                parts.append("\n" * empty_run + line)
                empty_run = 0
            elif empty_run > 0:
                newlines = empty_run + 1 if (prev_more_indented or more_indented) else empty_run
                parts.append("\n" * newlines + line)
                empty_run = 0
            else:
                parts.append(("\n" if (prev_more_indented or more_indented) else " ") + line)
            prev_more_indented = more_indented
        body = "".join(parts)

    if chomp == "-":
        return body
    if chomp == "+":
        return body + "\n" * (1 + trailing_empty)
    return body + "\n"


def collect_block(
    lines: list[str],
    start: int,
    style: str = ">",
    chomp: str = "-",
    explicit_indent: int | None = None,
) -> tuple[str, int]:
    collected: list[str] = []
    index = start
    while index < len(lines):
        line = lines[index]
        if line and not line.startswith(" "):
            break
        collected.append(line)
        index += 1
    return decode_block_scalar(collected, style=style, chomp=chomp, explicit_indent=explicit_indent), index


def parse_frontmatter(skill_md: Path) -> tuple[dict[str, str], list[str], list[str]]:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, [], ["SKILL.md is missing a valid YAML frontmatter block"]

    values: dict[str, str] = {}
    keys: list[str] = []
    errors: list[str] = []
    lines = match.group(1).replace("\r\n", "\n").split("\n")
    index = 0

    while index < len(lines):
        line = lines[index]
        if not line:
            index += 1
            continue
        if line.startswith(" "):
            errors.append(f"unexpected indented frontmatter line: {line!r}")
            index += 1
            continue
        if ":" not in line:
            errors.append(f"invalid frontmatter line: {line!r}")
            index += 1
            continue

        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        keys.append(key)

        block_match = BLOCK_SCALAR_RE.match(value)
        if block_match:
            style = block_match.group("style")
            chomp = block_match.group("chomp") or block_match.group("chomp2") or ""
            indent_raw = block_match.group("indent1") or block_match.group("indent2")
            explicit_indent = int(indent_raw) if indent_raw else None
            parsed, index = collect_block(
                lines, index + 1, style=style, chomp=chomp, explicit_indent=explicit_indent
            )
            values[key] = parsed
            continue
        if value == "" and index + 1 < len(lines) and lines[index + 1].startswith(" "):
            parsed, index = collect_block(lines, index + 1, style=">", chomp="-")
            values[key] = parsed
            continue

        values[key] = normalize_scalar(value)
        index += 1

    duplicates = sorted({key for key in keys if keys.count(key) > 1})
    for key in duplicates:
        errors.append(f"duplicate frontmatter key: {key}")

    return values, keys, errors


def validate_agents_openai(path: Path) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    required = ("interface:", "display_name:", "short_description:", "default_prompt:")
    return [f"agents/openai.yaml missing {key}" for key in required if key not in text]


def validate_python_scripts(scripts_dir: Path) -> list[str]:
    if not scripts_dir.exists() or not scripts_dir.is_dir():
        return []

    errors: list[str] = []
    for script in sorted(scripts_dir.rglob("*.py")):
        try:
            compile(script.read_text(encoding="utf-8", errors="replace"), str(script), "exec")
        except SyntaxError as error:
            errors.append(f"{script.relative_to(scripts_dir.parent)} failed syntax check: {error.msg}")
    return errors


def package_warnings(skill_dir: Path, package_mode: bool) -> list[str]:
    warnings: list[str] = []
    for path in sorted(skill_dir.rglob("*")):
        if any(part in PACKAGE_WARNING_NAMES for part in path.parts):
            warnings.append(f"non-portable package content: {path.relative_to(skill_dir)}")
        if package_mode and path.is_symlink():
            warnings.append(f"symlink may not be portable in packaged skill: {path.relative_to(skill_dir)}")

    evals_dir = skill_dir / "evals"
    if package_mode and evals_dir.exists():
        warnings.append("root evals/ is usually an evaluation workspace, not packaged runtime content")
    return warnings


def validate_skill(skill_dir: Path, package_mode: bool) -> dict[str, object]:
    skill_dir = skill_dir.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    checks: list[str] = []

    if not skill_dir.exists():
        return {"status": "fail", "errors": [f"skill directory does not exist: {skill_dir}"], "warnings": [], "checks": []}
    if not skill_dir.is_dir():
        return {"status": "fail", "errors": [f"skill path is not a directory: {skill_dir}"], "warnings": [], "checks": []}
    checks.append("skill directory exists")

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return {"status": "fail", "errors": [f"missing SKILL.md: {skill_md}"], "warnings": [], "checks": checks}
    checks.append("SKILL.md exists")

    frontmatter, _keys, frontmatter_errors = parse_frontmatter(skill_md)
    errors.extend(frontmatter_errors)
    if not frontmatter_errors:
        checks.append("frontmatter parses")
        unexpected_keys = sorted(set(frontmatter) - ALLOWED_FRONTMATTER_PROPERTIES)
        if unexpected_keys:
            errors.append(
                "unexpected frontmatter key(s): "
                + ", ".join(unexpected_keys)
                + ". allowed keys are: "
                + ", ".join(sorted(ALLOWED_FRONTMATTER_PROPERTIES))
            )

    name = frontmatter.get("name", "").strip()
    if not name:
        errors.append("frontmatter missing name")
    elif not re.match(r"^[a-z0-9-]+$", name):
        errors.append(f"frontmatter name {name!r} should be kebab-case")
    elif name.startswith("-") or name.endswith("-") or "--" in name:
        errors.append(f"frontmatter name {name!r} cannot start/end with hyphen or contain consecutive hyphens")
    elif len(name) > MAX_NAME_LENGTH:
        errors.append(f"frontmatter name exceeds {MAX_NAME_LENGTH} characters")
    elif name != skill_dir.name:
        errors.append(f"frontmatter name {name!r} does not match directory name {skill_dir.name!r}")
    else:
        checks.append("frontmatter name matches directory")

    description = frontmatter.get("description", "")
    if not description.strip():
        errors.append("frontmatter missing description")
    elif "<" in description or ">" in description:
        errors.append("frontmatter description cannot contain angle brackets")
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"description exceeds {MAX_DESCRIPTION_LENGTH} characters")
    else:
        checks.append("frontmatter description exists")

    compatibility = frontmatter.get("compatibility", "").strip()
    if compatibility and len(compatibility) > MAX_COMPATIBILITY_LENGTH:
        errors.append(f"compatibility exceeds {MAX_COMPATIBILITY_LENGTH} characters")

    for resource_name in RESOURCE_DIRS:
        resource = skill_dir / resource_name
        if resource.exists() and not resource.is_dir():
            errors.append(f"{resource_name}/ exists but is not a directory")
    checks.append("resource roots are directories when present")

    errors.extend(validate_agents_openai(skill_dir / "agents" / "openai.yaml"))
    if (skill_dir / "agents" / "openai.yaml").exists():
        checks.append("agents/openai.yaml has expected Codex UI keys")

    script_errors = validate_python_scripts(skill_dir / "scripts")
    errors.extend(script_errors)
    if (skill_dir / "scripts").exists() and not script_errors:
        checks.append("Python helper scripts compile")

    warnings.extend(package_warnings(skill_dir, package_mode))

    status = "fail" if errors else "warn" if warnings else "ok"
    return {"status": status, "errors": errors, "warnings": warnings, "checks": checks}


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_dir", type=Path)
    parser.add_argument("--package-mode", action="store_true", help="warn about contents that should not go into a distributable package")
    parser.add_argument("--json", action="store_true", help="write machine-readable output")
    args = parser.parse_args(argv)

    result = validate_skill(args.skill_dir, args.package_mode)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"status: {result['status']}")
        for heading in ("errors", "warnings", "checks"):
            items = result[heading]
            if items:
                print(f"{heading}:")
                for item in items:
                    print(f"- {item}")

    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
