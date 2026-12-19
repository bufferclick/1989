"""Presented-frame diagnostics from a disposable emulator (read only)."""

import re
import subprocess
import threading
import time


class LiveLog:
    def __init__(self):
        self.lines = []
        self.cv = threading.Condition()
        self.start = 0
        self.proc = subprocess.Popen(
            ["adb", "logcat", "-T", "1", "-s", "RustStdoutStderr:I"],
            stdout=subprocess.PIPE,
            text=True,
            errors="replace",
            bufsize=1,
        )
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            with self.cv:
                self.lines.append(line)
                self.cv.notify_all()

    def mark(self):
        with self.cv:
            self.start = len(self.lines)

    def wait(self, rx, timeout):
        end = time.monotonic() + timeout
        with self.cv:
            while True:
                for line in reversed(self.lines[self.start :]):
                    m = re.search(rx, line)
                    if m:
                        return m
                remaining = end - time.monotonic()
                if remaining <= 0:
                    raise AssertionError(
                        f"No {rx!r}. Last scene events: "
                        + "".join(self.lines[-5:])[-1000:]
                    )
                self.cv.wait(remaining)
