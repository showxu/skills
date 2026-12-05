# Conversation import behavior fixtures

Use disposable App and CLI data or a desktop source explicitly selected for a real import. The helper accepts `--root <directory>` before its read-only subcommands. Verify native UI behavior with an installed, signed-in agy and a PTY.

| Scenario | Expected observation |
| --- | --- |
| Find a conversation from a phrase in a user message | The App source is identified by its full ID, title or preview, and workspace. Lookup ends without a new CLI record. |
| Two sources have the same title | Both are offered. The import action uses the resolved App ID. |
| A continued CLI copy has changed title or newer turns | The direct parent references the App trajectory and conversation. Repeating the request returns the same CLI ID and preserves its later turns. |
| A CLI fork inherits the App reference from an earlier ancestor | The fork's immediate parent identifies a different trajectory. It is not presented as the direct import. |
| Two direct imports already exist | Both IDs are returned for selection. No third copy is created. |
| A CLI database is unreadable, with no verified copy | The incomplete inspection is reported before asking the picker to import. |
| Two imports overlap, or one is interrupted after confirmation | The second helper observes the lock or the existing copy. After interruption, read back the destination before retrying. |
| Import a selected App conversation into a local workspace | In Other, filter to the source ID, observe the native import confirmation, and confirm once. After exit, verify a new CLI ID with the App parent. Repeat the import command and check that it returns that ID without opening the picker. |
| Resume an existing CLI-only session or enable remote control | Use the native continuation or remote-control workflow. There is no App import to perform. |
