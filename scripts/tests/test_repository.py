from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_repository as repository

ROOT = Path(__file__).resolve().parents[2]


class PublicationTests(unittest.TestCase):
    def test_concrete_private_data_fails_without_printing_it(self):
        cases = [b"/Users/" + b"example/private/file", b"/home/" + b"example/project/file",
                 b"ghp_" + b"a" * 36, b"-----BEGIN PRIVATE KEY-----\n"]
        for content in cases:
            with self.subTest(content_type=content[:8]):
                findings = repository.content_findings({"README.md": content})
                self.assertTrue(findings)
                self.assertNotIn(content.decode().strip(), "\n".join(findings))

    def test_product_guidance_placeholders_and_license_notices_are_publishable(self):
        files = {"plugins/core/skills/example/references/tools.md":
                 b"Codex, Claude and Cursor use /Users/<user>/ for illustrative paths.\n",
                 "plugins/core/skills/example/NOTICE": b"Original source by a third-party contributor.\n"}
        self.assertEqual(repository.content_findings(files), [])

    def test_private_file_names_fail_even_with_empty_content(self):
        for name in (".codex/config.toml", ".agent/state.json", "plans/work.md",
                     "plugins/core/skills/example/.build/output",
                     "plugins/core/skills/example/__pycache__/module.pyc"):
            with self.subTest(name=name):
                self.assertTrue(repository.content_findings({name: b""}))

    def test_agent_instruction_files_are_publishable_but_other_agent_state_is_not(self):
        for name in (".agent/agents.json", ".agent/agents.resolved", ".agent/instructions/guide.md",
                     ".agent/instructions/shared/route.md"):
            with self.subTest(name=name):
                self.assertEqual(repository.content_findings({name: b"{}\n"}), [])
        for name in (".agent/agents.json.bak", ".agent/agents.jsonl", ".agent/.agents.lock",
                     ".agent/instructions/units/.agent/cache/state", ".agent/instructions/.work" + "space/notes.md",
                     "plugins/core/skills/example/.agent/agents.json"):
            with self.subTest(name=name):
                self.assertTrue(repository.content_findings({name: b""}))

    def test_exact_commit_is_scanned_when_worktree_hides_the_leak(self):
        output = Path(os.environ.get("REPOSITORY_TEST_OUTPUT", ".build/repository-tests"))
        output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output) as folder:
            root = Path(folder)
            def git(*args):
                return subprocess.check_output(["git", "-C", folder, *args], stderr=subprocess.DEVNULL).decode().strip()
            git("init", "-q")
            (root / ".gitignore").write_text("private/\n")
            (root / "文档.md").write_text("/Users/" + "example/secret/\n")
            (root / "private").mkdir()
            (root / "private/config").write_text("local\n")
            git("add", ".gitignore", "文档.md")
            git("add", "-f", "private/config")
            tree = git("write-tree")
            (root / "文档.md").write_text("public\n")
            (root / "private/config").unlink()
            findings = repository.publication_findings(root, tree)
            self.assertIn("文档.md: workstation path", findings)
            self.assertIn("private/config: tracked despite publication exclusion", findings)


class PluginManifestTests(unittest.TestCase):
    def setUp(self):
        self.plugin = json.loads((ROOT / "plugins/core/plugin.json").read_text())

    def test_published_manifests_match_the_schema(self):
        for path in sorted((ROOT / "plugins").glob("*/plugin.json")):
            with self.subTest(plugin=path.parent.name):
                self.assertEqual(repository.plugin_manifest_findings(json.loads(path.read_text())), [])

    def test_schema_violations_are_reported(self):
        cases = {
            "schema": (lambda m: m.update({"$schema": "https://example.com/plugin.json"}),
                       "1.0.0 schema"),
            "name": (lambda m: m.update(name="Show--Skills"), "valid Agent Plugins name"),
            "skills field": (lambda m: m.update(skills="./skills/"), "outside the Agent Plugins"),
            "top-level interface": (lambda m: m.update(interface={}), "outside the Agent Plugins"),
            "version type": (lambda m: m.update(version=1), "must be strings"),
            "author field": (lambda m: m["author"].update(handle="showxu"), "author"),
            "keywords type": (lambda m: m.update(keywords="skills"), "keywords"),
            "namespace type": (lambda m: m["extensions"].update({"org.example": []}),
                               "each namespace"),
            "missing interface": (lambda m: m["extensions"]["com.openai"].pop("interface"),
                                  "Codex interface"),
            "empty display name": (lambda m: m["extensions"]["com.openai"]["interface"].update(displayName=""),
                                   "displayName must be a nonempty string"),
        }
        for name, (change, message) in cases.items():
            with self.subTest(case=name):
                plugin = json.loads(json.dumps(self.plugin))
                change(plugin)
                self.assertIn(message, "\n".join(repository.plugin_manifest_findings(plugin)))


