---
name: macos-power-management
description: "Diagnose macOS sleep, Clamshell Sleep, DarkWake flapping, Screen Sharing blackouts, and MDM screenLock delays, and review opt-in host-app IOKit prevent-sleep and CGVirtualDisplay designs. Not for installing LaunchAgents or modifying global pmset automatically."
---

# macOS Power Management Diagnostics & Design

Systematic troubleshooting workflow, verified macOS kernel/`powerd` principles, and host-app design rules for keeping a Mac awake and unlocked without external hardware (no HDMI/USB-C dummy plug).

> **Scope boundary**: This skill provides **read-only diagnostics** and **engineering principles**. Keep-awake runtime behavior belongs inside the host desktop app or driver component (e.g., an opt-in power-assertion controller), **not** as binaries or `LaunchAgent`s installed by a skill.

## When Not To Use

- Do not use this skill to install `LaunchAgent` / `LaunchDaemon` plists, deploy background keep-awake binaries, or automatically mutate global `pmset` settings on the user's Mac.
- Do not use this skill to bypass MDM profiles, defeat lock-screen security controls, or unlock a locked macOS session.
- Do not use this skill for Linux/Windows power management or unrelated macOS system-integrity audits.

## Step 1: Run the Read-Only Diagnostic Audit

Always gather facts before guessing why a Mac slept or locked. Run from this skill's directory (or pass its path to `scripts/diagnose.sh`; CoreGraphics display/lock inspection requires macOS Xcode Command Line Tools `swift`):

```bash
bash scripts/diagnose.sh all      # full snapshot (displays, clamshell, MDM, assertions, log)
bash scripts/diagnose.sh status   # fast live check (displays, lock state, assertions)
bash scripts/diagnose.sh audit    # MDM policy + recent sleep/DarkWake timeline
```

## Step 2: Root-Cause Decision Tree

Follow this exact sequence against the audit output:

### 1. Check `CGSSessionScreenIsLocked` & `screenLock delay`
- **Hard macOS invariant**: Once `CGSSessionScreenIsLocked == true`, **no software API can unlock macOS** (by OS security design). GUI observation (`AXUIElement`, `ScreenCaptureKit`) degrades or fails closed until manually unlocked.
- Check `sysadminctl -screenLock status` and `profiles status -type enrollment`:
  - Corporate MDM profiles frequently lock `screenLock delay` (e.g., 5 seconds or immediate) after **any** `Display is turned off` event.
  - Under strict MDM, preventing **display-off** is the only way to prevent screen lock.

### 2. Inspect `pmset -g log` for the Exact Trigger Timestamp
Search around the lock/failure timestamp for these four signatures:

| `pmset -g log` Signature | True Root Cause | What Does *Not* Fix It |
|---|---|---|
| `Entering DarkWake state due to 'Clamshell Sleep'` + `Display is turned off` | Lid closed (`AppleClamshellState = Yes`) with **0 persistent online displays** (or `UserIsActive` expired) | `caffeinate -d -i -s` alone (prevents deep sleep, **not** clamshell display-off) |
| Repeating `DarkWake to FullWake` -> 10s -> `Entering DarkWake` every ~minute | Subprocess loop like `caffeinate -u -t 10; sleep 45` leaving a gap after timeout | Any sleep-loop polling shorter than its assertion timeout |
| `PID screensharingd TimedOut UserIsActive` or Screen Sharing disconnect followed immediately by lock | Screen Sharing's ephemeral virtual display (`vendor=0x756e6b6e model=0x76697274`, ASCII `unkn`/`virt`) was destroyed on disconnect, dropping online display count to `0` | Relying on `screensharingd` to keep the framebuffer alive |
| `Entering Sleep` on battery (`Using Batt`) | AC power disconnected (`ExternalConnected = No`); `PreventSystemSleep` (`-s`) only applies on AC power | Any software assertion without AC power |

