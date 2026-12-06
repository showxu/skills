"""Regression cases for native source selection and CLI import lineage."""

from contextlib import closing
import fcntl
import io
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


class ConversationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name)
        mock_home = patch.object(Path, "home", return_value=home)
        mock_home.start()
        self.addCleanup(mock_home.stop)
        self.root = home / ".gemini"
        self.app = self.root / "antigravity"
        self.cli = self.root / "antigravity-cli"
        for store in (self.app, self.cli):
            (store / "conversations").mkdir(parents=True)
        self.source, self.trajectory = self.record(self.app)

    def record(self, store, parents=()):
        identifier, trajectory = str(uuid4()), str(uuid4())
        path = store / "conversations" / (identifier + ".db")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE trajectory_meta (cascade_id, trajectory_id)")
            db.execute("INSERT INTO trajectory_meta VALUES (?, ?)", (identifier, trajectory))
            db.execute("CREATE TABLE parent_references (idx INTEGER PRIMARY KEY, data BLOB)")
            for i, (parent_id, parent_trajectory) in enumerate(parents):
                ref = b"\x0a\x24" + parent_trajectory.encode() + b"\x10\x02\x32\x24" + parent_id.encode()
                db.execute("INSERT INTO parent_references VALUES (?, ?)", (i, ref))
        return identifier, trajectory

    def test_title_body_and_mirrored_summaries(self):
        second, _ = self.record(self.app)
        mirror, _ = self.record(self.cli)
        missing_id = str(uuid4())
        with closing(sqlite3.connect(self.app / "conversation_summaries.db")) as db, db:
            db.execute("CREATE TABLE conversation_summaries "
                       "(conversation_id, title, preview, workspace_uris, last_modified_time)")
            db.executemany("INSERT INTO conversation_summaries VALUES (?, 'Shared title', '', '[]', 1)",
                           [(self.source,), (second,), (mirror,)])
            db.execute("CREATE TABLE conversations_fts (conversation_id, user_body, agent_body)")
            db.execute("INSERT INTO conversations_fts VALUES (?, '桌面续聊', ?)", (second, missing_id))
        self.assertEqual(conversations.find(self.root, missing_id), [])
        self.assertEqual(conversations.find(self.root, missing_id[:8]), [])
        self.assertCountEqual([row["id"] for row in conversations.find(self.root, "shared")],
                              [self.source, second])
        self.assertCountEqual([row["id"] for row in conversations.find(self.root, "title SHARED")],
                              [self.source, second])
        self.assertEqual(conversations.find(self.root, "续聊")[0]["id"], second)
        self.assertEqual(conversations.find(self.root, self.source[:8])[0]["id"], self.source)

    def test_compact_uuid_uses_identity_even_when_quoted_by_another_source(self):
        other, _ = self.record(self.app)
        compact = self.source.replace("-", "")
        with closing(sqlite3.connect(self.app / "conversation_summaries.db")) as db, db:
            db.execute("CREATE TABLE conversation_summaries "
                       "(conversation_id, title, preview, workspace_uris, last_modified_time)")
            db.executemany("INSERT INTO conversation_summaries VALUES (?, ?, '', '[]', 1)",
                           [(self.source, "Original"), (other, compact)])
            db.execute("CREATE TABLE conversations_fts (conversation_id, user_body, agent_body)")
            db.execute("INSERT INTO conversations_fts VALUES (?, ?, '')", (other, compact))
        target, _ = self.record(self.cli, [(self.source, self.trajectory)])
        with patch.object(sys, "argv", ["conversations.py", "import", compact]), patch("sys.stdout", new_callable=io.StringIO) as out:
            conversations.main()
        self.assertEqual(json.loads(out.getvalue())["cli_ids"], [target])

    def test_reuse_multiple_direct_copies_excludes_descendants(self):
        app = (self.source, self.trajectory)
        one = self.record(self.cli, [app])
        two = self.record(self.cli, [app])
        self.record(self.cli, [app, one])
        self.record(self.cli, [(self.source, str(uuid4()))])
        with patch("picker.drive", side_effect=AssertionError("unexpected picker")):
            result = conversations.import_conversation(self.source)
        self.assertCountEqual(result["cli_ids"], [one[0], two[0]])

    def test_incomplete_or_concurrent_inspection_cannot_start_picker(self):
        (self.cli / "conversations" / "old.pb").touch()
        with self.assertRaisesRegex(ValueError, "verify existing"):
            conversations.import_conversation(self.source)
        fd = os.open(self.app / "conversations", os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, "in progress"):
                conversations.import_conversation(self.source)
        finally:
            os.close(fd)

    def test_unreadable_directory_does_not_open_picker(self):
        with patch.object(Path, "iterdir", side_effect=PermissionError("directory unreadable")):
            with patch("picker.drive", side_effect=AssertionError("unexpected picker")):
                with self.assertRaises(PermissionError):
                    conversations.import_conversation(self.source)

    def test_readback_after_interrupted_picker(self):
        def interrupted_picker(*args):
            self.record(self.cli, [(self.source, self.trajectory)])
            raise ValueError("agy closed after confirmation")

        with patch("picker.drive", side_effect=interrupted_picker) as picker:
            first = conversations.import_conversation(self.source, "test title")
            self.assertEqual(len(first["cli_ids"]), 1)
            self.assertEqual(conversations.import_conversation(self.source), first)
            self.assertEqual(picker.call_count, 1)



if __name__ == "__main__":
    unittest.main()
