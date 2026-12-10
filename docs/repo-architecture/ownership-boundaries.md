# Ownership Boundaries

## Root Owns

- The marketplace catalogs and the upstream source manifest.
- The shared release version in `VERSION`.
- Root documentation that explains the monorepo model.
- Repository-level operations docs and shared manifest helpers.
- Shared parsers or helpers that are truly repository infrastructure.

## Plugin Owns

- Portable `plugin.json` and the Claude Code and Cursor manifests at
  `.claude-plugin/plugin.json` and `.cursor-plugin/plugin.json`.
- The direct `skills/` directory for its capability group.

A separately owned collection has its own documentation, discovery metadata,
and skills in its source checkout.

## Skill Owns

- `SKILL.md` and `agents/openai.yaml`.
- Skill-local `references/`, `templates/`, `assets/`, and `scripts/`.
- Workflow-specific validation helpers and examples.
- Skill `references/` owns detailed workflow manuals, examples, matrices, and
  domain knowledge that only one skill needs.

At this repository-architecture layer, these bullets define placement only.
See [Skill Authoring](../skill-authoring.md) for skill structure, official host
authoring tools, and the repository package validator.

## Boundary Ownership Model

Use the root `docs/skill-authoring.md` boundary ownership rule when changing
skill or collection routes:

- Leaf skills own domain artifacts such as audits, ledgers, implementation
  patterns, reports, or validation outputs. They should stop at non-owned
  work and describe next ownership by responsibility.
- Route stubs exist for compatibility or discoverability. They may name a
  concrete entrypoint when a migration or taxonomy requires it, but they stay
  short and non-executing.
- Orchestrator skills own routing artifacts such as repo shapes, collection
  placement, handoff queues, owner decisions, bundle classifications, or
  migration plans. They may name concrete downstream owners because routing is
  their product.

When this reference names a sibling owner, state why that is a
repository-architecture routing artifact rather than a leaf-skill boundary
patch. Do not copy downstream
workflow commands, host-specific schemas, or internal quality rules into a
collection route unless the collection itself owns that routing surface.

## Placement Rules

- Put files where they would still make sense if unrelated skill surfaces were
  removed.
- Do not put domain rules in root docs unless they apply across collections.
- Do not put skill-only workflow details in collection docs.
- Do not put collection-wide policy into a single skill just because that skill
  was created first.
- Do not add collection-local validators that duplicate root-owned loader,
  marketplace, or trigger hygiene checks.
- Do not add grouping folders inside a collection's `skills/` directory unless
  the host explicitly supports that shape and the validator understands it.
- Do not keep install examples, manifests, or READMEs pointing at old skill
  names after a move.

Agent-facing source orchestration, source intake, information conservation, and
distillation workflows belong to their owning skills. The root owns
the shared manifests and repository infrastructure they read.

## Single-Skill Authoring Boundary

Follow [Skill Authoring](../skill-authoring.md) for trigger contracts and
instruction quality. Use the host's official tools for scaffolding,
evaluation, and packaging, and run `scripts/validate_skill_package.py` for
each local package.

Use these architecture docs for repository placement, collection shape,
manifests, templates, migration, and collection validation.
