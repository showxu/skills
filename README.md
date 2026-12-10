# Skills

Reusable skills for Codex, Claude Code, and Cursor, covering product planning,
design, Web development, go-to-market work, software engineering, and skill authoring.
Each skill lives in `plugins/<group>/skills/<name>/`. Its `SKILL.md` describes its task,
requirements, workflow, and supporting resources.

The `showxu-skills` marketplace catalogs register the same eight plugins for
all three hosts.
Choose a plugin by capability in the [routing taxonomy](docs/collection-taxonomy.md).
The commands below use `core` as an example.

## Codex

Use Codex CLI 0.147.0 or later.

```bash
codex plugin marketplace add showxu/skills --ref master
codex plugin add core@showxu-skills
```

Restart Codex after installation. To refresh the marketplace:

```bash
codex plugin marketplace upgrade showxu-skills
```

Check the installed version afterward. Marketplace refresh and installed-plugin
activation depend on the host version.

For a local manifest check from this checkout:

```bash
codex_test_home="$PWD/.build/plugin-check/codex"
mkdir -p "$codex_test_home"
CODEX_HOME="$codex_test_home" codex plugin marketplace add "$PWD"
CODEX_HOME="$codex_test_home" codex plugin list --available --json
```

Use an isolated marketplace for [installation checks](docs/skill-authoring.md#plugin-distribution).

## Claude Code

```bash
claude plugin marketplace add showxu/skills
claude plugin install core@showxu-skills
```

Restart Claude Code after installation. To refresh the marketplace and the
installed plugin:

```bash
claude plugin marketplace update showxu-skills
claude plugin update core@showxu-skills
```

For a local check from this checkout:

```bash
claude_test_home="$PWD/.build/plugin-check/claude"
mkdir -p "$claude_test_home"
CLAUDE_CONFIG_DIR="$claude_test_home" claude plugin validate .
CLAUDE_CONFIG_DIR="$claude_test_home" claude plugin validate plugins/core
CLAUDE_CONFIG_DIR="$claude_test_home" claude plugin marketplace add "$PWD"
CLAUDE_CONFIG_DIR="$claude_test_home" claude plugin install core@showxu-skills
```

## Direct skill installation

Use either plugins or direct installation for a skill. Installing the same
skill through both routes can load it twice. Direct copies or links suit local
authoring; plugins provide versioned distribution.

After cloning this repository, copy the selected `plugins/<group>/skills/<name>/` directory to
the host's user skill directory, or link it for local editing. For example,
from the checkout root:

```bash
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/plugins/skill-maint/skills/skill-distiller" "$HOME/.agents/skills/skill-distiller"

mkdir -p "$HOME/.claude/skills"
ln -s "$PWD/plugins/skill-maint/skills/skill-distiller" "$HOME/.claude/skills/skill-distiller"
```

Choose an unused destination and restart the host afterward. Requirements vary
by skill; consult its `SKILL.md` before using bundled helpers.

## Repository index

- [Documentation index](docs/README.md): architecture, lifecycle, and reference
  documentation.
- [Repository layout](docs/repository-layout.md): artifact ownership and
  placement.
- [Skill authoring](docs/skill-authoring.md): trigger contracts, maintenance,
  package validation, and plugin versions.
- [Capability routing](docs/collection-taxonomy.md): capability areas and skill placement.
- [Agent guide](AGENTS.md): editing routes and guardrails.
- [upstreams.yaml](upstreams.yaml): upstream sources and review provenance.
- `plugins/` contains plugin manifests and their bundled skills.

## License

Original material, including independently written and distilled skill
workflows, is licensed under the [MIT License](LICENSE), copyright showxu.
Verbatim upstream copies and retained third-party resources keep their licenses
and notices beside them. Those notices govern the corresponding material; the
root license does not replace them.
Third-party design downloads and private research artifacts are excluded from
distribution.
