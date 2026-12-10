#!/usr/bin/env python3
"""Validate the collection and the exact Git tree intended for publication."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import validate_skill_package as validator


PRIVATE_PARTS = {".agent", ".codex", ".workspace", ".build", "__pycache__"}
# Instruction units and their declaration and lock are the only tracked .agent files.
AGENT_STATE_FILES = {".agent/agents.json", ".agent/agents.yaml", ".agent/agents.resolved"}
AGENT_INSTRUCTIONS = ".agent/instructions/"
PRIVATE_PATH = re.compile(rb"/(?:Users|home)/[A-Za-z0-9][A-Za-z0-9_.@-]*/")
TOKEN = re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")
PRIVATE_KEY = re.compile(rb"^-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----\r?$", re.M)
PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
PLUGIN_NAME = re.compile(r"(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")
PLUGIN_STRINGS = ("version", "description", "homepage", "repository", "license")
PLUGIN_IDENTITY = ("name", "version", "description", "author")
CODEX_POLICY = {"installation": "AVAILABLE", "authentication": "ON_USE"}
MAX_SKILL_DESCRIPTION_CHARS = 280


def git(root, *args, data=None):
    return subprocess.check_output(["git", "-C", str(root), *args], input=data)


def tree_files(root, revision):
    entries = []
    for entry in git(root, "ls-tree", "-rz", "--full-tree", revision).split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, oid = metadata.split()
        if kind != b"blob":
            raise ValueError("The published skill collection cannot contain Git submodules")
        entries.append((name.decode("utf-8"), mode, oid))
    batch = git(root, "cat-file", "--batch", data=b"\n".join(x[2] for x in entries) + b"\n")
    offset = 0
    files = {}
    for name, mode, oid in entries:
        end = batch.index(b"\n", offset)
        actual, kind, size = batch[offset:end].split()
        if actual != oid or kind != b"blob":
            raise ValueError("Unexpected Git object in publication tree")
        offset = end + 1
        count = int(size)
        files[name] = batch[offset:offset + count]
        offset += count + 1
        if mode == b"120000":
            raise ValueError(f"{name}: publish a portable file instead of a symlink")
    return files


def content_findings(files):
    findings = []
    for name, content in files.items():
        parts = Path(name).parts
        private = PRIVATE_PARTS.intersection(parts) or parts[0] == "plans"
        if name in AGENT_STATE_FILES:
            private = False
        elif name.startswith(AGENT_INSTRUCTIONS):
            private = PRIVATE_PARTS.intersection(Path(name[len(AGENT_INSTRUCTIONS):]).parts)
        if private:
            findings.append(f"{name}: private execution file")
        if name.endswith((".pyc", ".pyo", ".plan.md")) or ".DS_Store" in parts:
            findings.append(f"{name}: generated or private artifact")
        for reason, pattern in (("workstation path", PRIVATE_PATH),
                                ("credential token", TOKEN), ("private key", PRIVATE_KEY)):
            if pattern.search(content) or pattern.search(name.encode()):
                findings.append(f"{name}: {reason}")
    return findings


def publication_findings(root, revision):
    files = tree_files(root, revision)
    findings = content_findings(files)
    if files:
        names = b"\0".join(name.encode() for name in files) + b"\0"
        result = subprocess.run(["git", "-C", str(root), "check-ignore", "--no-index", "--stdin", "-z"],
                                input=names, capture_output=True)
        if result.returncode not in (0, 1):
            raise ValueError("Cannot inspect publication exclusions")
        for path in filter(None, result.stdout.split(b"\0")):
            findings.append(f"{path.decode()}: tracked despite publication exclusion")
    return findings


def plugin_manifest_findings(plugin):
    """Check a plugin.json against the Agent Plugins 1.0.0 schema and Codex requirements."""
    if not isinstance(plugin, dict):
        return ["Plugin manifest must be a JSON object"]
    findings = []
    name = plugin.get("name")
    author = plugin.get("author", {})
    keywords = plugin.get("keywords", [])
    extensions = plugin.get("extensions", {})
    if plugin.get("$schema") != PLUGIN_SCHEMA:
        findings.append("Plugin must name the Agent Plugins 1.0.0 schema")
    if not (isinstance(name, str) and len(name) <= 64 and PLUGIN_NAME.fullmatch(name)):
        findings.append("Plugin name is not a valid Agent Plugins name")
    if set(plugin) - {"$schema", "name", "author", "keywords", "extensions", *PLUGIN_STRINGS}:
        findings.append("Plugin has fields outside the Agent Plugins schema")
    if any(key in plugin and not isinstance(plugin[key], str) for key in PLUGIN_STRINGS):
        findings.append("Plugin version, description, homepage, repository and license must be strings")
    if not (isinstance(author, dict) and set(author) <= {"name", "email", "url"}
            and all(isinstance(value, str) for value in author.values())):
        findings.append("Plugin author must hold only name, email and url strings")
    elif author.get("name") != "showxu":
        findings.append("Plugin author name must be showxu")
    description = plugin.get("description")
    if not isinstance(description, str) or not description.strip():
        findings.append("Plugin must carry a nonempty description")
    if not (isinstance(keywords, list) and all(isinstance(value, str) for value in keywords)):
        findings.append("Plugin keywords must be a list of strings")
    if not (isinstance(extensions, dict)
            and all(isinstance(value, dict) for value in extensions.values())):
        findings.append("Plugin extensions must map each namespace to an object")
    else:
        interface = extensions.get("com.openai", {}).get("interface")
        if not isinstance(interface, dict):
            findings.append("Plugin must carry the Codex interface in extensions.com.openai")
        else:
            for key in ("displayName", "shortDescription", "developerName", "category"):
                value = interface.get(key)
                if not isinstance(value, str) or not value.strip():
                    findings.append(f"Codex interface {key} must be a nonempty string")
            if interface.get("developerName") != "showxu":
                findings.append("Codex interface developerName must be showxu")
    return findings


def read_manifest(path, root, findings):
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        findings.append(f"{path.relative_to(root)}: cannot read manifest ({error})")
        return {}
    if not isinstance(manifest, dict):
        findings.append(f"{path.relative_to(root)}: manifest must be a JSON object")
        return {}
    return manifest


def cursor_plugin_findings(cursor, plugin, version):
    findings = []
    display_name = cursor.get("displayName")
    if not isinstance(display_name, str) or not display_name.strip():
        findings.append("Cursor plugin displayName must be a nonempty string")
    if cursor.get("version") != version or cursor.get("version") != plugin.get("version"):
        findings.append("Cursor plugin version must match VERSION and plugin.json")
    if any(field not in cursor or cursor[field] != plugin.get(field)
           for field in ("name", "description", "author")):
        findings.append("Cursor plugin must mirror name, description and author from plugin.json")
    if ("license" in cursor) != ("license" in plugin) or cursor.get("license") != plugin.get("license"):
        findings.append("Cursor plugin license must match plugin.json")
    return findings


def marketplace_findings(marketplace, plugins, version, *, host):
    findings = []
    codex = host == "codex"
    if marketplace.get("name") != "showxu-skills":
        findings.append("Marketplace name must be showxu-skills")
    if not codex:
        metadata = marketplace.get("metadata")
        if not isinstance(metadata, dict) or metadata.get("version") != version:
            findings.append("Marketplace metadata.version must match VERSION")
    if host == "cursor":
        owner = marketplace.get("owner")
        if not isinstance(owner, dict) or owner.get("name") != "showxu":
            findings.append("Marketplace owner.name must be showxu")
        if isinstance(metadata, dict):
            description = metadata.get("description")
            if not isinstance(description, str) or not description.strip():
                findings.append("Marketplace metadata.description must be a nonempty string")
            if "pluginRoot" in metadata:
                findings.append("Marketplace metadata.pluginRoot must be omitted for repository-relative sources")

    entries = marketplace.get("plugins")
    if not isinstance(entries, list):
        return [*findings, "Marketplace plugins must be a list"]
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            findings.append("Marketplace entries must be objects with a plugin name")
            continue
        name = entry["name"]
        if name in seen:
            findings.append(f"Duplicate marketplace plugin {name}")
            continue
        seen.add(name)
        if name not in plugins:
            findings.append(f"Unexpected marketplace plugin {name}")
            continue
        plugin = plugins[name]
        path = f"./plugins/{name}"
        source = {"source": "local", "path": path} if codex else path
        if entry.get("source") != source:
            findings.append(f"{name}: marketplace source must point to {path}")
        if (not codex or "description" in entry) and entry.get("description") != plugin["description"]:
            findings.append(f"{name}: marketplace description must match plugin.json")
        if codex:
            if entry.get("policy") != CODEX_POLICY:
                findings.append(f"{name}: marketplace policy must be AVAILABLE and ON_USE")
            if entry.get("category") != plugin["category"]:
                findings.append(f"{name}: marketplace category must match the Codex interface")
    for name in sorted(plugins.keys() - seen):
        findings.append(f"Missing marketplace plugin {name}")
    return findings


def description_budget_report(skills):
    """Measure parsed skill descriptions by skill and by plugin."""
    report = {}
    for plugin, descriptions in sorted(skills.items()):
        counts = {skill: len(description) for skill, description in sorted(descriptions.items())}
        report[plugin] = {"skills": counts, "total_chars": sum(counts.values())}
    return report


def collection_findings(root):
    findings = []
    warnings = []
    for relative in ("skills", "plugin.json", ".claude-plugin/plugin.json"):
        path = root / relative
        if path.exists() or path.is_symlink():
            findings.append(f"{relative}: obsolete repository-root path")
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        findings.append("VERSION must have three numeric components")

    plugins = {}
    skill_paths = {}
    descriptions = {}
    skill_count = 0
    for directory in sorted(path for path in (root / "plugins").glob("*") if path.is_dir()):
        name = directory.name
        manifest_path = directory / "plugin.json"
        plugin = read_manifest(manifest_path, root, findings)
        manifest_errors = plugin_manifest_findings(plugin)
        if plugin.get("name") != name:
            manifest_errors.append(f"Plugin name must match directory {name}")
        if plugin.get("version") != version:
            manifest_errors.append("Plugin version must match VERSION")
        findings.extend(f"{manifest_path.relative_to(root)}: {error}" for error in manifest_errors)

        claude_path = directory / ".claude-plugin/plugin.json"
        claude = read_manifest(claude_path, root, findings)
        if claude != {key: plugin.get(key) for key in PLUGIN_IDENTITY}:
            findings.append(f"{claude_path.relative_to(root)}: Claude plugin must mirror name, "
                            "version, description and author from plugin.json")

        cursor_path = directory / ".cursor-plugin/plugin.json"
        cursor = read_manifest(cursor_path, root, findings)
        findings.extend(f"{cursor_path.relative_to(root)}: {error}" for error in
                        cursor_plugin_findings(cursor, plugin, version))

        plugins[name] = {
            "description": plugin.get("description"),
            "category": (None if manifest_errors else
                         plugin["extensions"]["com.openai"]["interface"]["category"]),
        }
        descriptions[name] = {}
        skills = sorted(path for path in (directory / "skills").glob("*") if path.is_dir())
        if not skills:
            findings.append(f"{directory.relative_to(root)}/skills: plugin must contain a skill")
        skill_count += len(skills)
        for path in skills:
            relative = path.relative_to(root)
            if path.name in skill_paths:
                findings.append(f"{relative}: duplicate skill name {path.name} "
                                f"(also at {skill_paths[path.name]})")
            else:
                skill_paths[path.name] = relative
            result = validator.validate_skill(path, package_mode=True)
            findings.extend(f"{relative}: {value}" for value in result["errors"])
            warnings.extend(f"{relative}: {value}" for value in result["warnings"])
            if result["errors"]:
                continue
            frontmatter, _, _ = validator.parse_frontmatter(path / "SKILL.md")
            description = frontmatter["description"]
            descriptions[name][path.name] = description
            if len(description) > MAX_SKILL_DESCRIPTION_CHARS:
                findings.append(
                    f"{relative}: description length {len(description)} exceeds "
                    f"{MAX_SKILL_DESCRIPTION_CHARS} characters")
    if not plugins:
        findings.append("plugins/: repository must contain at least one plugin")

    catalogs = {
        "codex": ".agents/plugins/marketplace.json",
        "claude": ".claude-plugin/marketplace.json",
        "cursor": ".cursor-plugin/marketplace.json",
    }
    for host, relative in catalogs.items():
        marketplace = read_manifest(root / relative, root, findings)
        findings.extend(f"{relative}: {error}" for error in
                        marketplace_findings(marketplace, plugins, version, host=host))

    print(f"Checked {skill_count} skill packages in {len(plugins)} plugins and {len(catalogs)} marketplaces")
    print(f"Skill description budget (characters, target {MAX_SKILL_DESCRIPTION_CHARS} per skill)")
    for name, budget in description_budget_report(descriptions).items():
        counts = budget["skills"].values()
        over_target = sum(length > MAX_SKILL_DESCRIPTION_CHARS for length in counts)
        print(f"  {name}: {budget['total_chars']} total, {max(counts, default=0)} max, "
              f"{over_target}/{len(counts)} over target")
    for warning in warnings:
        print(f"REVIEW {warning}")
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", help="check only this commit's publication surface")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    findings = publication_findings(root, args.commit or "HEAD")
    if not args.commit:
        findings.extend(collection_findings(root))
    if findings:
        print("\n".join(findings), file=sys.stderr)
        return 1
    print("Repository checks passed")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        print(f"repository check: {error}", file=sys.stderr)
        sys.exit(1)
