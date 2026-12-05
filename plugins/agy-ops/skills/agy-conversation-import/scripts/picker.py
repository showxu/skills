"""Drive the agy conversation picker on a private POSIX terminal."""

import codecs
import errno
import fcntl
import os
import pty
import re
import select
import signal
import shutil
import struct
import termios
import time
import unicodedata


ROWS, COLS = 42, 180
# agy paints only changed cells. A raw stream can contain stale confirmations
# or a UUID split by cursor movement. Match the current visible lines instead.
ESCAPE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[ -/]*[0-~])")


class Screen:
    def __init__(self):
        self.lines = [[" "] * COLS for _ in range(ROWS)]
        self.row = self.col = 0
        self.decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self.tail = ""

    def newline(self):
        if self.row == ROWS - 1:
            self.lines.pop(0)
            self.lines.append([" "] * COLS)
        else:
            self.row += 1

    def escape(self, seq):
        if seq == "\x1bM":
            if self.row:
                self.row -= 1
            else:
                self.lines.insert(0, [" "] * COLS)
                self.lines.pop()
            return
        if not seq.startswith("\x1b["):
            return
        params = seq[2:-1]
        if params and not re.fullmatch(r"[0-9;]*", params):
            return  # color, cursor visibility and keyboard modes
        values = [int(x or 0) for x in params.split(";")]
        n = values[0] or 1
        op = seq[-1]
        if op == "A":
            self.row = max(0, self.row - n)
        elif op == "B":
            self.row = min(ROWS - 1, self.row + n)
        elif op == "C":
            self.col = min(COLS - 1, self.col + n)
        elif op == "D":
            self.col = max(0, self.col - n)
        elif op in ("H", "f"):
            self.row = min(ROWS - 1, n - 1)
            self.col = min(COLS - 1, max(0, (values[1] if len(values) > 1 else 1) - 1))
        elif op == "G":
            self.col = min(COLS - 1, n - 1)
        elif op == "Z":
            self.col = max(0, ((self.col - 1) // 8 - n + 1) * 8)
        elif op == "P":
            line = self.lines[self.row]
            amount = min(n, COLS - self.col)
            del line[self.col:self.col + amount]
            line.extend([" "] * amount)
        elif op == "X":
            end = min(COLS, self.col + n)
            self.lines[self.row][self.col:end] = [" "] * (end - self.col)
        elif op in ("J", "K"):
            mode = values[0]
            line = self.lines[self.row]
            start = 0 if mode in (1, 2) else self.col
            end = min(COLS, self.col + 1) if mode == 1 else COLS
            line[start:end] = [" "] * (end - start)
            if op == "J":
                for i in range(ROWS):
                    if mode == 2 or (mode == 0 and i > self.row) or (mode == 1 and i < self.row):
                        self.lines[i] = [" "] * COLS

    def feed(self, chunk):
        data = self.tail + self.decoder.decode(chunk)
        self.tail = ""
        i = 0
        while i < len(data):
            c = data[i]
            if c == "\x1b":
                m = ESCAPE.match(data, i)
                # A lone CSI/OSC introducer isn't a complete escape.
                if not m or m[0] in ("\x1b[", "\x1b]"):
                    self.tail = data[i:]
                    break
                self.escape(m[0])
                i = m.end()
                continue
            if c == "\r":
                self.col = 0
            elif c == "\n":
                self.newline()
            elif c == "\t":
                self.col = min(COLS - 1, (self.col // 8 + 1) * 8)
            elif c == "\b":
                self.col = max(0, self.col - 1)
            elif c.isprintable() and not unicodedata.combining(c):
                if self.col >= COLS:
                    self.col = 0
                    self.newline()
                width = 2 if unicodedata.east_asian_width(c) in ("W", "F") else 1
                self.lines[self.row][self.col] = c
                if width == 2 and self.col + 1 < COLS:
                    self.lines[self.row][self.col + 1] = ""
                self.col += width
            i += 1

    def text(self):
        return "\n".join("".join(line).rstrip() for line in self.lines)


def drive(source_id, title, readback, *, confirm=True):
    """Select a source, confirm once, and wait for its native CLI parent record."""
    executable = shutil.which("agy")
    if not executable:
        raise ValueError("Install Antigravity CLI and make agy available on PATH.")
    pid, fd = pty.fork()
    if pid == 0:
        try:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
            os.environ["TERM"] = "xterm-256color"
            os.execl(executable, "agy")
        except OSError:
            os._exit(127)
    screen = Screen()

    def wait_for(check, stage, timeout=20):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if select.select([fd], [], [], min(0.25, max(0, end - time.monotonic())))[0]:
                try:
                    chunk = os.read(fd, 65536)
                except OSError as error:
                    if error.errno != errno.EIO:
                        raise
                    chunk = b""
                if not chunk:
                    raise ValueError(f"agy closed while waiting for {stage}.")
                screen.feed(chunk)
            view = screen.text()
            if "Do you trust the contents of this project?" in view:
                raise ValueError("Open agy in this workspace and resolve its trust prompt, then retry.")
            if check(view):
                return
        raise ValueError(f"Timed out waiting for {stage}. Check agy sign-in and the native /resume picker.")

    def other(view):
        return "tab to cycle" in view and re.search(
            r"^Keyboard: [^\n]*Navigate +enter Select +tab Switch Tab", view, re.M
        )

    def source_selected(view):
        if not other(view):
            return False
        header = re.search(r"^ *Search: *" + re.escape(source_id) + r" *$", view, re.M)
        if not header:
            return False
        results, footer, _ = view[header.end():].partition("Keyboard:")
        rows = [s for s in results.splitlines() if s.strip()]
        if not footer or len(rows) != 1 or not rows[0].startswith("> "):
            return False
        # The picker shortens wide titles or pads the title column. Only the
        # sole row under the exact UUID filter may reach the import prompt.
        cell = rows[0][2:]
        full_title = bool(title) and cell.startswith(title) and cell[len(title):len(title) + 1] in ("", " ")
        prefix, ellipsis, _ = cell.partition("…")
        truncated_title = bool(ellipsis and prefix and title.startswith(prefix))
        return (full_title or truncated_title) and "[Import this conversation?" not in cell

    try:
        wait_for(lambda v: "? for shortcuts" in v and "tab to cycle" not in v, "the CLI prompt", 45)
        os.write(fd, b"/resume\r")
        wait_for(lambda v: "tab to cycle" in v and "Conversations" in v and "Keyboard:" in v, "the CLI picker")
        os.write(fd, b"\t")
        wait_for(lambda v: other(v) and "Type to search conversations" in v and "Loading conversations" not in v,
                 "the loaded Other tab")
        os.write(fd, source_id.encode("ascii"))
        wait_for(source_selected, "one matching App conversation")
        os.write(fd, b"\r")
        wait_for(lambda v: other(v) and bool(re.search(r"^> .*\[Import this conversation\? \(y/n\)\]", v, re.M)),
                 "the selected row's import confirmation")
        if not confirm:
            os.write(fd, b"n")
            return
        os.write(fd, b"y")
        wait_for(lambda v: "tab to cycle" not in v and "? for shortcuts" in v and bool(readback()["cli_ids"]),
                 "the imported conversation and its verified CLI copy", 45)
    finally:
        # Never submit a chat prompt to terminate the picker. Allow native
        # shutdown, then reap the single child even on timeout or Ctrl-C.
        # On macOS an exiting PTY child may wait for its master to close.
        os.close(fd)
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        end = time.monotonic() + 2
        while not os.waitpid(pid, os.WNOHANG)[0]:
            if time.monotonic() >= end:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
                break
            time.sleep(0.05)
