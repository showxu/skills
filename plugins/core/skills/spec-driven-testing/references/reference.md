# Spec-Driven Testing — Reference

Language-neutral templates for durable subsystem contracts, Brownfield Phase I/II contract audits (`arXiv:2608.17177`), Four-State Evidence Reports, TDT/Parity/Async structures, Four-Tier CI, and Reviewer Audit Protocol for [SKILL.md](../SKILL.md). Code snippets below use illustrative pseudocode/TypeScript-like notation; adapt idioms to the target repository's language and test framework.

---

## 1. Durable Subsystem Contract Template (`docs/contracts/<domain>.md`)

Create a durable contract file **only** for low-entropy, high-risk core subsystems (or place it inside the repository's existing architecture docs). Never spawn numbered ephemeral feature folders (`001-feature/{spec,plan,tasks}.md`). Every clause must map 1:1 to a live test:

```markdown
# <Domain> Behavioral Contract

## 1. Constitution (Hard Red Lines)
1. **Fail-Closed Policy**: Missing credentials, malformed tokens, or expired grants reject with `POLICY_DENIED`.
2. **Monotonic Narrowing**: A narrower scope or override may restrict permissions, never widen a base `DENY`.
3. **Idempotent Teardown**: Releasing a session twice is a no-op and leaks zero handles or timers.

## 2. Normative Decision Truth Table
| Precondition / Input | Policy State | Expected Outcome | Error Code |
| :--- | :--- | :--- | :--- |
| Valid request | Allowed | `ACCEPTED` | — |
| Expired token | Any | Rejected | `TOKEN_EXPIRED` |
| Base `DENY` + permissive override | Any | Rejected | `POLICY_DENIED` |
| Malformed input | Any | Rejected before I/O | `INVALID_INPUT` |

## 3. State Machine & Error Matrix
- `active -> closed` (explicit close or idle TTL via injected clock; passive status reads never extend TTL).
- Closed error codes: `INVALID_INPUT`, `TOKEN_EXPIRED`, `POLICY_DENIED`, `RATE_LIMITED`.

## 4. Load-Invariant SLOs
| Hot Path | Guaranteed Invariant |
| :--- | :--- |
| Token / host normalization (1,000 ops) | Bounded `O(len)` allocations, zero global locks |
| Rule matching across `n` rules | Linear `O(n)` or indexed `O(1)` lookup |

## 5. Executable Traceability Matrix (1:1)
| Contract Section | Live Verification Suite(s) |
| :--- | :--- |
| §1 Constitution | `AccessPolicyUnitTests`, `SecurityBoundaryTests` |
| §2 Truth Table | `AccessDecisionTableTests`, `StoreParityTests` |
| §3 State Machine | `SessionLifecycleModelTests` |
| §4 SLOs | `Benchmarks/AccessPolicyPerf` |
```

---

## 2. Brownfield Phase I Contract Audit Sheet (`<D, Pre, Post, Sug>`)

Use as a **temporary working sheet** during Phase I before editing any test file (do not commit ephemeral sheets; committed tests are the single source of truth). Inspect **public APIs AND critical private helpers, parsers, and handlers**, pinning exact constants, transforms, and any `Suspected Bug / Ambiguous` conflicts:

```markdown
## Phase I Contract Audit — `<Module / File>`
- **Intent sources read**: `<source file>`, `<docstrings/docs>`, `<caller sites>`, `<existing tests>`
- **Repo test conventions**: `<test dir>`, `<runner command>`, `<existing harness/fixtures>`

### Unit 1: `AccessPolicy.evaluate(request)` (public)
- **Description (`D_c`)**: Evaluates `request` against `basePolicy` narrowed by `overridePolicy` using an injected clock.
- **Preconditions (`Pre_c`)**:
  - [✓] `override.expiresAt` compared against injected clock (`AccessPolicyTests.expiredOverrideRejected`)
  - [✗] Negative constraint: permissive override MUST NOT widen a base `DENY` (`Untested`)
    -> **Sug-1**: Add TDT row with base `DENY` + override `ALLOW_ALL`, assert `POLICY_DENIED`.
- **Postconditions (`Post_c`)**:
  - [✓] Denied target returns exact code `POLICY_DENIED` (`AccessPolicyTests.deniedTarget`)
  - [✗] Transform & constant: host rule `"API.EXAMPLE.COM."` normalized (lowercased, trailing `.` stripped) and label-bounded (`evilexample.com` MUST NOT match `example.com`)
    -> **Sug-2**: Parameterized TDT over `["example.com", "sub.example.com", "API.EXAMPLE.COM.", "evilexample.com", "example.com.evil.org"]`.

### Unit 2: `UrlValidator.parse(raw)` (private helper)
- **Description (`D_c`)**: Rejects malformed or hostile URLs before policy evaluation or network I/O.
- **Postconditions (`Post_c`)**:
  - [✗] **Suspected Bug / Ambiguous**: Docstring says embedded userinfo (`https://allowed.com@evil.com/`) must be rejected with `INVALID_INPUT`, but current code strips userinfo and continues.
    -> **Sug-3 (pending HITL ruling)**: Confirm rejection is intended; assert `INVALID_INPUT` and zero calls to downstream client spy.

---
### HITL Checkpoint & Phase I -> II Handoff
- Confirm `Pre_c` / `Post_c` reflect intended behavior and rule on `Suspected Bug / Ambiguous` (`Sug-3`).
- Approved suggestions for Phase II: `[Sug-1, Sug-2, Sug-3]`.
- Phase II file-scope lock: **test files only**; production source read-only; max **2** self-repair rounds on test compilation/harness failures.
```

---

## 3. Four-State Verification Evidence Report Template

Use at the end of Phase II or any suite audit so zero clauses are silently dropped or fabricated:

```markdown
## SDT Verification Summary
- **Revision / Scope**: `<git rev or working tree>`
- **File-Scope Check**: `git diff --name-only` -> test files only (production source untouched)
- **Command Run**: `<test runner command>` -> `<N>/<N> passed`
- **Self-Repair Rounds Used**: `0 / 2`

| Contract / Sug ID | Status | Evidence / Notes |
| :--- | :--- | :--- |
| `Sug-1` (monotonic narrowing) | `passed` | `AccessPolicyTests.baseDenyCannotBeWidened` |
| `Sug-2` (host label boundary) | `passed` | `HostMatcherTests.labelBoundaryTable` (5/5 rows) |
| `Sug-3` (URL userinfo reject) | `failed` | Reproduces prod bug: `UrlValidator.parse` accepted userinfo; opened separate fix task |
| `Live TLS handshake` | `unverified` | `LIVE_TESTS` unset (offline CI environment) |
| `Visual layout polish` | `out of scope` | Excluded from behavioral contract suite |
```

---

## 4. Test Double Taxonomy

| Term | Responsibility | Neutral Examples |
| :--- | :--- | :--- |
| **Fixture** | Read-only static data or golden payload | golden JSON, synthetic CSV, `tests/fixtures/` |
| **Fake** | Lightweight *stateful* in-memory implementation of the real interface | `InMemorySessionStore`, `FakeClock` |
| **Stub / Spy** | Minimal controlled responder or side-effect recorder | `StubHttpClient`, `RecordingAuditSink` |
| **Harness** | Stateless factory assembling SUT + doubles + temp dir per test | `AccessPolicyTestHarness` |

---

## 5. Table-Driven Test (TDT / Tests-as-Data) Template

Illustrative language-neutral pattern (adapt to pytest `parametrize`, Go `t.Run`, Jest `test.each`, Swift `@Test(arguments:)`, etc.):

```ts
type DecisionRow = {
  label: string;
  expired: boolean;
  baseAllowed: boolean;
  overrideAllowed: boolean;
  expectedAllowed: boolean;
  expectedError: ErrorCode | null;
};

const truthTable: DecisionRow[] = [
  { label: "valid + allowed -> accepted", expired: false, baseAllowed: true, overrideAllowed: true, expectedAllowed: true, expectedError: null },
  { label: "expired override -> TOKEN_EXPIRED", expired: true, baseAllowed: true, overrideAllowed: true, expectedAllowed: false, expectedError: "TOKEN_EXPIRED" },
  { label: "base DENY + permissive override -> POLICY_DENIED", expired: false, baseAllowed: false, overrideAllowed: true, expectedAllowed: false, expectedError: "POLICY_DENIED" },
  { label: "base ALLOW + restrictive override -> POLICY_DENIED", expired: false, baseAllowed: true, overrideAllowed: false, expectedAllowed: false, expectedError: "POLICY_DENIED" },
];

// Use the host framework's native parameterized test API so every row reports independently:
testEach(truthTable, (row) => {
  const harness = AccessPolicyHarness.make({
    clockNow: row.expired ? T_AFTER_EXPIRY : T_BEFORE_EXPIRY,
    baseAllowed: row.baseAllowed,
    overrideAllowed: row.overrideAllowed,
  });

  const decision = harness.policy.evaluate(SAMPLE_REQUEST);
  assertEqual(decision.allowed, row.expectedAllowed);
  assertEqual(decision.errorCode, row.expectedError);
});
```

When a durable contract file exists for the subsystem, keep the truth table rows synchronized 1:1 with the test table.

---

## 6. Fake-vs-Real Contract Parity Template

Run the **identical black-box contract suite** against both the stateful in-memory Fake and the real implementation wired to deterministic ports. This eliminates mock drift: the Fake is provably faithful because it passes the same contract.

```ts
const backends = [
  { label: "InMemoryFakeStore", makeStore: () => new InMemorySessionStore(fakeClock) },
  { label: "RealSqliteStore", makeStore: () => new SqliteSessionStore(tempDir(), fakeClock) },
];

describeEach(backends, (backend) => {
  test("expired session is rejected and purged without reviving TTL on read", () => {
    const store = backend.makeStore();
    const id = store.create({ ttlSeconds: 60 });
    fakeClock.advance(61);
    assertThrowsCode(() => store.get(id), "TOKEN_EXPIRED");
  });

  test("closing a session twice is idempotent", () => {
    const store = backend.makeStore();
    const id = store.create({ ttlSeconds: 60 });
    store.close(id);
    store.close(id); // must not throw
    assertThrowsCode(() => store.get(id), "SESSION_CLOSED");
  });
});
```

Prefer small focused parity tests over one mega-test so each broken invariant yields an isolated failure signal.

---

## 7. Deterministic Async Template (No `sleep`)

```ts
test("cancellation aborts a queued waiter without racing the lock holder", async () => {
  const waiterRegistered = new Barrier();
  const queue = new WorkQueue({ onWaiterEnqueued: () => waiterRegistered.release() });

  const holder = await queue.acquire();
  const controller = new AbortController();
  const waiterPromise = queue.acquire({ signal: controller.signal });

  await waiterRegistered.wait(); // deterministic synchronization, zero sleep
  controller.abort();

  await assertRejectsCode(waiterPromise, "ABORTED");
  holder.release();
});
```

Where an observer or barrier seam does not exist yet, **inject a clean test seam or fake clock** rather than adding a `sleep`.

---

## 8. Four-Tier CI Blueprint

```yaml
jobs:
  # Tier 1: blocking PR gate — fast (<2 min), deterministic, offline, zero flake
  pr-verify:
    runs-on: ubuntu-latest
    steps:
      - run: <build-command>
      - run: <offline-unit-tdt-property-parity-test-command>
      - run: <compile-only-benchmark-command>   # compile-only: never gate PRs on wall-clock timing

  # Tier 2 (optional): load-invariant metrics only
  pr-deterministic-perf:
    runs-on: ubuntu-latest
    steps:
      - run: <allocation-or-complexity-check-command>

  # Tier 3: bare-metal benchmarks — dedicated, idle hardware
  bare-metal-benchmarks:
    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'
    runs-on: [self-hosted, bare-metal]
    steps:
      - run: <benchmark-run-command>

  # Tier 4: live E2E — dedicated runner with explicit opt-in credentials/env
  live-e2e:
    if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'
    runs-on: [self-hosted, live-e2e]
    env:
      LIVE_TESTS: "1"
      # LIVE_MUTATING_TESTS: "1"   # second opt-in for host- or state-mutating cases
    steps:
      - run: <live-e2e-test-command>
```

---

## 9. Reviewer / Handoff Audit Protocol

When auditing a test suite (ideally from a clean, read-only reviewer context) or handing off a repository:

1. **Contract Coverage** — check whether private helpers, exact constants, data transforms, negative constraints, and error paths are explicitly asserted (not just line-executed).
2. **File-Scope Integrity** — in brownfield test-hardening PRs, check `git diff --name-only` to confirm production source files were not silently edited.
3. **Isolation** — run repeatedly and in shuffled/parallel order; zero cross-test coupling.
4. **Oracle Strength** — check for tautologies, swallowed exceptions, weakened assertions, or tests that stay green when the production fix is reverted.
5. **Granularity** — inspect `max(assertions per test)`; split mega-tests into native parameterized cases or extract a Harness.
6. **TDT Coverage** — every truth table, enum branch, error code, and validation boundary uses native parameterization, not opaque inline loops.
7. **Determinism** — grep for `sleep`, real external hosts, hardcoded `/tmp/` paths, and unseeded randomness.
8. **Regression Ratchet** — every P0/P1 fix has a dedicated minimal test that fails on the target assertion if reverted.
9. **Traceability & Four-State Evidence** — any durable contract clause maps 1:1 to a live test, and the final report classifies every item as `passed / failed / unverified / out of scope` with zero fabricated results.
10. **Host Safety** — no default-enabled test mutates host settings, writes outside isolated temp dirs, or triggers interactive OS prompts.

### Generic Red-Flag Quick Grep (Adapt Path `<tests-dir>` to Repo Layout)

```bash
git diff --name-only                                              # brownfield sanity: test files only
rg -n 'sleep\(|time\.Sleep|Task\.sleep|setTimeout\(' <tests-dir>  # racy sleep synchronization
rg -n '/tmp/[a-zA-Z0-9_-]' <tests-dir>                            # hardcoded shared temp paths
rg -n 'Math\.random|random\.random|rand\.Int|arc4random' <tests-dir> # unseeded randomness
rg -n 'catch\s*\{\s*\}|except\s*.*:\s*pass|try\?\s+' <tests-dir>  # swallowed errors
rg -n 'JIRA-|ISSUE-|TODO|FIXME|phase-[0-9]|milestone-[0-9]' <tests-dir> # ticket/milestone leakage
```
