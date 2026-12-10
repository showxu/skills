# Validation

Use the target repository's declared checks first. Follow
[Skill Authoring](../skill-authoring.md) for trigger and readiness review with
the host's official authoring tools.

## Minimum Checks

- each skill directory has `SKILL.md`
- `SKILL.md` frontmatter has `name` and `description`
- frontmatter `name` matches directory name
- all marketplaces resolve to the exact plugin directory set
- each plugin's Claude Code and Cursor manifests mirror the portable plugin identity
- each Cursor plugin manifest has a nonempty top-level `displayName`
- skill names are unique across plugins
- the version source and its mirrors agree, as
  [VERSIONING](../../VERSIONING.md#version-source) lists them
- published skills have manual entry metadata when the repo expects it
- README, AGENTS, and docs do not point to stale paths

## Suggested Commands For This Monorepo

```bash
python3 -B scripts/validate_skill_package.py plugins/<group>/skills/<name>
python3 -B scripts/check_repository.py
git diff --check
```

The repository check validates the committed publication surface and checks
skill packages, plugin manifests, all catalogs, and shared versions in the
working tree. It also reports skill description lengths by plugin. Run it
from a clean candidate checkout. `--commit <revision>` checks only the
publication surface of a specific commit, including files that Git would
otherwise ignore.

Source policy checks signatures, identities and attribution for the event's
actual commit range. GitHub settings and required check names are declared in
the root `MAINTENANCE.md`.

## Failure Handling

- Treat command failures as hard blockers.
- If checks disagree with documented shape, update the root docs or owning
  check before normalizing individual collections by hand.
- If a linked checkout is involved, run write-capable follow-ups at the real
  source path, not through a taxonomy symlink.
