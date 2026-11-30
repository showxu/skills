# Skills Monorepo Scripts

Root scripts provide shared repository checks and helpers. See
[Skill Authoring](../docs/skill-authoring.md) for authoring and evaluation.

- `check_repository.py` checks the published tree, both manifests per plugin,
  shared versions, both marketplaces, and unique skill names. It validates
  every skill package and reports description lengths per plugin.
- `validate_skill_package.py` checks one skill package. Run
  `python3 -B scripts/validate_skill_package.py plugins/<group>/skills/<name>` from the root.
- `check_policy.py` checks the committed skill-collection publication content.
  Source identity and PR title validation use the pinned shared workflow.
- `upstream_manifest.py` re-exports the source-tracking manifest parser shipped
  in `plugins/skill-maint/skills/any-to-skill/scripts/upstream_manifest.py`.
