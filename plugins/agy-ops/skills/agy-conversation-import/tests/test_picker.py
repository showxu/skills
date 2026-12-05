"""Exercise the actual PTY driver with a local agy stand-in, including a fresh import."""

from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import conversations


FAKE_AGY = r'''
import json, os, pathlib, sqlite3, sys, time, tty

root = pathlib.Path(os.environ["PICKER_FIXTURE"])
state = json.loads((root / "fixture.json").read_text())
assert os.isatty(0)
tty.setraw(0)

def show(*lines):
    os.write(1, ("\x1b[2J\x1b[H" + "\r\n".join(lines)).encode())

def expect(data):
    while data:
        got = os.read(0, len(data))
        if not got or not data.startswith(got):
            sys.exit(12)
        data = data[len(got):]

if state["trust"]:
    show("Do you trust the contents of this project?")
    time.sleep(3)
    sys.exit(13)
show("? for shortcuts")
expect(b"/resume\r")
tabs = "   CLI    Other   (tab to cycle)"
keys = "Keyboard: ↑/↓ Navigate  enter Select  tab Switch Tab  esc Go back / Clear search"
show(tabs, "  Conversations", "Keyboard: f2 Rename  tab Switch Tab")
expect(b"\t")
show(tabs, "  Conversations", "  Type to search conversations...", keys)
expect(state["source"].encode())
header = "  Search: " + state["source"]

def assert_no_key():
    import select
    if select.select([0], [], [], 0.4)[0]:
        (root / "unexpected-key").touch()
    sys.exit(0)

rows = ["> " + state["row"] + "   project  4 steps"]
if state["ambiguous"]:
    rows.append("  Release notes in another project  5 steps")
show(tabs, "  Conversations", header, *rows, "", keys)
if state["ambiguous"] or state["reject"] == "select":
    assert_no_key()
expect(b"\r")
show(tabs, "  Conversations", header, "> " + state["confirm_row"] + " [Import this conversation? (y/n)]   project  4 steps", keys)
if state["reject"] == "confirm":
    assert_no_key()
expect(b"y")
with sqlite3.connect(root / ".gemini" / "antigravity-cli" / "conversations" / (state["target"] + ".db")) as db:
    db.execute("CREATE TABLE trajectory_meta (cascade_id, trajectory_id)")
    db.execute("INSERT INTO trajectory_meta VALUES (?, ?)", (state["target"], state["target"]))
    db.execute("CREATE TABLE parent_references (idx, data BLOB)")
    parent = b"\x0a\x24" + state["trajectory"].encode() + b"\x32\x24" + state["source"].encode()
    db.execute("INSERT INTO parent_references VALUES (0, ?)", (parent,))
show("? for shortcuts")
time.sleep(3)
'''


class PickerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        mock_home = patch.object(Path, "home", return_value=self.root)
        mock_home.start()
        self.addCleanup(mock_home.stop)
        self.source, self.trajectory, self.target = (str(uuid4()) for _ in range(3))
        app = self.root / ".gemini" / "antigravity" / "conversations"
        cli = self.root / ".gemini" / "antigravity-cli" / "conversations"
        for directory in (app, cli):
            directory.mkdir(parents=True)
        with closing(sqlite3.connect(app / (self.source + ".db"))) as db, db:
            db.execute("CREATE TABLE trajectory_meta (cascade_id, trajectory_id)")
            db.execute("INSERT INTO trajectory_meta VALUES (?, ?)", (self.source, self.trajectory))
        executable = self.root / "agy"
        executable.write_text("#!" + sys.executable + "\n" + FAKE_AGY)
        executable.chmod(0o700)
        env = patch.dict(os.environ, {"PATH": str(self.root) + os.pathsep + os.environ["PATH"],
                                      "PICKER_FIXTURE": str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    def fixture(self, *, trust=False, ambiguous=False, row="Release notes", confirm_row=None, reject=None):
        fields = {"source": self.source, "trajectory": self.trajectory, "target": self.target,
                  "trust": trust, "ambiguous": ambiguous, "row": row, "confirm_row": confirm_row or row,
                  "reject": reject}
        (self.root / "fixture.json").write_text(json.dumps(fields))

    def test_import_and_reuse_without_interactive_stdin(self):
        self.fixture()
        result = conversations.import_conversation(self.source, "Release notes")
        self.assertEqual(result["cli_ids"], [self.target])
        (self.root / "agy").unlink()
        self.assertEqual(conversations.import_conversation(self.source, "Release notes"), result)

    def test_ambiguous_picker_never_selects_a_row(self):
        self.fixture(ambiguous=True)
        with self.assertRaisesRegex(ValueError, "one matching App conversation"):
            conversations.import_conversation(self.source, "Release notes")
        self.assertFalse((self.root / "unexpected-key").exists())

    def test_shared_title_prefix_never_selects_a_different_row(self):
        self.fixture(row="Release notes archive", reject="select")
        with self.assertRaisesRegex(ValueError, "one matching App conversation"):
            conversations.import_conversation(self.source, "Release notes")
        self.assertFalse((self.root / "unexpected-key").exists())

    def test_changed_confirmation_row_never_receives_yes(self):
        self.fixture(confirm_row="Release notes archive", reject="confirm")
        with self.assertRaisesRegex(ValueError, "import confirmation"):
            conversations.import_conversation(self.source, "Release notes")
        self.assertFalse((self.root / "unexpected-key").exists())

    def test_keyboard_in_title_can_be_imported(self):
        self.fixture(row="Keyboard: shortcuts")
        result = conversations.import_conversation(self.source, "Keyboard: shortcuts")
        self.assertEqual(result["cli_ids"], [self.target])

    def test_workspace_trust_needs_a_person(self):
        self.fixture(trust=True)
        with self.assertRaisesRegex(ValueError, "trust prompt"):
            conversations.import_conversation(self.source, "Release notes")
        self.assertEqual(conversations.copies(self.root / ".gemini", self.source)["cli_ids"], [])
