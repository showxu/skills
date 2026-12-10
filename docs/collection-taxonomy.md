# Routing Taxonomy

Use this taxonomy and the lifecycle docs to route work by capability. Add each
local skill to the `skills/` directory of its owning plugin.

## Active Skill Homes

| Home | Owns | Notes |
| --- | --- | --- |
| `plugins/core` | CLI design, development and research planning, contract-grounded testing, agent evolution, GitHub governance, signing, and repository documentation. | |
| `plugins/product-design` | Product discovery, requirements, product documentation, interaction design, interface copy, design systems, and Apple design resources. | |
| `plugins/app-gtm` | App store operations and assets, messaging, market analysis, organic search, and paid acquisition. | |
| `plugins/engineering-specialists` | Web API reverse engineering, Python project documentation, and personal GitHub profiles. | |
| `plugins/codex-util` | Codex thread recovery, ChatGPT project management, and Xcode Intelligence prompt maintenance. | |
| `plugins/agy-util` | Antigravity App conversation import and CLI resumption. | |
| `plugins/macos-sys` | macOS system diagnostics, power management, sleep/clamshell, and Apple Intelligence eligibility risk audits. | |
| `plugins/skill-maint` | Upstream source intake, routing, and skill distillation. | |
| External Swift checkout | Swift, SwiftUI, UIKit/AppKit, Xcode, Simulator, Instruments, Apple frameworks, and SwiftPM skills. | Managed in its source checkout. |
| Official vendor skills and host tools | Single-skill authoring, frontend design, real Web app implementation, single-file HTML bundling, browser QA, and MCP server authoring. | Use the host or vendor capability for the task. See [Skill Authoring](skill-authoring.md) and [Generic Web Skills](generic-web-skills.md). |

## Plugin Distribution

The `showxu-skills` catalogs for Codex, Claude Code, and Cursor register the
same local plugins. Their manifests define installable plugin identities.
Each skill owns its workflow and resources.

## Routing Rules

- Route by the work product the skill creates or reviews, not by the job title
  that might traditionally do the work.
- Keep each leaf skill routed by the artifact it owns. A workflow can call
  several leaf skills without merging their boundaries.
- Product source artifacts, Web prototype projections, real Web app
  implementation, and browser QA can appear in one lifecycle, but each still
  belongs to its atomic skill.
- Use root docs for lifecycle maps. Use `SKILL.md` frontmatter for automatic
  selection.

## New Skill Routing Checklist

When adding or absorbing a local skill:

1. Read root `AGENTS.md`, root docs, this taxonomy, and root marketplace
   metadata.
2. Identify the skill's primary output and user intent. Use verbs before
   nouns: discover, decide, model, write, review, launch, market, implement,
   validate, debug, operate, audit, or evolve.
3. Add the skill directly under `plugins/<group>/skills/<skill-name>/`. Use a
   name unique across all local plugins.
4. Include `SKILL.md` so the hosts can discover the skill.
5. Update root docs only when the lifecycle or capability map changes.
6. Follow [Skill Authoring](skill-authoring.md) for package validation and
   behavioral evaluation, then run `git diff --check`.

## Historical Collections

Former local `product-experience` and `software-engineering` child collections
are retired. Historical material lives under `docs/provenance/` and is not
active routing authority.
