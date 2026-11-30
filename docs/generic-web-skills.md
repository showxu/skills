# Generic Web Skills

| Work | Owner |
| --- | --- |
| Web interface design, visual system extraction, and UI polish | Anthropic's official `frontend-design` or an equivalent host capability |
| Shareable single-file HTML artifacts | Anthropic's official `web-artifacts-builder` or equivalent host tooling |
| Real Web app implementation in a repository, including routes, state, data flow, API integration, and component architecture | Local `webapp-builder` |
| Rendered browser QA, screenshots, console evidence, and functional verification | Anthropic's official `webapp-testing`, host Browser, or Playwright |

## Maintenance

Follow [Skill Authoring](skill-authoring.md) when updating `webapp-builder`.
Its source receipt records the source-distillation route for upstream changes.
Run these checks from the repository root:

```bash
python3 -B scripts/validate_skill_package.py plugins/engineering-specialists/skills/webapp-builder
python3 -B scripts/check_repository.py
```

## Handoff Boundaries

Figma remains a downstream design/prototype artifact target. Generic Web skills
may be aware of Figma handoff needs, but they do not own Figma MCP operations
or treat Figma output as a Web source of truth.

Rendered Web artifacts are review/test outputs. They are not product sources of
truth. When a Web skill consumes structured product artifacts, it must preserve
the supplied behavior and report gaps rather than inventing product decisions.

## Historical Source Dispositions

- Anthropic baseline: [anthropics/skills](https://github.com/anthropics/skills)
  @ `d211d437443a7b2496a3dad9575e7dddd724c585`, especially
  [`skills/frontend-design/`](https://github.com/anthropics/skills/tree/d211d437443a7b2496a3dad9575e7dddd724c585/skills/frontend-design),
  [`skills/web-artifacts-builder/`](https://github.com/anthropics/skills/tree/d211d437443a7b2496a3dad9575e7dddd724c585/skills/web-artifacts-builder),
  and
  [`skills/webapp-testing/`](https://github.com/anthropics/skills/tree/d211d437443a7b2496a3dad9575e7dddd724c585/skills/webapp-testing).
- OpenAI/Codex source: [openai/skills](https://github.com/openai/skills)
  @ `4c4058ebf44f6734e62c70ab4a81246d4d093fc8`; see `upstreams.yaml`,
  especially the `openai-skills` source and reviewed Web-related segments.
- Local curated plugin cache: host-local OpenAI/Codex plugin cache used during
  absorption. Do not hardcode a machine path in durable docs; use the current
  installed skill roots or source receipts when refreshing.

The following table records the original source dispositions.

| OpenAI source | Local destination | Disposition |
| --- | --- | --- |
| `frontend-app-builder` design direction, design-system extraction, and fidelity verification | `frontend-design` | Folded into local fidelity rules. |
| `frontend-app-builder` app shell, component architecture, repo conventions, stateful workflows, and implementation flow | `webapp-builder` | Folded into real Web app implementation workflow. |
| `frontend-app-builder` browser evidence expectations | `frontend-design` and `webapp-testing` | Split by owner: design expectation versus concrete verification workflow. |
| `react-best-practices` selected client/component hygiene only | `web-artifacts-builder` | Narrowly folded into temporary React artifact rules. Next.js server/data-fetching, bundle optimization, and production app architecture stay outside this skill. |
| `react-best-practices` project-level React/Next performance and architecture guidance | `webapp-builder` | Folded into repo-level React/Next implementation rules. |
| `shadcn-best-practices` component composition and token usage | `web-artifacts-builder` | Folded into conditional shadcn artifact rules for bundled or existing shadcn contexts. Registry, preset, and project migration workflows stay outside this skill unless the artifact is explicitly promoted into a real frontend project. |
| `shadcn-best-practices` CLI, registry, preset, installed-component discovery, and update workflows | `webapp-builder` | Folded into project-level shadcn implementation rules with approval gates for broad project changes. |
| `frontend-testing-debugging` | `webapp-testing` | Folded into Browser-first QA, target-flow statement, rendered checks, evidence report, and fallback rules. |
| `playwright` / `playwright-interactive` | `webapp-testing` | Folded into CLI and persistent Playwright backend rules. |
| `screenshot` | `webapp-testing` | OS screenshot fallback when tool-specific capture is unavailable. |
| `stripe-best-practices` | Payment/integration owner | Not folded into generic Web core. It may inform a Web app implementation only when the user is explicitly building a Stripe integration. |
| `supabase-postgres-best-practices` | Database/backend owner | Not folded into generic Web core. It may inform a Web app implementation only at the frontend integration boundary; SQL/schema/RLS ownership stays outside these Web skills. |
| `figma-use` / `figma-generate-design` / `figma-implement-design` | Downstream Figma/design owner | Deferred handoff; not part of generic Web core. |
| Build Web Apps and Figma plugin metadata | Marketplace/reference metadata | Non-capability for these skills. |