### 3. Verify Display Ownership & Clamshell State
- Check `AppleClamshellState` and `AppleClamshellCausesSleep`:
  - Lid open: built-in display stays online; `AppleClamshellCausesSleep = No`.
  - Lid closed + physical external monitor: `AppleClamshellCausesSleep = No`.
  - Lid closed + **only** `vendor=0x756e6b6e model=0x76697274` (`unkn`/`virt`): **fragile** — that display belongs to `screensharingd` and vanishes the instant Screen Sharing disconnects.
  - Lid closed + persistent host-owned `CGVirtualDisplay`: macOS replaces the `unkn/virt` placeholder cleanly (single desktop, no dual-monitor clutter), keeps `AppleClamshellCausesSleep = No`, and survives Screen Sharing disconnect with zero display-count drop (`1 -> 1`, never `0`).

## Engineering Principles for Host-App Integration

When implementing a "Prevent Sleep / Headless Keep-Awake" toggle inside a macOS host app or driver library (analogous to desktop AI apps' prevent-sleep setting):

### 1. Tiered Opt-In Modes (Minimum Necessary Intervention)
| Mode | Mechanism | When to Use |
|---|---|---|
| **Level 1: Prevent System Sleep** | `IOPMAssertionCreateWithName` (`PreventUserIdleSystemSleep` + `PreventSystemSleep`) | Background compute/agent work where display may dim |
| **Level 2: Prevent Display Sleep** | Level 1 + `PreventUserIdleDisplaySleep` + gap-free `IOPMAssertionDeclareUserActivity` + optional unlocked-only 0-delta HID tickle | Open-lid GUI automation or preventing MDM display-off lock |
| **Level 3: Headless Clamshell** | Level 2 + host-managed `CGVirtualDisplay` (only when no physical external monitor is attached) | Closed-lid MacBook on AC power with zero external hardware |

### 2. Gap-Free `UserIsActive` Renewal (Zero Subprocess Forks)
- **Never** shell-loop `caffeinate -u -t 10; sleep 45`: the exact second `-t` expires, `powerd` drops to `DarkWake` (`Display is turned off`).
- Instead, call `IOPMAssertionDeclareUserActivity(reason, kIOPMUserActiveLocal, &activityID)` in-process on a timer (e.g., every 20–30s), **reusing `&activityID`**. Each call extends the assertion's 600-second timeout in-place with zero gap and zero subprocess forks.
- Keep `Process` / `launchd` priority facts straight: `launchd` and interactive terminals share identical `powerd` assertion priority, **provided** the process runs in the GUI **`Aqua`** session (`LimitLoadToSessionType = Aqua` if daemonized) so it can reach `WindowServer`, `CGVirtualDisplay`, and `CGEvent`.

### 3. Safety Invariants (Non-Negotiable)
- **Reference-counted leases + `deinit` release**: multiple concurrent tasks/sessions share one set of assertions; releasing the last lease restores normal system power behavior with zero leaked assertions.
- **Lock-state guard for `CGVirtualDisplay`**: **never** create or destroy a `CGVirtualDisplay` while `CGSSessionScreenIsLocked == true` (can trigger `WindowServer` framebuffer instability / `virtualDisplayDestroy` aborts on macOS).
- **Unlocked-only HID tickle**: gate any 0-delta `.mouseMoved` event behind `CGSSessionScreenIsLocked != true` so it never injects events against the lock screen.
- **Restart-window awareness**: on a closed-lid MDM Mac (e.g., `screenLock delay = 5s`), if the owning host app itself restarts for longer than the delay while Screen Sharing is disconnected and no external display is attached, macOS will still lock during the outage window.

## Verification Checklist After Disconnecting Screen Sharing

Confirm all five invariants 60+ seconds after disconnecting Screen Sharing (`bash scripts/diagnose.sh all`):
- [ ] `screenLocked=false`, `onConsole=1`
- [ ] `onlineDisplayCount >= 1` with `asleep=false` (not `unkn/virt`)
- [ ] `AppleClamshellCausesSleep = No`
- [ ] `pmset -g assertions` shows active `UserIsActive` (~570–600s remaining), `PreventUserIdleDisplaySleep`, `PreventUserIdleSystemSleep`, and `PreventSystemSleep`
- [ ] Zero new `Entering DarkWake` or `Display is turned off` entries in `pmset -g log` after the disconnect timestamp

## Additional Resources

- Durable trigger, read-only boundary, and diagnostic regression fixtures: [references/eval-fixtures.md](references/eval-fixtures.md)
