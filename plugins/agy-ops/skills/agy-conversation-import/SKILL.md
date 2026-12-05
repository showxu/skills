---
name: agy-conversation-import
description: Find an Antigravity App conversation by title, topic or ID, check whether it already has a CLI copy, and import it into agy for terminal resumption.
---

# Antigravity conversation import

An App conversation and its imported CLI copy have different IDs. Each keeps its own later messages. Return the CLI ID that continues the requested history.

Use Python 3 and the bundled [conversation lookup](scripts/conversations.py). Resolve the script relative to this skill. Run the interactive step in the intended CLI workspace with a POSIX terminal or a host tool that can read a PTY and send keystrokes.

## Locate the source

1. Run `python3 <script> find '<title, ID or phrase>'`. The lookup searches local App records, including indexed message text. For a remembered topic, try distinctive words separately or a short phrase in the original language. Use the title, workspace and date to resolve the results. If several still fit, give the user the candidates before choosing.
2. Run `python3 <script> copies <app-id>`. A direct parent reference identifies the CLI copy even after its title or later messages diverge. For a lookup-only request, stop here. Return a single verified copy immediately. If several direct copies exist, show their CLI IDs and use `agy conversations list --limit 0` for context so the user can choose the desired continuation.
3. For an import request with no verified copy, run `python3 <script> import <app-id>` in a PTY. The helper rechecks under a lock, then opens the native CLI if needed. If the lookup reports unreadable records or an unsupported store, report the gap before creating a possible duplicate. The optional `--root` selects a Gemini data root for read-only inspection.

## Drive the native import

Send each input after the preceding screen appears. Interact with the picker from the agent's terminal when available.

1. At the empty agy prompt, enter `/resume`. Wait for the picker, switch to **Other** with Tab, and wait for the App list to load.
2. Type the full **App ID** as the filter. Verify that the selected row matches the expected conversation. A short display title can be truncated. If the ID filter is unsupported, filter by title and disambiguate by workspace and other visible details. An empty or ambiguous result is a stopping point.
3. Press Enter on the verified row. Only confirm with Y when the UI asks to **import** that conversation. A workspace trust, sign-in or permission prompt requires its own decision.
4. After the imported conversation opens, exit the CLI normally without sending a chat message. The helper reads the destination's direct parent and returns the verified CLI ID. Return `agy --conversation <cli-id>`. If the UI was interrupted or the final readback is missing, rerun `copies` before considering another import.

The picker runs against the locally signed-in account. Keep the desktop original and its archive state intact. Use the native picker for writes. [Google's import and resume guide](https://antigravity.google/docs/cli/commands/resume/)

For maintainer validation, see the [behavior fixtures](references/eval-fixtures.md).
