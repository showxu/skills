---
description: Route showxu/skills repository and skill changes to their owning documents, and keep skill content inside its skill.
---
# Skills Agent Guide

Read root `README.md` first for repository purpose and entry points, then
`docs/README.md` for the documentation index.

## Task Route

- Use `docs/repository-layout.md` and `docs/repo-architecture/` for repository
  shape, placement, linked-checkout policy, migration, validation, and root
  ownership questions. Historical records under `docs/provenance/` are not
  routing authority.
- Use `docs/collection-taxonomy.md` before adding, moving, grouping, or
  registering skills.
- Use `docs/skill-authoring.md` for repository authoring rules and
  `scripts/validate_skill_package.py` for package checks. Use the host's official
  skill-authoring tools for scaffolding, evaluation, and packaging.
- When changing a skill under `plugins/<group>/skills/<name>/`, first read its
  `SKILL.md`, then its `references/architecture.md` if present, plus directly
  relevant skill-local references linked from the entrypoint or owning artifact.
- Each directory under `plugins/` owns its portable manifest and Claude
  identity mirror. The root `.agents/plugins/marketplace.json` and
  `.claude-plugin/marketplace.json` register the plugins. `upstreams.yaml`
  owns upstream source tracking.
- Before finishing repository-level changes, run
  `python3 -B scripts/check_repository.py` and `git diff --check`.

## Repository Guardrails

- Put skill-specific docs, examples, templates, assets, runtime helpers, and
  workflow policy inside the owning `plugins/<group>/skills/<name>/` directory.
  Keep skill names unique across plugins.
- Use root `scripts/` only for repository infrastructure such as source
  manifest helpers. Do not add root wrappers for skill-local helpers.
- For linked external skill families, use source manifests or the referenced
  source checkout before metadata or write-capable follow-ups.
