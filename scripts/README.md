# Skills Monorepo Scripts

Root scripts provide shared repository checks and helpers. See
[Skill Authoring](../docs/skill-authoring.md) for authoring and evaluation.

- `check_repository.py` checks the published tree, plugin manifests and
  shared versions, and runs package checks across the collection.
- `validate_skill_package.py` checks one skill package. Run
  `python3 -B scripts/validate_skill_package.py skills/<name>` from the root.
- `check_policy.py` checks the committed skill-collection publication content.
  Source identity and PR title validation use the pinned shared workflow.
- `upstream_manifest.py` manages the source-tracking manifest.
