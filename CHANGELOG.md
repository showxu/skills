# Changelog

## Unreleased

## 0.1.12

- Removed `context-handoff` from `core`. Replace named skill calls with a
  direct request to summarize the current goal, decisions, evidence and next
  steps for the next session. Specify a file path if you need a saved copy.
  Refresh the plugin and remove any direct links to the retired skill.
- Added native Cursor marketplace and plugin manifests for all eight plugins, using their existing skill directories.

## 0.1.11

- Renamed the `codex-ops` and `agy-ops` plugins to `codex-util` and `agy-util` to reflect local client utility scope alongside `macos-sys`. To upgrade, refresh the `showxu-skills` marketplace, uninstall `codex-ops@showxu-skills` and `agy-ops@showxu-skills` if installed, install `codex-util@showxu-skills` and `agy-util@showxu-skills` as needed, and update direct paths from `plugins/codex-ops/` and `plugins/agy-ops/` to `plugins/codex-util/` and `plugins/agy-util/`.

## 0.1.10

- Added `spec-driven-testing` under `core` for contract-grounded test design, two-phase brownfield test hardening, anti-weakening guards, deterministic async discipline, and four-state verification evidence.
- Added the `macos-sys` plugin with `macos-power-management` (read-only macOS sleep, Clamshell Sleep, DarkWake, Screen Sharing, and MDM screen-lock diagnostics plus host-app IOKit prevent-sleep design rules) and moved `apple-intelligence-eligibility-research` from `engineering-specialists` into `macos-sys`.
- Retired `webapp-builder`, `mcp-server-patterns`, and `deeplink-formats` in favor of official vendor suites (`build-web-apps`, `frontend-design`, `webapp-testing`, `mcp-builder`) and native model capabilities. To upgrade, install `macos-sys@showxu-skills` if you use macOS system diagnostics or eligibility research, refresh `core@showxu-skills` and `engineering-specialists@showxu-skills`, and use vendor official plugins for Web app implementation or MCP server authoring.

## 0.1.9

- Added the `agy-ops` plugin to find Antigravity App conversations and import or resume their CLI copies.

## 0.1.8

- Reorganized the collection into six multi-host plugins under `plugins/`
  (`core`, `product-design`, `app-gtm`, `engineering-specialists`, `codex-ops`,
  and `skill-maint`), removing the single repository-root `skills/` directory,
  `plugin.json`, and `.claude-plugin/plugin.json`. To upgrade, remove the
  previous single `showxu-skills` plugin, refresh the `showxu-skills`
  marketplace, and install `core@showxu-skills` globally plus any domain
  plugins needed per project; update direct links to
  `plugins/<plugin>/skills/<skill>/` and any composite GitHub Action `uses:`
  reference from `showxu/skills/skills/github-readme-design/scripts` to
  `showxu/skills/plugins/core/skills/github-readme-design/scripts`.
- Retired four skills covered by vendor-official suites (`skill-creator`,
  `frontend-design`, `web-artifacts-builder`, and `webapp-testing`), moving the
  shared package validator to `scripts/validate_skill_package.py`.
- Upgraded `agent-evolver` for multi-host governance: co-loaded memory and
  session-observed host context with secret-safe probing, surface self-check
  procedures, output-shaping choreography and cross-source conflict reporting,
  six evaluation dimensions including scope placement, vendor source map
  (`references/vendor-sources.md`), and vendor-retirement caller-decoupling
  gates.
- Compressed all 51 retained skill descriptions to fit within a repository-enforced
  280-character per-skill budget (`scripts/check_repository.py`) and removed
  retired model slugs and host-specific phrasing from universal skills.

## 0.1.7

- github-repo-steward governance shows how the owner can enable signing for
  GitHub clones once: copyable commands with placeholders put the signing
  settings in a file that global config includes only for GitHub remotes,
  with none of them in global config itself, and generate the personal
  allowed-signers list from the account. The recommended layout keeps global
  config, the signing file and the personal list in Git's XDG directory,
  `~/.config/git/`.
  `user.signingkey` takes the private-key path with its `.pub` beside it.
  Clones that take owner commits need nothing when they inherit identity and
  signing; otherwise they get local settings from
  `scripts/configure-signing.sh`.

