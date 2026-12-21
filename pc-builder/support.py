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
from functools import partial
from pathlib import Path

from linker_inputs import PINS

APP = "buffers mobile port builder"
VERSION = "1.1.2"
REPO = "bufferclick/captest"
UNITY = "2022.3.62f2"
APK = "OriginalPort-Diagnostic.apk"
ERROR = re.compile(
    r"error\b|exception|failed|failure|ManagedStripped|\bIL\d{4}\b|Caused by:|^\s*at (?:Unity\.IL2CPP|Unity\.Linker|Mono\.Linker)",
    re.IGNORECASE,
)
SENSITIVE = re.compile(
    r"authorization|bearer\s+|\bcookie\b|passw(?:or)?d|passwd|secret|credential|keyalias|storepass|keypass|licen[sc]|entitlement|activation|machine.?id|serial number|device code|user code|access.?key|api.?key|refresh.?token|\btoken\b|(?:GH|GITHUB|UNITY)_TOKEN|signature=|sig=|x-amz-|--serial\b|BEGIN.*PRIVATE KEY|\b(?:session|correlation)\s*id\s*:|^\s*Player connection\s*\[\d+\]",
    re.IGNORECASE,
)
TOKEN = re.compile(
    r"(?:github_pat_|gh[pousr]_|ghs_)[\w-]+|\beyJ[\w-]+\.[\w-]+\.[\w-]+|[A-Za-z0-9+/=_-]{76,}",
    re.IGNORECASE,
)
URL = re.compile(r"(?:https?://|git\+https://)\S+", re.IGNORECASE)
USER_PATH = re.compile(
    r'((?:[A-Za-z]:)?[/\\]+(?:Users|home)[/\\]+)[^/\\\s"\r\n]+', re.IGNORECASE
)
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


ENV_HEADER = re.compile(r"\benvironment variables\s*:", re.IGNORECASE)
ENV_END = re.compile(
    r"\s*(?:(?:stderr|stdout)\s*\[|exit code:\s*-?\d+)\s*", re.IGNORECASE
)


class PrivateBlocks:
    """State for one log source. Never end an environment dump at a blank line:
    variables (including unknown names) can hold multiline values. Unity's Gradle
    exception delimits the useful output explicitly with stderr[ / stdout[.
    """

    def __init__(self):
        self.environment = False
        self.pem = False

    def lines(self, text):
        for raw in str(text).splitlines():
            raw = ANSI.sub("", raw).replace("\x00", "")
            if self.environment:
                if not ENV_END.fullmatch(raw):
                    continue
                self.environment = False
            if self.pem:
                if "-----END " in raw:
                    self.pem = False
                continue
            if ENV_HEADER.search(raw):
                self.environment = True
                yield "[environment dump omitted]"
            elif "-----BEGIN " in raw:
                self.pem = "-----END " not in raw
                yield "[private block omitted]"
            else:
                yield raw


# Only consult the numeric Bee response file actually named by a UnityLinker invocation.
# Never export arbitrary flags, paths, response-file contents or a directory-wide guess.
LINKER_RSP = re.compile(
    r'\bUnityLinker(?:\.exe)?"?\s+@"?Library[/\\]Bee[/\\]artifacts[/\\]rsp[/\\]([0-9]{1,20}\.rsp)(?=["\s]|$)',
    re.IGNORECASE,
)
ROOT_ARG = re.compile(
    r'^\s*"?(--include-(?:unity-)?root-assembly)"?(?:[=:]|[ \t]+)"?([^"\r\n]+?)"?[ \t]*$',
    re.IGNORECASE,
)


