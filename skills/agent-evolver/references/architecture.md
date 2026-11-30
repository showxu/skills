# Agent Evolver Maintenance Architecture

The skill re-evaluates skills, instruction units, memory and session-observed
host context when models, hosts or agent tools change. It has two modes over
one method: a read-only upgrade audit, and cleanup of the findings the user
approves.

- `SKILL.md` owns the trigger, modes, inputs, workflow, deterministic/semantic
  boundary and result.
- `references/upgrade-audit.md` owns host facts and surface probes, the six
  dimensions (including target-model fit and scope placement), guidance audits,
  finding classes, recommendations, overlap, measurement and the report.
- `references/cleanup.md` owns the order, vendor-official retirement and caller
  decoupling gates, removal accounting, validation and delivery of approved
  changes.
- `references/instructions.md` owns how instruction files, memory and observed
  host context are produced, evaluated, changed and verified.
- `references/evidence.md` owns source classes, the deterministic-vs-semantic
  boundary, vendor guidance rules, secret-safe observation, version evidence
  and usage evidence; `references/vendor-sources.md` is the machine-discoverable
  source map for primary vendor guidance links.
- `references/eval-fixtures.md` owns behavior cases.
- `scripts/collect_sources.py` lists declared sources for exact skills.
- `scripts/usage_counts.py` counts skill use in local session logs, with
  maintenance sessions counted apart; `tests/` covers it.
- `references/licenses.md` and `LICENSE.dimillian` own retained attribution.
- `agents/openai.yaml` owns manual-entry metadata.

The caller supplies the scope, the target versions and evidence access.
Installation, native plugin management and the instruction rendering tool
(`agents-tools`) keep their own owners and deterministic diagnostics.

When maintaining this skill, read `SKILL.md` and this map, then only the
references and scripts the change affects. Preserve the read-only audit, the
approval gate before any target change, the with/without or verified-official-
receiver requirement for retirement, secret-safe observation, and the
units-not-rendered-files rule. Follow the repository's skill-authoring contract
and package validator when editing or testing this skill.