class CollectionTests(unittest.TestCase):
    def setUp(self):
        output = Path(os.environ.get("REPOSITORY_TEST_OUTPUT", ".build/repository-tests"))
        output.mkdir(parents=True, exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=output)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "VERSION").write_text((ROOT / "VERSION").read_text())
        self.codex_path = ".agents/plugins/marketplace.json"
        self.claude_path = ".claude-plugin/marketplace.json"
        self.cursor_path = ".cursor-plugin/marketplace.json"
        self.marketplace_paths = (self.codex_path, self.claude_path, self.cursor_path)
        for relative in self.marketplace_paths:
            marketplace = json.loads((ROOT / relative).read_text())
            marketplace["plugins"] = [
                entry for entry in marketplace["plugins"] if entry["name"] in {"core", "codex-util"}
            ]
            self.write_json(relative, marketplace)
        for plugin in ("core", "codex-util"):
            for manifest in ("plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json"):
                relative = f"plugins/{plugin}/{manifest}"
                self.write_json(relative, json.loads((ROOT / relative).read_text()))
        self.write_skill("core", "example", "A" * repository.MAX_SKILL_DESCRIPTION_CHARS)
        self.write_skill("codex-util", "another")

    def write_json(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def write_skill(self, plugin, name, description="A test skill"):
        path = self.root / "plugins" / plugin / "skills" / name / "SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n")
        return path

    def check(self):
        self.output = StringIO()
        with redirect_stdout(self.output):
            return "\n".join(repository.collection_findings(self.root))

    def test_multiple_plugins_and_enforced_budget(self):
        self.assertEqual(self.check(), "")
        self.assertIn("Checked 2 skill packages in 2 plugins and 3 marketplaces", self.output.getvalue())
        self.assertIn("0/1 over target", self.output.getvalue())

    def test_description_budget_counts_each_skill_and_plugin(self):
        self.assertEqual(
            repository.description_budget_report({"core": {"one": "字", "two": "abc"}, "codex-util": {}}),
            {
                "core": {"skills": {"one": 1, "two": 3}, "total_chars": 4},
                "codex-util": {"skills": {}, "total_chars": 0},
            },
        )

    def test_duplicate_skill_name_reports_both_locations(self):
        self.write_skill("codex-util", "example")
        findings = self.check()
        self.assertIn("plugins/core/skills/example: duplicate skill name example", findings)
        self.assertIn("plugins/codex-util/skills/example", findings)

    def test_each_plugin_skill_is_validated(self):
        path = self.write_skill("codex-util", "invalid")
        path.write_text("---\nname: different\n---\n")
        self.assertIn("plugins/codex-util/skills/invalid: frontmatter missing description", self.check())

    def test_obsolete_root_paths_are_rejected(self):
        (self.root / "skills").mkdir()
        for path in ("plugin.json", ".claude-plugin/plugin.json"):
            self.write_json(path, {})
        findings = self.check()
        for relative in ("skills", "plugin.json", ".claude-plugin/plugin.json"):
            self.assertIn(f"{relative}: obsolete repository-root path", findings)

    def test_manifest_version_name_and_identity_must_match(self):
        relative = "plugins/core/plugin.json"
        manifest = json.loads((self.root / relative).read_text())
        self.write_json(relative, dict(manifest, name="different", version="0.0.0"))
        findings = self.check()
        self.assertIn(f"{relative}: Plugin name must match directory core", findings)
        self.assertIn(f"{relative}: Plugin version must match VERSION", findings)
        self.assertIn("plugins/core/.claude-plugin/plugin.json: Claude plugin must mirror", findings)

    def test_claude_manifest_disallows_skills_override(self):
        relative = "plugins/core/.claude-plugin/plugin.json"
        manifest = json.loads((self.root / relative).read_text())
        self.write_json(relative, dict(manifest, skills="./skills/"))
        self.assertIn(f"{relative}: Claude plugin must mirror", self.check())

    def test_cursor_display_name_must_be_nonempty_and_at_the_top_level(self):
        relative = "plugins/core/.cursor-plugin/plugin.json"
        manifest = json.loads((self.root / relative).read_text())
        display_name = manifest.pop("displayName")
        for field in ({"interface": {"displayName": display_name}}, {"displayName": "  "}):
            with self.subTest(field=field):
                self.write_json(relative, {**manifest, **field})
                self.assertIn(f"{relative}: Cursor plugin displayName must be a nonempty string", self.check())

    def test_cursor_manifest_version_must_match(self):
        relative = "plugins/core/.cursor-plugin/plugin.json"
        manifest = json.loads((self.root / relative).read_text())
        self.write_json(relative, dict(manifest, version="0.0.0"))
        self.assertIn(f"{relative}: Cursor plugin version must match VERSION and plugin.json", self.check())

    def test_cursor_manifest_mirrors_portable_license_when_present(self):
        portable_path = "plugins/core/plugin.json"
        portable = json.loads((self.root / portable_path).read_text())
        self.write_json(portable_path, dict(portable, license="MIT"))
        relative = "plugins/core/.cursor-plugin/plugin.json"
        self.assertIn(f"{relative}: Cursor plugin license must match plugin.json", self.check())
        cursor = json.loads((self.root / relative).read_text())
        self.write_json(relative, dict(cursor, license="MIT"))
        self.assertEqual(self.check(), "")

    def test_cursor_manifest_must_exist_at_marketplace_source(self):
        relative = "plugins/core/.cursor-plugin/plugin.json"
        (self.root / relative).unlink()
        self.assertIn(f"{relative}: cannot read manifest", self.check())

    def test_marketplaces_require_the_exact_plugin_set(self):
        for relative in self.marketplace_paths:
            with self.subTest(marketplace=relative):
                marketplace = json.loads((self.root / relative).read_text())
                core = next(entry for entry in marketplace["plugins"] if entry["name"] == "core")
                marketplace["plugins"] = [core, core, dict(core, name="extra")]
                self.write_json(relative, marketplace)
                findings = self.check()
                for message in ("Duplicate marketplace plugin core", "Missing marketplace plugin codex-util",
                                "Unexpected marketplace plugin extra"):
                    self.assertIn(f"{relative}: {message}", findings)

    def test_marketplaces_match_source_and_host_metadata(self):
        for relative in self.marketplace_paths:
            marketplace = json.loads((self.root / relative).read_text())
            core = next(entry for entry in marketplace["plugins"] if entry["name"] == "core")
            core.update(source="./plugins/codex-util", description="Different")
            if relative == self.codex_path:
                core.update(category="Different", policy={})
            else:
                marketplace["metadata"]["version"] = "0.0.0"
            self.write_json(relative, marketplace)
        findings = self.check()
        for relative in self.marketplace_paths:
            self.assertIn(f"{relative}: core: marketplace source must point to ./plugins/core", findings)
            self.assertIn(f"{relative}: core: marketplace description must match plugin.json", findings)
        self.assertIn(f"{self.codex_path}: core: marketplace category must match", findings)
        self.assertIn(f"{self.codex_path}: core: marketplace policy must be AVAILABLE and ON_USE", findings)
        for relative in (self.claude_path, self.cursor_path):
            self.assertIn(f"{relative}: Marketplace metadata.version must match VERSION", findings)

    def test_cursor_marketplace_requires_owner_and_description_without_source_prefix(self):
        marketplace = json.loads((self.root / self.cursor_path).read_text())
        marketplace.pop("owner")
        marketplace["metadata"].pop("description")
        marketplace["metadata"]["pluginRoot"] = "plugins"
        self.write_json(self.cursor_path, marketplace)
        findings = self.check()
        for message in ("owner.name must be showxu", "metadata.description must be a nonempty string",
                        "metadata.pluginRoot must be omitted"):
            self.assertIn(f"{self.cursor_path}: Marketplace {message}", findings)

    def test_skill_description_over_budget_is_rejected(self):
        skill_md = self.root / "plugins/core/skills/example/SKILL.md"
        long_desc = "A" * (repository.MAX_SKILL_DESCRIPTION_CHARS + 1)
        skill_md.write_text(f"---\nname: example\ndescription: \"{long_desc}\"\n---\n\n# Example\n",
                            encoding="utf-8")
        self.assertIn(
            f"plugins/core/skills/example: description length {len(long_desc)} exceeds "
            f"{repository.MAX_SKILL_DESCRIPTION_CHARS} characters",
            self.check(),
        )

    def test_block_scalar_description_counts_decoded_length(self):
        skill_md = self.root / "plugins/core/skills/example/SKILL.md"
        run = "A" * 139
        # YAML decodes `|-` with two blank lines between 139-char lines to 139 + 3 + 139 = 281 chars.
        skill_md.write_text(
            f"---\nname: example\ndescription: |-\n  {run}\n\n\n  {run}\n---\n\n# Example\n",
            encoding="utf-8",
        )
        self.assertIn(
            f"plugins/core/skills/example: description length 281 exceeds "
            f"{repository.MAX_SKILL_DESCRIPTION_CHARS} characters",
            self.check(),
        )

    def test_quoted_scalar_description_counts_decoded_length(self):
        skill_md = self.root / "plugins/core/skills/example/SKILL.md"
        # Single-quoted YAML decodes '' to '; 275 'a' + "don''t" is 280 decoded chars (in budget).
        exact_single = "'" + ("a" * 275) + "don''t'"
        skill_md.write_text(
            f"---\nname: example\ndescription: {exact_single}\n---\n\n# Example\n",
            encoding="utf-8",
        )
        self.assertEqual(self.check(), "")

        # Adding one character makes it 281 decoded chars (over budget).
        over_single = "'" + ("a" * 276) + "don''t'"
        skill_md.write_text(
            f"---\nname: example\ndescription: {over_single}\n---\n\n# Example\n",
            encoding="utf-8",
        )
        self.assertIn(
            f"plugins/core/skills/example: description length 281 exceeds "
            f"{repository.MAX_SKILL_DESCRIPTION_CHARS} characters",
            self.check(),
        )

        # Double-quoted YAML decodes \" to "; 278 'a' + '\"' + 'b' is 280 decoded chars (in budget).
        exact_double = '"' + ("a" * 278) + '\\"b"'
        skill_md.write_text(
            f"---\nname: example\ndescription: {exact_double}\n---\n\n# Example\n",
            encoding="utf-8",
        )
        self.assertEqual(self.check(), "")

    def test_installed_upstream_status_honors_manifest_only_root_without_executing_target(self):
        source_scripts = ROOT / "plugins/skill-maint/skills/any-to-skill/scripts"
        with tempfile.TemporaryDirectory() as installed_dir, tempfile.TemporaryDirectory() as target_dir:
            installed_scripts = Path(installed_dir) / "scripts"
            installed_scripts.mkdir()
            for filename in ("upstream-status", "upstream_manifest.py"):
                (installed_scripts / filename).write_bytes((source_scripts / filename).read_bytes())

            target_root = Path(target_dir)
            (target_root / "upstreams.yaml").write_text(
                "sources:\n"
                "  - id: demo-source\n"
                "    type: git\n"
                "    last_seen: 2026-11-30\n"
                "    tracking:\n"
                "      last_checked_commit: 0123456789abcdef0123456789abcdef01234567\n"
                "    review_coverage:\n"
                "      status: complete\n"
                "      reviewed_commit: 0123456789abcdef0123456789abcdef01234567\n"
                "      open_items: 0\n"
                "      outcome: reviewed\n",
                encoding="utf-8",
            )
            # First test a manifest-only directory with no scripts/ directory at all.
            manifest_only = subprocess.run(
                [sys.executable, "-B", str(installed_scripts / "upstream-status"), "--root", str(target_root)],
                cwd=installed_dir,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(manifest_only.returncode, 0, manifest_only.stderr)
            self.assertIn("demo-source", manifest_only.stdout)
            self.assertIn("0123456789ab", manifest_only.stdout)

            # Then add a poison module inside target --root to prove upstream-status never imports from target.
            (target_root / "scripts").mkdir()
            (target_root / "scripts" / "upstream_manifest.py").write_text(
                "raise AssertionError('must not execute code from --root')\n",
                encoding="utf-8",
            )

            result = subprocess.run(
                [sys.executable, "-B", str(installed_scripts / "upstream-status"), "--root", str(target_root)],
                cwd=installed_dir,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("demo-source", result.stdout)
        self.assertIn("0123456789ab", result.stdout)


if __name__ == "__main__":
    unittest.main()
