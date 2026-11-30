# Upgrade Audit

## Host facts

Before judging items, establish for each host the scope targets, at the
versions being evaluated:

- how skills, native plugins, rules and memory are listed and loaded: what
  stays visible in every session, what loads on invocation, what loads on
  demand;
- the listing budget and what the host drops or truncates when a collection
  exceeds it;
- per-description limits, per-rule byte limits (for example Antigravity's
  per-rule file ceiling) and any separate trigger field;
- what is re-attached after context compaction, and its size limit;
- how instruction files, memory files and host-injected context (MCP
  instructions, hooks, output styles) are discovered and combined across
  global, project and nested levels.

Take these from the host's official documentation and confirm uncertain ones
with a bounded local probe per host surface (desktop app, interactive CLI,
headless execution), such as the host's doctor/context report, plugin listing
JSON, or a session self-check probe:

1. **Direct surface diagnostics:** run read-only diagnostics (`agents doctor`,
   plugin listing JSON, rendered file byte counts, or host `/context` / doctor
   reports) and record them as **direct observation**.
2. **Bounded session self-check probe:** on each applicable surface, start a
   fresh session with no file/shell tools and ask it to list the active
   top-level rule headings (or confirm one known non-sensitive marker) and
   report any skill-listing truncation notice or injected MCP/hook formatting
   constraint it received. Record the reply explicitly as **model
   self-report**; never substitute it for a measured file or listing check.
3. **Unreachable surfaces:** mark any surface that cannot be probed (such as a
   signed-out host or a desktop UI without CLI parity) as `unresolved` with
   what was tried.

Never read secret-bearing host settings or MCP credential configs during
probes; inspect only session-observed text or redacted diagnostic summaries.

Record each fact with its source and date; do not copy a number from an older
audit without checking it. When a fact cannot be established, such as the
active model or the rendered listing, record it as unresolved with what was
tried, and report the measurements that depend on it as conditional on it.

## Dimensions

Evaluate every item on all six:

1. **Capability gain.** What the item gives the current model that it does not
   do reliably without it: domain knowledge, engineering decisions, platform
   or compatibility constraints, tool interfaces, safety gates. Name what is
   generic knowledge the model already has, and what duplicates another item or
   a vendor-official plugin.
2. **Trigger quality.** Whether the description names the real tasks, is too
   broad or too narrow, enumerates synonym phrases instead of concrete intent,
   overlaps a neighbour, or would miss or misfire. Mark which of these were
   shown by evals and which are inferred.
3. **Context cost.** Separate always-visible metadata, the loaded body,
   on-demand references, memory and observed host-injected context. Measure the
   scope against each host's listing budget and per-rule ceilings; note bodies
   whose critical rules fall outside what survives compaction. Without a
   verified threshold, report the measurement, not "over budget".
4. **Conflicts, duplicated work and output-shaping choreography.**
   Contradictions across instructions, skills, memory and host-injected
   context; silent dual-loads (such as a skill loaded both as a standalone
   symlink and inside a native plugin); repeated checks; extra tasks an item
   imposes; rigid output-shaping choreography (forced banners, step preambles,
   pep-talk checklists or boilerplate templates) that degrades answer
   readability without task value; reference cycles. Flag contradictions and
   harmful overlap, not working identical copies across isolated scopes.
5. **Freshness.** Model capability assumptions, hardcoded retired model slugs,
   host-specific phrasing inside universal skills, tools, APIs, platform
   versions and facts that no longer hold. File age is a lead, not evidence.
6. **Target-model fit and scope placement.** Whether the item matches the
   models and hosts that actually load it, and whether it belongs in:
   - **Always-on global core:** lightweight cross-repository workflow used
     across projects.
   - **Vendor-official host plugin:** capability already shipped by a target
     host's official plugin suite (prefer native plugin management over a
     local mirror).
   - **Project-enabled domain plugin:** domain collection installed globally
     with default disabled state and enabled per active project.
   - **Project-private skill:** workflow specific to one repository's private
     layout or state.
   - **Retire to vendor-official receiver:** superseded local skill whose
     retained rules are covered by an official replacement.

## Findings

- **Confirmed Defect:** evidence shows the item is wrong, broken or harmful.
- **Optimization Candidate:** an improvement with a tradeoff the user decides.
- **Needs Verification:** a plausible problem the available evidence cannot
  settle; name the check that would settle it.

Each finding names its evidence location — a `file:line` citation for
repository, instruction or memory files, or the host surface plus an
identifiable, redacted session observation when citing session-only host
context without reading secret-bearing config files — along with the evidence,
the impact and the confidence.

## Recommendations

