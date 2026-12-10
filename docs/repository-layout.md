# Repository Layout

Repository artifacts live with the smallest owner that can explain and maintain
them. Local skills ship under `plugins/<group>/skills/<name>/`.

## Ownership Layers

- The monorepo root owns shared infrastructure, upstream manifests,
  repository-wide documentation, and the marketplace catalogs:
  `.agents/plugins/marketplace.json` (Codex), `.claude-plugin/marketplace.json`
  (Claude Code), and `.cursor-plugin/marketplace.json` (Cursor).
- Repository-local Codex configuration in `.codex/config.toml` is ignored
  machine state for automations or commands launched from this repository.
- Each plugin owns its portable `plugin.json`, the host manifests at
  `.claude-plugin/plugin.json` and `.cursor-plugin/plugin.json`, and its bundled
  `skills/`. All three catalogs register the same plugin directories.
- For separately owned linked checkouts, source manifests should point at the
  real checkout root. Do not create wrapper marketplace metadata in this
  monorepo for an external repository that already owns its own metadata.
- A skill owns its workflow support files: `SKILL.md`, `agents/openai.yaml`,
  skill-local references, templates, assets, and helper scripts. At the repo
  layout layer, this only defines placement: files that exist for one skill
  stay inside that skill directory. Follow [Skill Authoring](skill-authoring.md)
  for repository conventions, and use the host's official authoring tools
  for scaffolding, evaluation, and packaging.

## Documentation Roles

- `README.md` is the root manual and index for the skill collection and its
  installation routes.
- `AGENTS.md` is the root agent routing index. It should point to the README
  and focused docs instead of duplicating durable manual content.
- Historical child-collection docs belong under `docs/provenance/` and must not
  be treated as active routing authority.

## Placement Rules

- Use `collection-taxonomy.md` before adding or moving local skills. It
  defines capability routing and linked external source policy.
- Put root-level artifacts in root docs only when they describe the shared
  repository model, lifecycle overlays, plugin distribution, or upstream
  intake.
- Put domain-specific workflow detail inside the owning skill unless it is a
  cross-skill lifecycle overlay.
- Put files that exist only to implement one skill's workflow inside that
  skill directory. Do not use repository layout docs to prescribe that skill's
  internal quality structure; follow [Skill Authoring](skill-authoring.md).
- Put each local skill directly under its owning plugin's `skills/` directory.
  Each child directory there is a skill with a `SKILL.md`. Skill names are
  unique across all local plugins.
- Derive the skill inventory from the registered plugin directories.
- Put durable operating rules in README or focused docs, then link to them from
  `AGENTS.md`.
- Put repository-specific Codex sandbox additions in the ignored local
  `.codex/config.toml`, not in global `~/.codex/config.toml`. When a registered linked checkout is reached
  through a symlink, grant access to the real checkout path instead of the
  symlink path so sandbox write authorization follows the actual target.
- Do not add root wrapper scripts for skill-local helpers just for convenience.
  Document the skill-local command instead.
- If shared code is genuinely needed by multiple owners, extract only the
  shared library or parser to the nearest shared owner. Keep executable
  workflow entry points with the owner of the workflow.
- When an external linked source exposes skills from a separately owned
  checkout, document the source owner and keep the manifest pointed at the real
  checkout root. Do not copy, move, or wrap the source tree's repository
  metadata just to satisfy this repo's plugin distribution.

## Scripts

- Root `scripts/` is for monorepo infrastructure only: source manifest helpers
  and shared checks such as `scripts/validate_skill_package.py`.
- Skill helper scripts belong under that skill's `scripts/` directory.

## Automations

- Automations that target this monorepo should read the root marketplace
  catalogs and discover skills under each registered plugin's `skills/`.
- Use the source manifest for externally owned skill families.
- For linked external families such as Swift skills, automations should use the
  real source checkout path for metadata or write-capable follow-ups.

## Examples

- A nested `.git` is allowed only at a collection root registered as
  `type: linked`; otherwise it is an unexpected nested repository. Generated
  artifact directories such as `.build/` are ignored because they are not source
  ownership boundaries.
- Domain skill docs, templates, assets, and examples belong in the owning
  skill, not in root docs.

## Review Question

Before adding or moving a file, ask: "Would this file still make sense if the
owning skill did not exist?"

If the answer is no, the file should not live at the monorepo root.
