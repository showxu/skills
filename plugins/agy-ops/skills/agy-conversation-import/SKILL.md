---
name: agy-conversation-import
description: Find an Antigravity App conversation by title, topic or ID and import it into agy, or return the existing CLI copy for resumption.
---

# Antigravity conversation import

Run the bundled [Python script](scripts/conversations.py) from the intended CLI workspace. It uses Python 3's standard library and an installed, signed-in `agy` on macOS or Linux. It can run from a shell or automation with redirected stdin. A model, GUI automation and extra Python packages are unnecessary.

## Import or resume

Pass the App ID, words from its title in any order, or a distinctive phrase from its messages. In these examples, replace `<script>` with the path to the bundled Python script.

```sh
python3 <script> import 'Release planning'
```

A unique exact title takes priority over mentions in other conversations. When the source is ambiguous, the command returns candidate IDs, workspaces and dates and exits before opening agy. Select the intended ID and rerun. For a lookup-only request, use `find` to search App records or `copies` to inspect direct CLI copies of a full App ID. Read-only commands accept `--root <gemini-directory>` before the subcommand.

An imported conversation has its own CLI ID and can acquire later turns. The script reuses a verified direct copy by checking native parent records. If there are several, use the returned CLI IDs and `agy conversations list --limit 0` to identify the intended continuation. For a single result, use the returned `resume_command`.

For a fresh import the script opens a private terminal, sends `/resume`, switches to **Other**, filters by the full App ID and selects the matching row. It confirms the native import and reads back the new CLI record. The original conversation and its archive state are preserved. [Google's native import workflow](https://antigravity.google/docs/cli/commands/resume/)

If agy requests sign-in or workspace trust, resolve it in an interactive terminal. If a picker or database version cannot be recognized, use `copies` to check the result before retrying. For archived conversations, use the same lookup and check whether the source is offered in the picker.

[Behavior fixtures](references/eval-fixtures.md)