- **Keep:** the item earns its cost in its current scope as it is.
- **Simplify:** keep the capability and cut what the model no longer needs,
  what duplicates another owner, or what belongs in references.
- **Re-scope:** keep the item but move it to a better plugin group, project-
  enabled scope or project-private owner to cut idle global listing cost.
- **Verify:** run the named check before deciding.
- **Retire:** only after a with/without comparison on representative cases,
  including boundary and safety cases, repeated enough to see run-to-run
  variation, shows no loss — or after confirming a vendor-official receiver
  covers the retained capability under real discovery and use — and after
  checking all repository script/CI callers and confirming any retained
  assets' receiver.

Prefer consolidating or re-scoping to deleting. Keep domain knowledge,
compatibility rules and safety constraints unless evidence shows they are
wrong.

Update an existing owner before proposing a new skill. Propose a new skill
only when repeated evidence shows a distinct workflow with a precise trigger
whose upkeep costs less than the repeated agent cost. New skills, splits,
re-scoping into plugin groups, renames and retirements are architecture
decisions for the user.

## Overlap

Judge overlap from what each item actually owns: its responsibility,
independent assets, source identity and the host conditions it serves.
Similar names do not prove redundancy, and different vendor wording does not
prove conflict. Distinguish harmful contradictions or dual-loads from working
copies intentionally maintained across isolated scopes. When either side or
its source changes, recheck the judgment.

## Measurement and Evals

- Listing size: sum the always-visible text per host. Use the repository's own
  listing check or `agents doctor` / `agents audit` when available. Convert
  characters to tokens only with a stated ratio or a tokenizer.
- Trigger evals: prompts in the user's own words that do not name the skill,
  plus prompts that must not trigger it. Start from each item's fixtures and
  from past failures turned into cases (see [Evidence](evidence.md)). Run them
  before and after a change on the same host version; report hits, misses and
  runs per case.
- Capability comparison: the same cases with and without the item, graded by
  deterministic checks where possible and a written rubric otherwise.
- For Claude Code, `claude plugin eval` runs trigger and with/without
  comparisons for a plugin's skills; it loads only that plugin, so it measures
  isolated precision. Reproduce listing competition separately with the full
  installed set when that matters.
- Follow the repository's skill-authoring contract (or the target host's
  official skill-authoring eval flow) for fixture shape and grading.
- Before running an eval tool, check where it writes results and caches and
  whether it publishes them; turn publication off. During a read-only audit,
  run it only when everything it writes stays in system temporary
  directories. Otherwise, and for items without fixtures, report zero runs and
  put the evals in the cleanup plan.
- Report the cost of an eval plan separately from context cost: runs, model,
  and expected time or spend.

## Guidance Audits

New official guidance changes what is recommended, not what the model can
do, so audit only what it touches:

1. Read the guidance as vendor guidance (see [Evidence](evidence.md)) and list
   its concrete recommendations, each with its model, host and task
   conditions. Skip statements with no concrete recommendation.
2. For each recommendation, find the items in scope it concerns: rules it
   would change, contradict or make redundant. A recommendation that concerns
   no item is reported as not applicable.
3. Evaluate those items on the dimensions the recommendation affects, using
   the same evidence and eval rules as a full audit.
4. Report one row per recommendation: the recommendation and its conditions,
   the affected items with their evidence location (`file:line` or host surface
   + redacted session observation), the proposed change or "no change", and the
   evidence. Changes to the user's principles, permissions or validation
   standards are listed as decisions for the user.

## Report

1. Scope, host surfaces and model versions, and the host facts with their
   sources and dates (separating direct observations from self-report).
2. Inventory and coverage: every item (skills, instructions, memory, observed
   host context), how deeply it was read, what was run.
3. Measurements: listing share per host, body and reference sizes, usage
   counts, trigger and comparison results, each with its method.
4. Cross-source conflicts, duplicates and output-shaping choreography:
   contradictions, silent dual-loads, harmful overlap across co-loaded sources
   and harmful output formatting imposed by any instruction, skill, memory or
   observed MCP/hook source (leaving working isolated copies undisturbed).
5. Problem matrix, ranked by benefit and risk: class, evidence location
   (`file:line` or host surface + redacted observation), evidence, impact,
   confidence, recommendation.
6. Per-item recommendation (Keep / Simplify / Re-scope / Verify / Retire) and
   target scope placement with a one-line reason.
7. Blind spots: what could not be read, run or verified, and why.
8. Cleanup order, validation method and acceptance criteria for each step.
9. Decisions the user needs to make.

Deliver the report in the conversation. Save it to a file only when the user
asks, at the location the user approves. The next audit of the same scope
starts from the latest report's versions and decisions.