## 0.1.6

- github-repo-steward configures a clone's identity, SSH signing and
  allowed-signers list on its own with `scripts/configure-signing.sh`, without
  the push gate; `scripts/configure-clone.sh` still requires its checks and
  now delegates signing to it. Both write only settings the clone does not
  already inherit, and use `ALLOWED_SIGNERS` when set, otherwise the clone's
  local list, otherwise an inherited list that already authorizes the owner,
  otherwise `allowed_signers` in the repository's common Git directory, which
  all worktrees share and which survives removing a worktree. They append the
  owner's line when no line authorizes the owner's key for Git signing and keep
  every other signer; an inherited list, a symbolic link or repository content
  is only read, and an inherited list without the owner's key is reported.
- github-repo-steward governance defaults to signing configured once per
  machine in global Git config and inherited by clones. The owner's keys
  registered on GitHub are the source of truth: the personal list holds only
  them and is regenerated from the account after a reinstall or rotation, and a
  committed list holds only signers no account publishes, such as release
  automation, under a repository's `.github/` or its organization's `.github`
  repository.

## 0.1.5

- agent-evolver re-evaluates a skill collection, named skills or a set of
  instruction units for a new model, host or agent-tool version, or for newly
  published official agent guidance, and applies only the findings the user
  approves. Audits are read-only and measure each item's listing and context
  cost; guidance audits cover only the items a recommendation concerns.
  Approved cleanup follows a fixed order with removal accounting and
  before/after trigger evals. Instruction changes edit units and are verified
  by regeneration, doctor and readback in fresh sessions.
  `scripts/usage_counts.py` counts skill use per host, apart from maintenance
  of the collection's own repository.
- agent-evolver no longer runs scheduled evolution batches or delivers pull
  requests and issues itself, and its official-knowledge and Codex-experience
  topics and `scripts/collect_evidence.py` are replaced by the audit above.
  Request an upgrade audit after a model, host or agent-tool release instead
  of scheduling agent-evolver.

## 0.1.4

- repository-docs and the GitHub stewards edit the instruction units of a
  repository that generates `AGENTS.md` with the `agents` CLI and regenerate,
  instead of editing the generated file. The stewards keep organization-shared
  units in `.github`'s `.agent/instructions/shared/` and commit a repository's
  units, declaration, lock and generated `AGENTS.md` together.

## 0.1.3

- Framework icons support layered custom glyphs with per-part colors or linear
  gradients, surface-only details, and texture paths in face units. Icon glyph
  policy belongs to the owning project.
- Terminal demos soft-wrap wide command and output lines within the 830 px
  canvas, with dim continuation markers and unwrapped accessible transcripts.
  Recordings whose lines fit retain identical SVG bytes; titles must still fit.
- GitHub stewardship separates `.github` rules/data from independently versioned
  `github-workflows` automation, promotes checks shared by two members, and uses
  lowercase repository-owned `scripts/` with script-free templates. Member CI
  requires `policy` and `validate`; shared changes pass fixtures and a
  representative member before rollout. To upgrade an existing organization,
  move reusable workflows and checkers into `github-workflows`, repin member
  callers, move member-specific helpers to `scripts/`, and align required
  checks with the resulting `policy` and `validate` contexts.
- Profiles, social previews and terminal SVGs render/check locally and commit
  their outputs. Member dashboards compare membership with the current public
  catalog and regenerate locally when it drifts. To upgrade, replace CI
  presentation rendering with local render/check commands and committed
  outputs, and use ecosystem validation's `demo` switch for CI recording checks.
- `github-readme-design` supports `terminal check --recording-only` and the
  Action's `recording-only` input for the ecosystem validation `demo` switch,
  with recording diffs and no DESIGN, font or SVG requirement.
