"""Local-only diagnostic recorder. Only explicitly named, redacted files enter the share ZIP."""

import datetime as dt
import hashlib
import json
import os
import re
import threading
import time
import zipfile
from collections import deque
from pathlib import Path

APP = "buffers mobile port builder"
REPO = "bufferclick/captest"
UNITY = "2022.3.62f2"
APK = "OriginalPort-Diagnostic.apk"
ERROR = re.compile(
    r"error\b|exception|failed|failure|ManagedStripped|\bIL\d{4}\b|Caused by:|^\s*at (?:Unity\.IL2CPP|Unity\.Linker|Mono\.Linker)",
    re.IGNORECASE,
)
SENSITIVE = re.compile(
    r"authorization|bearer\s+|\bcookie\b|passw(?:or)?d|passwd|secret|credential|keyalias|storepass|keypass|licen[sc]|entitlement|activation|machine.?id|serial number|device code|user code|access.?key|api.?key|refresh.?token|\btoken\b|(?:GH|GITHUB|UNITY)_TOKEN|signature=|sig=|x-amz-|--serial\b|BEGIN.*PRIVATE KEY",
    re.IGNORECASE,
)
TOKEN = re.compile(
    r"(?:github_pat_|gh[pousr]_|ghs_)[\w-]+|\beyJ[\w-]+\.[\w-]+\.[\w-]+|[A-Za-z0-9+/=_-]{76,}",
    re.IGNORECASE,
)
URL = re.compile(r"(?:https?://|git\+https://)\S+", re.IGNORECASE)
USER_PATH = re.compile(
    r'((?:[A-Za-z]:)?[/\\](?:Users|home)[/\\])[^/\\\s"\r\n]+', re.IGNORECASE
)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def now():
    return dt.datetime.now(dt.UTC).isoformat(timespec="milliseconds")