def linker_responses(project, live=()):
    """Only publish known plug-in names in explicit root options, never raw values."""
    project = project.resolve()
    refs = set(live)
    errors = project / "Diagnostics/ci-player-errors.json"
    try:
        if errors.resolve() == errors and errors.stat().st_size <= 2 * 1024**2:
            obj = json.loads(errors.read_bytes())
            for row in obj.get("errors", []) if isinstance(obj, dict) else []:
                if isinstance(row, dict) and isinstance(row.get("message"), str):
                    refs.update(LINKER_RSP.findall(row["message"]))
    except (OSError, ValueError):
        pass
    names = {n.casefold(): n for n in PINS}
    evidence = []
    for filename in sorted(refs)[:8]:
        if not re.fullmatch(r"[0-9]{1,20}\.rsp", filename, re.IGNORECASE):
            continue
        source = project / "Library/Bee/artifacts/rsp" / filename
        row = {"response": filename, "read": False}
        evidence.append(row)
        try:
            if source.resolve() != source or source.stat().st_size > 2 * 1024**2:
                continue
            data = source.read_bytes()
            enc = (
                "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
            )
            text = data.decode(enc)
        except (OSError, ValueError):
            continue
        known = set()
        count = 0
        for line in text.splitlines():
            m = ROOT_ARG.fullmatch(line)
            if not m or re.search(r"\s--", m[2]):
                continue
            count += 1
            basename = m[2].replace("\\", "/").rsplit("/", 1)[-1].casefold()
            plugin = names.get(basename) or names.get(basename + ".dll")
            if plugin:
                known.add(plugin)
        row.update(
            read=True,
            explicitRootOptionsRead=count,
            pinnedPluginsExplicitlyNamed=sorted(known),
        )
    return evidence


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
                    for s in {
                        str(path),
                        str(path).replace("\\", "/"),
                        str(path).replace("\\", "\\\\"),
                    }
                    if len(s) > 3
                )
        self.paths.sort(key=lambda x: len(x[0]), reverse=True)
        self.lock = threading.RLock()
        self.history = deque(maxlen=6)
        self.after = 0
        self.linker_refs = set()
        self.log = (self.dir / "build.log").open("w", encoding="utf-8", buffering=1)
        self.focus = (self.dir / "errors-and-context.txt").open(
            "w", encoding="utf-8", buffering=1
        )
        self.stage_name = "Start"
        self.started = time.monotonic()
        self._default_blocks = PrivateBlocks()
        self.data = {
            "app": APP,
            "version": VERSION,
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

    def stream(self):
        # stdout and Editor.log can interleave. A delimiter in one stream must not
        # expose a value from (or swallow a failure in) the other stream.
        return partial(self.line, blocks=PrivateBlocks())

    def line(self, message, *, blocks=None):
        with self.lock:
            for raw in (blocks or self._default_blocks).lines(message):
                if (
                    self.stage_name == "Unity"
                    and "unitylinker" in raw.lower()
                    and len(self.linker_refs) < 8
                ):
                    self.linker_refs.update(LINKER_RSP.findall(raw))
                if (
                    self.stage_name == "Unity"
                    and "Fatal error in Unity CIL Linker" in raw
                ):
                    self.data["unityFailure"] = "Fatal error in Unity CIL Linker"
                if (
                    self.stage_name == "Unity"
                    and "android.defaultConfig.versionCode is set to 0" in raw
                ):
                    self.data["unityFailure"] = (
                        "Gradle rejected launcher versionCode 0 (must be positive)"
                    )
                s = self.clean(raw)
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
        # Independent state for each complete BuildReport message, including truncated ones.
        return "\n".join(self.clean(line) for line in PrivateBlocks().lines(text))

    def linker_inventory(self, project):
        # An assembly inventory is not a list of linker roots. Keep the evidence separate.
        inventory = {"linkerResponses": linker_responses(project, self.linker_refs)}
        for rel in (
            "Assets",
            "Library/PlayerScriptAssemblies",
            "Library/Bee/PlayerScriptAssemblies",
            "Library/Bee/artifacts/Android/Managed",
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
                if rel == "Assets" or p.name in PINS:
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
            "android-startup.json",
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
            result=self.clean_text(result),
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
                "android-startup.json",
            ):
                if (self.dir / n).is_file():
                    out.write(self.dir / n, n)
        return z
