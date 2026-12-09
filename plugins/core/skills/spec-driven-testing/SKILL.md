---
name: spec-driven-testing
description: "Design, write, and audit contract-grounded tests with Spec-Driven Testing (SDT) and TDD: extract behavioral contracts, enforce independent oracles, anti-weakening guards, zero-flaky async, truth tables, property/fuzz and parity checks. Not for production coding alone."
---

# Spec-Driven Testing (SDT)

In AI-assisted engineering, **executable tests in the repository (especially declarative truth tables and contract tests) are the real source of truth — and unconstrained LLMs quietly write weak, implementation-echoing tests unless synthesis is grounded in explicit behavioral contracts.**

SDT constrains **low-entropy invariants and test oracles**, leaving internal implementation and refactoring free inside the fence. Empirical evaluation (Google Research, *SpecOps '26*, `arXiv:2608.17177`) confirms **Contract Coverage** — not raw line coverage — drives bug detection (54.9% detection when the violated contract is documented vs. 19.4% when missing, `p = 3.62e-14`).

```text
Human control plane                Executable fence                   Execution plane
Lock contracts (<D,Pre,Post,Sug>)  Compiled into strict tests         Free implementation & refactor
(or declarative truth tables)      (Anti-weakening + Revert-Red)      (Break any invariant -> instant Red)
```

## When Not To Use

- Do not use this skill for standalone production feature coding or refactoring with no test authoring, hardening, or audit scope.
- Do not use this skill for heavyweight Spec-Driven Development (SDD) — never generate prose specs for ordinary business features, volatile copy, or ephemeral numbered feature folders (`001-feature/{spec,plan,tasks}.md`).
- Do not use this skill for browser visual polish, manual QA test-plan administration, or external test-platform workflows outside repository code tests.

---

## 1. Execution Model & Path Invariants

**TDD (`RED -> GREEN -> REFACTOR`) is the single execution loop.** Unit TDD, BDD (domain vocabulary), ATDD (acceptance criteria), and Contract TDD (cross-module or Fake-vs-Real parity) are granularity modes of that loop. **SDT** governs the contract oracle before test synthesis runs.

### Cost-Aware Anti-SDD Gate

Two-phase contract extraction adds ~38% token overhead and prose rots fast on volatile logic. **Default to zero standalone Markdown spec files** — put truth tables and behavioral rules directly in executable tests:

| Write Explicit Contract First | Skip Prose Contract — Go Straight to Red Test |
| :--- | :--- |
| Security, auth, policy, or redaction boundaries | Ordinary business features & CRUD flows |
| Multi-condition decision truth tables & validation rules | Local bug reproduction (the failing test *is* the spec) |
| State machines, leases, expiry, and teardown invariants | Volatile UI layouts or rapidly changing copy |
| Cross-module protocols or Fake-vs-Real parity contracts | Internal pure-helper refactoring |
| Brownfield hardening of complex or bug-prone modules | One-off scripts, prototypes, or single boundary checks |
| Load-invariant complexity / allocation ceilings | Trivial pass-through wrappers |

### Contract & Test Path Rules

- **Brownfield contract sheets (`<D, Pre, Post, Sug>`)**: Temporary working drafts only (in conversation or a gitignored scratch area such as `.agent/`). **Do not commit them** once tests are synthesized — the committed test suite is the single source of truth.
- **Durable subsystem contracts** (only for low-entropy, high-risk core subsystems that pass the gate above): Place in the repository's existing architecture/docs convention, or default to `docs/contracts/<domain>.md` when none exists. Keep one living, domain-named file per subsystem with at most 5 blocks: (1) Constitution red lines, (2) Decision truth tables, (3) State machines & closed error matrix, (4) Load-invariant SLOs, (5) 1:1 traceability matrix to live test suites. **Any prose clause without a live test is dangling prose: compile it into a test or delete it.**
- **Test file placement**: Follow the target repository's existing test directory and naming conventions (`tests/`, `Tests/`, `__tests__/`, `*_test.go`, etc.). Keep offline fast tiers separated from env-var-gated Live/E2E tests, and keep shared harnesses/fixtures separated from test cases.

**Revisability law:** Contracts lock *external behavior*, never internal call sequences, and refactoring may tighten a contract when code exposes a truer invariant.

---

## 2. Two Operational Workflows

### Workflow A — Greenfield (Contract -> Clarify -> HITL -> Red -> Green -> Refactor -> Lock)

1. **Contract**: Encode the truth table, state transitions, or invariant directly as declarative test data (and update the subsystem's durable contract file only for high-risk core modules).
2. **Clarify**: Fill every blank cell before coding (error paths, expiry, concurrency, hostile input, degraded dependencies).
3. **HITL**: On high-stakes security, policy, or ambiguous intent, get a brief human sign-off on the decision table before coding.
4. **Red**: Express rows with the test framework's native parameterization; confirm failure on the target assertion.
5. **Green**: Write minimal production code behind clean port boundaries.
6. **Refactor**: Extract stateless Harness helpers; tighten contracts if implementation reveals an edge gap.
7. **Lock & Trace**: Turn every shipped bug and P0/P1 review finding into a permanent minimal regression test; delete any dangling contract prose.

### Workflow B — Brownfield Two-Phase SDT (Hardening Existing Codebases)

Operationalizes Google Research's two-phase framework (`arXiv:2608.17177`) with empirical countermeasures and bounded execution rules:

#### Phase I: Contract Extraction (Build the Oracle First — Zero Test Edits Yet)
1. **Front-Load Repo Conventions**: Read the target repository's existing domain invariants, test layout, harness factories, and fixture conventions before extracting contracts so Phase II does not guess test structure.
2. **Aggregate Intent — Never Echo Bugs**: Cross-reference source code with docstrings, caller sites, existing docs/RFCs, and git history to infer *intended* behavior. When source behavior contradicts docstrings, callers, or reasonable invariants — or hits an undefined boundary — mark the clause explicitly as **`Suspected Bug / Ambiguous`** rather than ratifying buggy behavior into `Post_c`.
3. **Extract `<D_c, Pre_c, Post_c, Sug_c>` per unit** — audit **public APIs AND critical private helpers, codecs, parsers, and handlers** (countering *Omission of Methods*):
   - `D_c`: concise intended behavior.
   - `Pre_c`: required inputs, state preconditions, ordering/negative constraints ("must NOT do X"), authorization gates.
   - `Post_c`: guaranteed return values, **exact constants/error codes/key mappings** (no hand-waving), **data transformations** (normalization, parsing, math), **error/fallback paths**, state side-effects, and cleanup.
4. **Assertion-Based Coverage Audit**: Cross-reference existing tests. Mark every `Pre_c` / `Post_c` clause **`Tested (✓)`** or **`Untested (✗)`** based on **explicit assertions**, never mere line execution.
5. **Emit Concrete `Sug_c`**: For every `Untested (✗)` clause, specify the exact adversarial/boundary input and expected assertion.

#### Phase I -> II Gate: HITL Contract Review & Context Separation
- Surface the compact `<D, Pre, Post, Sug>` sheet plus any `Suspected Bug / Ambiguous` clauses so the human can resolve ambiguity and approve `Sug_c` **before test code is written** (skip pause only when the user explicitly requests autonomous execution on unambiguous contracts).
- **Context separation (high-risk modules)**: Prefer running Phase II synthesis (or independent test review) in a clean context seeded with the approved contract sheet, target interfaces, and test harness conventions so Phase I source-reading noise does not bias test oracles.

#### Phase II: Oracle-Driven Test Synthesis
1. **Zero Silent Drops**: Implement every approved `Untested (✗)` item in `Sug_c` with 1:1 tracking (countering *Omitted Scenarios*).
2. **Concrete Trigger Inputs**: Use real edge triggers — nulls, empty/whitespace, malformed Unicode, trailing delimiters, timezone/DST edges, exact sentinel constants, expiry edges, concurrent races (countering *Inadequate Input Data*).
3. **Strict Post-Condition Assertions**: Assert exact return values, error codes, and post-call state diffs — never "no crash" or overly broad matches (countering *Weak Assertions*).
4. **Hard File-Scope Lock**: During brownfield test hardening, **only modify test files (and build config strictly required to compile tests)**. Never silently edit production source files. Verify via `git diff --name-only` before reporting.
5. **Bounded Test Self-Repair (Max 2 Rounds)**: If newly synthesized test code fails due to compilation, harness wiring, or test-environment setup, allow **at most 2 targeted repair rounds** re-running only affected tests. Never alter contracts, weaken assertions, or touch production source during repair. If still failing after 2 rounds — or if a test exposes a real production bug — stop immediately, report `failed` with evidence, and open a separate production-fix task with revert-must-fail verification.

---

## 3. Defending Against the 10 Empirical AI SDT Failure Modes

Mandatory self-checks from empirical failure analysis (`arXiv:2608.17177` §5.3):

| Phase | Failure Pattern | Mandatory Countermeasure |
| :--- | :--- | :--- |
| **Phase I (Contract)** | 1. Omission of methods/helpers | Audit private helpers, codecs, parsers, and handlers — not just top-level facades. |
| **Phase I (Contract)** | 2. Missing error handling | Document every rejection, fallback, timeout, and degraded-dependency path. |
| **Phase I (Contract)** | 3. Omitted data transformations | Explicitly state normalization, field mappings, string/URL parsing, and math rules. |
| **Phase I (Contract)** | 4. Abstraction of constants | Pin exact literals, error codes, key names, limits, and formats — zero vague prose. |
| **Phase I (Contract)** | 5. Missing execution constraints | Record ordering guarantees, idempotency, teardown invariants, and negative "must NOT" rules. |
| **Phase II (Test)** | 6. Inadequate input data | Replace trivial happy-path fixtures with boundary, hostile, and real-world edge inputs. |
| **Phase II (Test)** | 7. Omitted scenarios | Account for every approved `Untested (✗)` clause 1:1 in the final report; zero silent skips. |
| **Phase II (Test)** | 8. Weak/missing assertions | Assert exact error codes, transformed outputs, and state diffs — never mere non-null / no-throw. |
| **Phase II (Test)** | 9. Flawed test logic | Avoid over-mocking, racy sleeps, or missing trigger actions that mask defects. |
| **Phase II (Test)** | 10. Invalid test code | Always compile and execute the real test runner before reporting. |

---

## 4. Independent Oracle, Anti-Weakening & Honest Evidence

1. **Zero assertion weakening**: Never relax an assertion, swallow errors/exceptions, or alter expected truth-table data to turn a red test green unless the contract itself is explicitly reviewed and revised first.
2. **Revert-must-fail verification**: Every new behavioral or regression test must fail *on the target assertion* if the production fix is reverted.
3. **Tests-as-Data & Clean Review**: Separate expected cases (data tables, golden fixtures) from runner logic so reviewers can audit oracles at a glance.
4. **Four-State Evidence Reporting (Zero Fabrication)**: Never treat source reading alone as behavior proof, and never fabricate missing fields or unexecuted results. Report every clause as one of:
   - `passed`: exact command/test name + observed outcome;
   - `failed`: reproduced failure + suspected contract violation or test-repair cap reached;
   - `unverified`: exact blocker preventing execution (e.g., missing live credentials / unsupported host);
   - `out of scope`: explicitly excluded.

---

## 5. Test Shapes, Determinism & CI Discipline

- **Test contracts, not internal call sequences**: Prefer stateful in-memory Fakes validated by a shared black-box Contract suite (Fake-vs-Real parity) over brittle interaction mocks (`calledTwice()`).
- **One reason to fail**: Isolated, parallel-safe Given/When/Then tests (~10–30 lines). Separate precondition guards from behavioral assertions; never call one test from another (share setup only through stateless Harness/Factory helpers).
- **Pure domain naming**: Name the rule under test; never leak ticket IDs, sprint numbers, or milestone tags into test or suite names.
- **Native table-driven parameterization**: Use the framework's native parameterized runner (e.g., pytest `parametrize`, Go `t.Run`, Jest `test.each`, Swift `@Test(arguments:)`) with a clear label per row; never hide cases inside an opaque loop.
- **Fixed seeds & zero-sleep async**: Property/fuzz tests must use and print a fixed seed on failure. Isolate all 6 sources of nondeterminism behind injected ports (**clock, randomness, filesystem, network, OS/hardware syscalls, shared global state**). Synchronize async flows with injected clocks, channels, barriers, or poll observers — never `sleep`. Clean unique temp directories in teardown. Gate Live/E2E suites behind an explicit opt-in env var (and a second opt-in for host-mutating tests).
- **Tiered verification & CI**: Keep PR gates blocking and fast (< 2 min: build + offline Unit/TDT + Property/Fuzz + Contract/Parity + compile-only benchmarks). Never gate PRs on shared-runner wall-clock latency; keep deterministic allocation/complexity checks separate from bare-metal benchmarks and scheduled Live E2E.

---

## 6. Red-Flag Audit Checklist

- [ ] Prose contract clause with no mapped live test (dangling prose), committed ephemeral `<D, Pre, Post, Sug>` sheet, or numbered `001-feature/` spec sprawl
- [ ] Phase I missed private helpers, exact constants, data transforms, negative constraints, or silently ratified a `Suspected Bug` as `Post_c`
- [ ] Phase II skipped approved `Untested (✗)` suggestions, used trivial happy-path inputs, or asserted only "no crash"
- [ ] Brownfield test-hardening run silently modified production source files or exceeded the 2-round test self-repair cap
- [ ] Test assertions weakened, errors swallowed, or expected truth-table values edited to turn a red test green
- [ ] New behavioral/regression test stays green when the production fix is reverted
- [ ] Mega-test asserting unrelated behaviors, tests calling other tests, ticket IDs in test names, or opaque loops hiding TDT rows
- [ ] Unseeded randomness, `sleep`-based async synchronization, or brittle interaction mocks
- [ ] Shared-runner wall-clock thresholds gating PRs, default-enabled tests mutating host state, or unexecuted checks reported as `passed`

## Additional Resources

- Durable contract template, Brownfield `<D, Pre, Post, Sug>` sheet + worked example, Four-State Evidence Report template, language-neutral TDT/Parity/Async templates, CI blueprint, and Reviewer Audit Protocol: [references/reference.md](references/reference.md)
- Durable trigger, boundary, and behavioral regression fixtures: [references/eval-fixtures.md](references/eval-fixtures.md)
