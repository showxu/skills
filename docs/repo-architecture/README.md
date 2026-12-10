# Repo Architecture

This directory owns repository-level skill workspace rules. It replaces the
former active collection-architecture skill with a docs surface.

## Current Model

- Local plugins live under `plugins/<group>/`, with skills directly under
  each plugin's `skills/` directory.
- The root Codex, Claude Code, and Cursor marketplace catalogs register the plugins.
- The Swift skill family is maintained in an external linked source checkout.

Use the [routing taxonomy](../collection-taxonomy.md) to place a new skill.

## Responsibility Split

- [Skill Authoring](../skill-authoring.md): repository authoring rules,
  official host tooling for evaluation and packaging, and the shared package
  validator at `scripts/validate_skill_package.py`.
- `docs/repo-architecture/`: repo shape, placement, migration,
  marketplace, manifest, and linked-checkout policy.

## Documents

- `repository-shapes.md`: single-skill repo, collection repo, monorepo, and
  linked checkout shapes.
- `ownership-boundaries.md`: root, docs, script, collection, and skill
  ownership boundaries.
- `collection-scaffold.md`: historical scaffold expectations for collection
  repos.
- `migration-patterns.md`: safe moves, wrappers, and consolidation patterns.
- `validation.md`: validation surfaces and failure handling.
- `collection-checklist.md`: collection-level review checklist.
- `templates/`: historical templates for collection and skill placement
  scaffolds.
