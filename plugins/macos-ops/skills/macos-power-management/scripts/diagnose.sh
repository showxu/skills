#!/usr/bin/env bash
set -euo pipefail

# Read-only macOS sleep / clamshell / MDM screenLock / virtual display diagnostic audit.
# Modifies zero system files, zero LaunchAgents, and zero binaries.

mode="${1:-all}"

section_displays() {
  echo "=== Displays & Console Session ==="
  if ! xcode-select -p >/dev/null 2>&1 || ! xcrun --find swift >/dev/null 2>&1; then
    echo "  swift not found: install Xcode Command Line Tools to inspect CoreGraphics displays and lock state"
    return 0
  fi
  if ! swift -e '
import Foundation
import CoreGraphics
var count: UInt32 = 0
CGGetOnlineDisplayList(0, nil, &count)
var ids = [CGDirectDisplayID](repeating: 0, count: Int(count))
CGGetOnlineDisplayList(count, &ids, &count)
print("  onlineDisplayCount=\(count)")
for id in ids {
  let vendor = CGDisplayVendorNumber(id)
  let model = CGDisplayModelNumber(id)
  let tag: String
  if CGDisplayIsBuiltin(id) != 0 {
    tag = "builtin"
  } else if vendor == 0x756e6b6e && model == 0x76697274 {
    tag = "screensharing-virtual (ephemeral)"
  } else {
    tag = "external-or-virtual"
  }
  print("  id=\(id) main=\(CGDisplayIsMain(id) != 0) asleep=\(CGDisplayIsAsleep(id) != 0) type=\(tag) vendor=0x\(String(vendor, radix: 16)) model=0x\(String(model, radix: 16)) \(CGDisplayPixelsWide(id))x\(CGDisplayPixelsHigh(id))")
}
if let d = CGSessionCopyCurrentDictionary() as? [String: Any] {
  let locked = (d["CGSSessionScreenIsLocked"] as? NSNumber)?.boolValue == true
  print("  screenLocked=\(locked) onConsole=\(d["kCGSSessionOnConsoleKey"] ?? "0")")
}
'; then
    echo "  swift inspection failed: continuing remaining read-only power checks"
  fi
}

section_clamshell() {
  echo "=== Clamshell & Power Source ==="
  ioreg -r -k AppleClamshellState -d 4 | grep -E "AppleClamshellState|AppleClamshellCausesSleep|ExternalConnected|BatteryInstalled" || true
}

section_policy() {
  echo "=== Screen Lock & MDM Enrollment ==="
  sysadminctl -screenLock status 2>&1 || true
  profiles status -type enrollment 2>&1 || true
  echo "=== Active Power Settings (pmset -g) ==="
  pmset -g
}

section_assertions() {
  echo "=== Active Power Assertions ==="
  pmset -g assertions | awk 'NR <= 55'
}

section_log() {
  echo "=== Recent Sleep / DarkWake / Clamshell / Display-Off Events (last 25) ==="
  pmset -g log | grep -iE "Entering DarkWake|Entering Sleep|DarkWake to FullWake|Display is turned off|Display is turned on|Clamshell Sleep" | tail -n 25 || true
}

case "$mode" in
  status)
    section_displays
    section_clamshell
    section_assertions
    ;;
  audit)
    section_policy
    section_log
    ;;
  all)
    section_displays
    section_clamshell
    section_policy
    section_assertions
    section_log
    ;;
  *)
    echo "Usage: diagnose.sh [all|status|audit]" >&2
    exit 1
    ;;
esac