- `github-repo-steward` creates a new repository from the template its
  organization declares and replaces the declared identity values with
  `scripts/apply_template_identity.py`; without a template it assembles the
  repository from the ecosystem initializer, the docs skill export and the
  standard.
- Skills track work done in place in the task plan and file issues only for
  work handed to another owner or recorded publicly (`github-flow`,
  `github-org-steward`, `coding-plan`, `repository-docs`, `pyproject-docs`).
- The `showxu-skills` plugin manifest for Codex is the portable Agent Plugins
  `plugin.json` at the repository root, with the Codex interface under
  `extensions.com.openai`; `.codex-plugin/plugin.json` is removed. Codex needs
  CLI 0.147.0 or later to install the plugin. `skill-creator` publishes Codex
  plugins with the root manifest and checks the Codex inventory in the
  installed cache. To upgrade, install Codex CLI 0.147.0 or later, run
  `codex plugin marketplace upgrade showxu-skills` and
  `codex plugin add showxu-skills@showxu-skills`, verify the installed version,
  then restart Codex. Update custom manifest readers to use `plugin.json`.

## 0.1.2

- Keep version rules only in `VERSIONING.md` and a repository's release facts
  and mechanics in its release reference. `pyproject-docs` writes
  `docs/reference/release.md`, with a compatibility surface section, in place
  of `docs/architecture/versioning-and-release.md`; its agent guide routes,
  review rule, indexes and export checks follow it. To upgrade a project, move
  the old document's facts into the release reference and update inbound
  links; its rules are VERSIONING's.
- `github-repo-steward` reports documents that restate version rules as
  duplicate owners, `github-org-steward` routes member documentation to the
  ecosystem documentation skills, and `repository-docs` places release
  mechanics in `docs/reference/release.md`.
- `skill-creator` places a collection's version source and mirrors in its
  VERSIONING.
- The `VERSIONING` template's release timing no longer describes how other
  repositories reference a release; workflow integration guides and release
  references own that.

## 0.1.1

- Document GitHub's social-preview upload eligibility: public repositories,
  and private repositories that already have an uploaded image; only public
  repositories share the preview.
- Verify GitHub social-preview uploads by decoded RGBA pixels and organization
  avatars by PSNR, with read-only receipts, bounded cache retries and upload
  verification in organization audits.

## 0.1.0

- Ship the `showxu-skills` plugin for Claude Code and Codex, with marketplace
  and direct skill installation routes.
- Provide skills for product planning and documentation, design and user
  experience, Web app implementation and testing, go-to-market and App Store
  work, software engineering and GitHub stewardship, and skill authoring and
  evaluation.
- Include the [TypeScript presentation toolchain](skills/github-readme-design/references/renderers.md)
  and [GitHub Action](skills/github-readme-design/scripts/action.yml): scripted
  terminal sessions rendered as light/dark SVGs, social-preview PNGs and
  public/member organization profiles, all from DESIGN tokens through the
  official DESIGN.md parser, with byte checks in CI.
- Describe the organization standard's reusable presentation and profile
  workflows: presentation assets follow each caller's catalog `kind`, logos
  match their recorded icon provenance, and member dashboards call the profile
  workflow from a job named `check`.
- Include presentation layout references for
  [developer products and organization profiles](skills/github-readme-design/references/design.md)
  and [apps](skills/github-readme-design/references/design-apps.md): GitHub
  presentation design sources in `.github/design/`, assets in
  `.github/assets/`, and consumed icon copies recorded in per-icon provenance.
- Provide DESIGN.md templates in Google's format, including the organization
  family template with every terminal, social preview and profile token.
- Observe member-profile catalog pins from reusable workflow callers in the
  organization steward.
- Define the steward's version policy: during 0.x, breaking changes bump MINOR
  and everything else PATCH; the owner begins the compatibility promise at
  1.0.0; a change releases once when it is complete, its in-progress commits
  are pinned by full SHA, and release pins carry `# vX.Y.Z`.
- Standardize `docs/` for repositories without an ecosystem documentation
  adapter, and name release points in ExecPlans that change anything released.