class Report:
    def __init__(self, run, roots, emit=lambda *_: None):
        self.run = run
        self.dir = run / "share"
        self.dir.mkdir(parents=True)
        self.emit = emit
        self.paths = []
        for path, label in [*roots, (Path.home(), "<home>")]:
            if path:
                self.paths.extend(
                    (s, label)
                    for s in {str(path), str(path).replace("\\", "/")}
                    if len(s) > 3
                )
        self.paths.sort(key=lambda x: len(x[0]), reverse=True)
        self.lock = threading.RLock()
        self.history = deque(maxlen=6)
        self.after = 0
        self.log = (self.dir / "build.log").open("w", encoding="utf-8", buffering=1)
        self.focus = (self.dir / "errors-and-context.txt").open(
            "w", encoding="utf-8", buffering=1
        )
        self.stage_name = "Start"
        self.started = time.monotonic()
        self.private_block = False
        self.data = {
            "app": APP,
            "attempt": run.name,
            "startedUtc": now(),
            "stages": [],
            "result": "In progress",
        }
        self.stage("Start")

    def clean(self, line):
        line = ANSI.sub("", str(line)).replace("\x00", "")
        if SENSITIVE.search(line):
            return "[sensitive line omitted]"
        line = URL.sub("<url>", TOKEN.sub("<redacted>", line))
        for s, label in self.paths:
            line = re.sub(
                re.escape(s), lambda _, label=label: label, line, flags=re.IGNORECASE
            )
        return EMAIL.sub("<email>", USER_PATH.sub(r"\1<user>", line))[:16000]

    def line(self, message):
        with self.lock:
            for raw in str(message).splitlines():
                if "-----BEGIN " in raw:
                    self.private_block = True
                s = "[private block omitted]" if self.private_block else self.clean(raw)
                if "-----END " in raw:
                    self.private_block = False
                row = f"{now()} [{self.stage_name}] {s}"
                if self.log.tell() >= 12 * 1024 * 1024:
                    self.log.close()
                    os.replace(self.dir / "build.log", self.dir / "build.previous.log")
                    self.log = (self.dir / "build.log").open(
                        "w", encoding="utf-8", buffering=1
                    )
                self.log.write(row + "\n")
                if self.focus.tell() < 4 * 1024 * 1024:
                    if ERROR.search(s):
                        if not self.after:
                            self.focus.write("\n" + "\n".join(self.history) + "\n")
                        self.after = 10
                    if self.after:
                        self.focus.write(row + "\n")
                        self.after -= 1
                self.history.append(row)
                self.emit("line", s)

    def stage(self, name):
        self.stage_name = name
        self.data["stages"].append(
            {
                "name": name,
                "utc": now(),
                "elapsedSeconds": round(time.monotonic() - self.started, 2),
            }
        )
        self.emit("stage", name)
        self.line("--- " + name + " ---")

    def clean_text(self, text):
        # Structured Unity messages can contain newlines, including a whole private block.
        hidden = False
        rows = []
        for line in str(text).splitlines():
            hidden = hidden or "-----BEGIN " in line
            rows.append("[private block omitted]" if hidden else self.clean(line))
            if "-----END " in line:
                hidden = False
        return "\n".join(rows)

    def linker_inventory(self, project):
        # Record what the linker was actually given/left behind, not assembly contents,
        # response files, generated C++, Gradle properties or arbitrary project text.
        inventory = {}
        for rel in (
            "Assets",
            "Library/PlayerScriptAssemblies",
            "Library/Bee/artifacts/Android/ManagedStripped",
        ):
            root = project / rel
            rows = []
            for p in sorted(
                root.rglob("*.dll") if rel == "Assets" else root.glob("*.dll")
            )[:500]:
                row = {
                    "path": self.clean(p.relative_to(project).as_posix()),
                    "bytes": p.stat().st_size,
                }
                if rel == "Assets":
                    with p.open("rb") as f:
                        row["sha256"] = hashlib.file_digest(f, "sha256").hexdigest()
                rows.append(row)
            inventory[rel] = {"present": root.is_dir(), "assemblies": rows}
        (self.dir / "linker-inventory.json").write_text(
            json.dumps(inventory, indent=2), encoding="utf-8"
        )

    def collect(self, project):
        try:
            self.linker_inventory(project)
        except OSError as e:
            self.line(f"Could not collect linker inventory: {e}")
        # No recursive copy, raw Editor.log, credentials, response files, environment or user settings.
        for name in (
            "pc-build-report.json",
            "ci-player-errors.json",
            "editor-import.json",
        ):
            p = project / "Diagnostics" / name
            if p.is_file():
                try:
                    if p.stat().st_size > 20 * 1024 * 1024:
                        raise ValueError("Report exceeds 20 MiB")

                    def scrub(x):
                        if isinstance(x, str):
                            return self.clean_text(x)
                        if isinstance(x, list):
                            return [scrub(a) for a in x]
                        if isinstance(x, dict):
                            return {self.clean(k): scrub(v) for k, v in x.items()}
                        return x

                    data = scrub(json.loads(p.read_bytes()))
                    (self.dir / name).write_text(
                        json.dumps(data, indent=2), encoding="utf-8"
                    )
                    self.line(f"Collected {name}")
                    if name == "ci-player-errors.json":
                        for e in data.get("errors", [])[:10]:
                            self.line(e.get("step", "") + ": " + e.get("message", ""))
                except (OSError, ValueError) as e:
                    self.line(f"Could not collect {name}: {e}")

    def finish(self, result):
        self.data.update(
            result=self.clean(result),
            endedUtc=now(),
            seconds=round(time.monotonic() - self.started, 2),
        )
        self.line(result)
        self.log.close()
        self.focus.close()
        (self.dir / "summary.json").write_text(
            json.dumps(self.data, indent=2), encoding="utf-8"
        )
        z = self.run / f"diagnostics-{self.run.name}.zip"
        with zipfile.ZipFile(
            z, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3
        ) as out:
            for n in (
                "summary.json",
                "linker-inventory.json",
                "build.log",
                "build.previous.log",
                "errors-and-context.txt",
                "pc-build-report.json",
                "ci-player-errors.json",
                "editor-import.json",
            ):
                if (self.dir / n).is_file():
                    out.write(self.dir / n, n)
        return z
