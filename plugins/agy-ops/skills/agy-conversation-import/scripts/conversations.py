"""Look up App conversations and verified direct CLI imports in local agy stores."""

import argparse
from contextlib import closing, contextmanager
import json
import os
import re
from pathlib import Path
import sqlite3
import sys
from uuid import UUID


@contextmanager
def database(path):
    if not path.is_file():
        raise ValueError(f"Missing Antigravity database: {path}")
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA schema_version").fetchone()
        except sqlite3.OperationalError as error:
            if "unable to open database file" not in str(error):
                raise
        else:
            yield connection
            return
    # A read-only filesystem may prevent SQLite from opening a WAL-mode
    # database with no sidecars. Use the main file only while it stays still.
    sidecars = (Path(f"{path}-wal"), Path(f"{path}-journal"))
    before = path.stat()
    if any(sidecar.exists() for sidecar in sidecars):
        raise ValueError(f"Cannot read the active database: {path.name}")
    with closing(sqlite3.connect(uri + "&immutable=1", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        yield connection
    after = path.stat()
    if ((before.st_ino, before.st_size, before.st_mtime_ns) !=
            (after.st_ino, after.st_size, after.st_mtime_ns) or any(p.exists() for p in sidecars)):
        raise ValueError(f"Database changed during inspection: {path.name}")


def find(root, term):
    app = root / "antigravity"
    with database(app / "conversation_summaries.db") as db:
        records = db.execute(
            "SELECT conversation_id, title, preview, workspace_uris, last_modified_time "
            "FROM conversation_summaries ORDER BY last_modified_time DESC"
        ).fetchall()
        # The App summary index can contain entries owned by other hosts.
        local_ids = {p.stem for p in (app / "conversations").iterdir() if p.suffix in (".db", ".pb")}
        local = [r for r in records if r[0] in local_ids]
        match_in = {}
        try:
            identifier = str(UUID(term))
        except ValueError:
            identifier = None
        if identifier is not None:
            match_in = {r[0]: "id" for r in local if r[0] == identifier}
        elif re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f-]{0,27})?", term, re.IGNORECASE):
            match_in = {r[0]: "id" for r in local if r[0].startswith(term.lower())}
        else:
            needle = term.casefold()
            words = needle.split()
            for row in local:
                title = row["title"].casefold()
                if all(word in title for word in words):
                    match_in[row[0]] = "title"
                elif needle in row["preview"].casefold():
                    match_in[row[0]] = "preview"
            for row in db.execute(
                "SELECT DISTINCT conversation_id FROM conversations_fts "
                "WHERE instr(lower(user_body), lower(?)) > 0 "
                "OR instr(lower(agent_body), lower(?)) > 0", (term, term)
            ):
                match_in.setdefault(row[0], "message")
        return [
            {"id": r[0], "title": r["title"] or r["preview"][:100],
             "workspaces": json.loads(r["workspace_uris"] or "[]"),
             "modified": r["last_modified_time"], "matched": match_in[r[0]]}
            for r in local if r[0] in match_in
        ]


def copies(root, source_id):
    source_id = str(UUID(source_id))
    app = root / "antigravity" / "conversations"
    cli = root / "antigravity-cli" / "conversations"
    with database(app / (source_id + ".db")) as db:
        source = db.execute(
            "SELECT trajectory_id FROM trajectory_meta WHERE cascade_id = ?", (source_id,)
        ).fetchone()
        if not source:
            raise ValueError("The App conversation has no matching trajectory.")
    # Native parent reference fields 1 and 6 contain the trajectory and
    # conversation UUIDs. Copies inherit earlier references; only the last
    # reference describes the immediate parent of this destination.
    trajectory_field = b"\x0a\x24" + str(UUID(source[0])).encode("ascii")
    conversation_field = b"\x32\x24" + source_id.encode("ascii")
    matches = []
    try:
        entries = list(cli.iterdir())
    except FileNotFoundError:
        return {"source_id": source_id, "cli_ids": [], "unverified_cli_ids": []}
    native = {p.stem: p for p in entries if p.suffix == ".db"}
    unverified = sorted(p.stem for p in entries if p.suffix == ".pb" and p.stem not in native)
    for path in sorted(native.values()):
        try:
            with database(path) as db:
                parent = db.execute(
                    "SELECT data FROM parent_references ORDER BY idx DESC LIMIT 1"
                ).fetchone()
                if not parent or not parent[0].startswith(trajectory_field):
                    continue
                if conversation_field not in parent[0]:
                    continue
                target = db.execute("SELECT cascade_id FROM trajectory_meta").fetchone()
                if not target or target[0] != path.stem:
                    raise ValueError("Destination identity mismatch")
                target_id = str(UUID(target[0]))
            matches.append(target_id)
        except (OSError, sqlite3.Error, ValueError):
            unverified.append(path.stem)
    return {"source_id": source_id, "cli_ids": matches, "unverified_cli_ids": unverified}


def import_conversation(source_id, title=None):
    """Serialize native imports and keep the verified CLI identity on a retry."""
    import fcntl
    from picker import drive

    root = Path.home() / ".gemini"
    source_id = str(UUID(source_id))
    # Lock the existing App source directory without creating files in the
    # native stores. Concurrent invocations on this host share this lock.
    directory = os.open(root / "antigravity" / "conversations", os.O_RDONLY)
    try:
        try:
            fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("An import is in progress. Inspect copies after it finishes.") from None
        before = copies(root, source_id)
        if before["cli_ids"]:
            return before
        if before["unverified_cli_ids"]:
            raise ValueError("Could not verify existing CLI records. Inspect the copies result before importing.")
        if title is None:
            sources = find(root, source_id)
            if not sources:
                raise ValueError("No matching App conversation in the local index.")
            title = sources[0]["title"]
        try:
            drive(source_id, title, lambda: copies(root, source_id))
        except (OSError, ValueError):
            # Confirmation can succeed just before the terminal closes.
            after = copies(root, source_id)
            if after["cli_ids"]:
                return after
            raise
        after = copies(root, source_id)
        if not after["cli_ids"]:
            raise ValueError("No direct CLI copy verified. Inspect copies before retrying.")
        return after
    finally:
        os.close(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / ".gemini",
                        help="Directory containing antigravity and antigravity-cli")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("find", help="Find local App sources by ID, title or text").add_argument("term")
    actions.add_parser("copies", help="Read direct CLI import provenance").add_argument("source_id")
    actions.add_parser("import", help="Import or reuse a conversation by ID, title or text").add_argument("term")
    args = parser.parse_args()
    if args.action == "find":
        if not args.term.strip():
            parser.error("Provide a nonempty ID, title or search term.")
        result = find(args.root, args.term.strip())
    elif args.action == "copies":
        result = copies(args.root, args.source_id)
    else:
        if args.root != Path.home() / ".gemini":
            parser.error("--root is available for read-only inspection only.")
        term = args.term.strip()
        if not term:
            parser.error("Provide a nonempty ID, title or search term.")
        candidates = find(args.root, term)
        exact = [r for r in candidates if r["title"].casefold() == term.casefold() and r["matched"] == "title"]
        choices = exact or candidates
        if len(choices) != 1:
            print(json.dumps({"status": "ambiguous" if choices else "not_found",
                              "candidates": choices}, ensure_ascii=False, indent=2))
            sys.exit(1)
        result = import_conversation(choices[0]["id"], choices[0]["title"])
        if len(result["cli_ids"]) == 1:
            result["resume_command"] = "agy --conversation " + result["cli_ids"][0]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sqlite3.Error) as error:
        sys.exit(f"Conversation lookup failed: {error}")
