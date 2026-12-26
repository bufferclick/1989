"""Windows desktop front end; Tk/Win32, no browser runtime. No credentials in this UI."""

import ctypes
import json
import os
import queue
import shutil
import sys
import threading
import time
import tkinter as tk
import traceback
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from android_settings import repair as repair_android_settings
from editor_lock import ProjectBusy, recover_editor_lock
from engine import Executor, gh_exe, kit, login, run
from font_atlases import repair as repair_font_atlases
from linker_inputs import repair as repair_linker_inputs
from project import exclusive, has_import_cache, open_project, project_path
from startup_repair import RETAINED
from startup_repair import repair as repair_startup
from support import APP, REPO, UNITY, VERSION, Report

BASE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "BuffersMobilePortBuilder"
CONF = BASE / "settings.json"
DEFAULT_EDITOR = (
    Path(os.environ.get("ProgramFiles", "C:/Program Files"))
    / "Unity/Hub/Editor"
    / UNITY
    / "Editor/Unity.exe"
)
STEPS = ("Preflight", "Project", "Unity", "Verify", "Release")
NAVY = "#152337"
TEAL = "#08796c"
INK = "#142337"
MUTED = "#556679"
BG = "#f3f6f8"
WHITE = "#ffffff"


class Window:
    def __init__(self, root):
        self.root = root
        root.title(APP)
        root.geometry("930x765")
        root.minsize(760, 650)
        root.configure(bg=BG)
        root.iconbitmap(str(Path(__file__).resolve().parent / "builder.ico"))
        root.option_add("*Font", "{Segoe UI} 10")
        self.style = ttk.Style(root)
        if "vista" in self.style.theme_names():
            self.style.theme_use("vista")
        try:
            conf = json.loads(CONF.read_bytes())
        except (OSError, ValueError):
            conf = {}
        self.editor = tk.StringVar(value=conf.get("editor", str(DEFAULT_EDITOR)))
        self.workspace = tk.StringVar(
            value=conf.get("workspace", str(BASE / "workspace"))
        )
        self.archive = tk.StringVar(value=conf.get("archive", ""))
        self.bundle = conf.get("bundle", "")
        self.release = None
        self.apk = None
        self.bus = queue.Queue()
        self.active = False
        self.closing = False
        self.event = threading.Event()
        self.begin = 0
        self.console_rows = 0
        self.auth = None
        header = tk.Frame(root, bg=NAVY, padx=23, pady=14)
        header.pack(fill="x")
        left = tk.Frame(header, bg=NAVY)
        left.pack(side="left")
        self.label(left, "BUFFERS   /   BUILD TOOLS", NAVY, "#86dacf", 9, "bold").pack(
            anchor="w"
        )
        self.label(left, APP, NAVY, WHITE, 23, "bold").pack(anchor="w")
        self.label(
            left, "Local Android workstation  ·  Unity IL2CPP", NAVY, "#c1ccda", 10
        ).pack(anchor="w")
        badge = tk.Label(
            header,
            text=f" WINDOWS  /  x64  ·  {VERSION} ",
            fg="#b3eee6",
            bg="#243b4a",
            font=("Segoe UI", 9, "bold"),
            padx=6,
            pady=5,
        )
        badge.pack(side="right")
        body = tk.Frame(root, bg=BG, padx=21, pady=12)
        body.pack(fill="both", expand=True)
        card = tk.Frame(
            body,
            bg=WHITE,
            padx=14,
            pady=9,
            highlightthickness=1,
            highlightbackground="#d7e0e7",
        )
        card.pack(fill="x")
        card.columnconfigure(1, weight=1)
        self.label(card, "01    BUILD SETUP", WHITE, TEAL, 9, "bold").grid(
            row=0, column=0, sticky="w"
        )
        self.label(card, "Fixed repository: " + REPO, WHITE, MUTED, 9).grid(
            row=0, column=1, sticky="w"
        )
        self.inputs = []
        for index, (text, var, kind) in enumerate(
            (
                ("Unity Editor", self.editor, "exe"),
                ("SSD workspace", self.workspace, "dir"),
                ("Project ZIP  (optional)", self.archive, "zip"),
            ),
            1,
        ):
            self.label(card, text, WHITE, INK, 10).grid(
                row=index, column=0, sticky="w", padx=(0, 13), pady=3
            )
            e = ttk.Entry(card, textvariable=var)
            e.grid(row=index, column=1, sticky="ew", pady=3)
            b = ttk.Button(
                card, text="Browse…", command=lambda v=var, k=kind: self.browse(v, k)
            )
            b.grid(row=index, column=2, padx=(7, 0))
            self.inputs.extend((e, b))
        self.label(
            card,
            "Leave ZIP blank to download once. Reuse the same workspace to keep Library / Bee.",
            WHITE,
            MUTED,
            9,
        ).grid(row=4, column=0, columnspan=3, sticky="w", pady=(3, 0))
        authbar = tk.Frame(body, bg=BG)
        authbar.pack(fill="x", pady=(8, 7))
        self.sign = ttk.Button(
            authbar, text="Sign in with GitHub ↗", command=self.signin
        )
        self.sign.pack(side="left")
        self.label(
            authbar,
            "One-time browser sign-in · no PAT field · repository write access required",
            BG,
            MUTED,
            9,
        ).pack(side="left", padx=8)
        actions = tk.Frame(body, bg=BG)
        actions.pack(fill="x")
        self.build_btn = tk.Button(
            actions,
            text="  Build  ",
            bg=TEAL,
            fg=WHITE,
            activebackground="#095d56",
            activeforeground=WHITE,
            relief="flat",
            font=("Segoe UI", 11, "bold"),
            padx=18,
            pady=4,
            command=lambda: self.start(False),
        )
        self.build_btn.pack(side="left")
        self.retry = ttk.Button(
            actions, text="Retry APK upload", command=lambda: self.start(True)
        )
        self.retry.pack(side="left", padx=7)
        self.cancel = ttk.Button(
            actions, text="Cancel", state="disabled", command=self.stop
        )
        self.cancel.pack(side="left")
        self.clock = self.label(actions, "", BG, MUTED, 10)
        self.clock.pack(side="right")
        self.label(
            body,
            "Build automatically publishes the verified development APK as a prerelease. Debug logs stay on this PC.",
            BG,
            MUTED,
            9,
        ).pack(anchor="w", pady=(4, 8))
        bar = tk.Frame(body, bg=BG)
        bar.pack(fill="x")
        self.chips = {}
        for i, name in enumerate(STEPS, 1):
            l = tk.Label(
                bar,
                text=f"{i}  {name}",
                bg="#e4eaef",
                fg=MUTED,
                font=("Segoe UI", 9, "bold"),
                padx=8,
                pady=3,
            )
            l.pack(side="left", expand=True, fill="x", padx=(0, 3))
            self.chips[name] = l
        self.status = self.label(
            body,
            "Ready. Choose your Unity installation and workspace, then press Build.",
            BG,
            INK,
            10,
            "bold",
        )
        self.status.pack(fill="x", pady=(7, 4))
        self.status.configure(anchor="w", wraplength=750, justify="left")
        console = tk.Frame(body, bg="#152337", padx=8, pady=6)
        console.pack(fill="both", expand=True)
        self.label(console, "02    LIVE DEBUGGER", NAVY, "#86dacf", 9, "bold").pack(
            anchor="w"
        )
        area = tk.Frame(console, bg=NAVY)
        area.pack(fill="both", expand=True)
        self.text = tk.Text(
            area,
            bg="#101c2b",
            fg="#d4dfe8",
            insertbackground=WHITE,
            wrap="word",
            font=("Consolas", 9),
            height=7,
            relief="flat",
            padx=6,
            pady=5,
            state="disabled",
        )
        sb = ttk.Scrollbar(area, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        footer = tk.Frame(body, bg=BG)
        footer.pack(fill="x", pady=(9, 0))
        self.save = ttk.Button(footer, text="Save diagnostic ZIP…", command=self.export)
        self.save.pack(side="left")
        self.outputs = ttk.Button(footer, text="Open run folder", command=self.folder)
        self.outputs.pack(side="left", padx=6)
        self.link = ttk.Button(
            footer, text="View APK release ↗", state="disabled", command=self.visit
        )
        self.link.pack(side="right")
        self.write(
            [
                "No passwords or tokens belong here. The debugger records build steps, tool exits and Unity / linker stacks."
            ]
        )
        self.buttons()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.pump)

    @staticmethod
    def label(parent, text, bg, fg, size, bold="normal"):
        return tk.Label(
            parent, text=text, bg=bg, fg=fg, font=("Segoe UI", size, bold), anchor="w"
        )

    def remember(self):
        # Only paths; GitHub authentication is handled by the official CLI.
        try:
            BASE.mkdir(parents=True, exist_ok=True)
            CONF.write_text(
                json.dumps(
                    {
                        "editor": self.editor.get(),
                        "workspace": self.workspace.get(),
                        "archive": self.archive.get(),
                        "bundle": self.bundle,
                    }
                ),
                encoding="utf-8",
            )
        except OSError:
            pass

    def browse(self, var, kind):
        value = (
            filedialog.askdirectory()
            if kind == "dir"
            else filedialog.askopenfilename(
                filetypes=[("Unity Editor", "Unity.exe")]
                if kind == "exe"
                else [("Windows-ready project", "*.zip")]
            )
        )
        if value:
            var.set(value)

    def signin(self):
        try:
            if self.auth is None or self.auth.poll() is not None:
                self.auth = login()
            self.status.config(
                text="Finish sign-in in the GitHub CLI window and browser. Never share the sign-in code."
            )
        except OSError as e:
            messagebox.showerror(APP, str(e))

    def buttons(self):
        state = "disabled" if self.active else "normal"
        for b in [self.build_btn, self.retry, self.sign, *self.inputs]:
            b.configure(state=state)
        self.cancel.configure(state="normal" if self.active else "disabled")
        self.save.configure(
            state="normal"
            if self.bundle and Path(self.bundle).is_file()
            else "disabled"
        )
        self.outputs.configure(state=self.save.cget("state"))
        self.link.configure(state="normal" if self.release else "disabled")

    def post(self, k, v):
        if k != "line" or self.bus.qsize() < 1800:
            self.bus.put((k, v))

    def start(self, retry):
        if self.active:
            return

        def path(s):
            return Path(os.path.expandvars(s.strip().strip('"'))).expanduser().resolve()

        if not self.workspace.get().strip():
            messagebox.showerror(APP, "Choose a local workspace folder.")
            return
        w = path(self.workspace.get())
        allow_cold = False
        if not retry:
            spec, _ = kit()
            if (
                w.name == project_path(w, spec).name
                or (w / ".buffers-input.json").exists()
            ):
                messagebox.showinfo(
                    APP,
                    "Select the SSD workspace one folder above Project-… (the folder containing runs), not the Unity project itself.",
                )
                return
            if not has_import_cache(w, spec):
                allow_cold = messagebox.askyesno(
                    APP,
                    "No matching Unity import cache was found in this workspace.\n\n"
                    "If you have built before, choose No and select the same SSD workspace, "
                    "the folder containing runs and Project-… .\n\nStart a first / uncached build here instead?",
                    default="no",
                )
                if not allow_cold:
                    return
        e = path(self.editor.get())
        a = path(self.archive.get()) if self.archive.get().strip() else None
        self.active = True
        self.bundle = ""
        self.release = None
        self.apk = None
        self.begin = time.monotonic()
        self.event = threading.Event()
        self.remember()
        self.buttons()
        self.status.config(text="Starting…")
        self.write(["", "=== New local session ==="])

        def worker():
            try:
                run(
                    w,
                    e,
                    a,
                    self.event,
                    self.post,
                    retry,
                    allow_cold=allow_cold,
                    confirm_close=self.confirm_background_close,
                )
            except Exception as exc:  # noqa: BLE001 - last-resort UI error when reporting itself failed
                self.post(
                    "done",
                    f"Could not save the run: {type(exc).__name__}. Choose a writable local workspace with free space.",
                )

        threading.Thread(target=worker, daemon=True).start()

    def confirm_background_close(self):
        # Worker thread. Show the dialog on the Tk thread, never under a UI callback lock.
        answer = queue.Queue(maxsize=1)
        self.post("confirm-close", answer)
        while not self.event.is_set():
            try:
                return answer.get(timeout=0.2)
            except queue.Empty:
                pass
        return False

    def stop(self):
        if self.active and messagebox.askyesno(
            APP,
            "Cancel this operation? The project and compilation caches are kept. A release already published is not removed.",
        ):
            self.event.set()
            self.cancel.config(state="disabled")
            self.status.config(text="Cancelling the current operation…")

    def close(self):
        if self.active:
            self.stop()
            if self.event.is_set():
                self.closing = True
        else:
            self.remember()
            self.root.destroy()

    def write(self, rows):
        if not rows:
            return
        self.text.config(state="normal")
        self.text.insert("end", "\n".join(rows) + "\n")
        self.console_rows += len(rows)
        if self.console_rows > 1300:
            self.text.delete("1.0", f"{self.console_rows - 1000}.0")
            self.console_rows = 1000
        self.text.see("end")
        self.text.config(state="disabled")

    def pump(self):
        lines = []
        for _ in range(400):
            try:
                k, v = self.bus.get_nowait()
            except queue.Empty:
                break
            if k == "line":
                lines.append(v)
            elif k == "stage":
                self.status.config(text=v + " in progress…")
                for name, chip in self.chips.items():
                    chip.configure(
                        bg=TEAL if name == v else "#e4eaef",
                        fg=WHITE if name == v else MUTED,
                    )
            elif k == "confirm-close":
                approved = False
                try:
                    if self.active and not self.event.is_set():
                        approved = messagebox.askyesno(
                            APP,
                            "A previous background Unity build is still using this exact project.\n\n"
                            "Ask that build to close normally and continue here? Its unfinished work may need to run again. "
                            "No other Unity project or Unity Hub will be closed.\n\n"
                            "Choose No to leave it running.",
                            default="no",
                            parent=self.root,
                        )
                finally:
                    v.put(approved)
            elif k == "apk":
                self.apk = v
            elif k == "release":
                self.release = v
            elif k == "bundle":
                self.bundle = v
            elif k == "done":
                self.active = False
                self.status.config(text=v)
                self.buttons()
                self.remember()
                if self.closing:
                    self.root.destroy()
                    return
        self.write(lines)
        if self.active:
            n = int(time.monotonic() - self.begin)
            self.clock.configure(
                text=f"{n // 3600:02}:{(n // 60) % 60:02}:{n % 60:02} elapsed"
            )
        self.root.after(100, self.pump)

    def export(self):
        if not self.bundle:
            return
        dst = filedialog.asksaveasfilename(
            initialfile=Path(self.bundle).name,
            defaultextension=".zip",
            filetypes=[("Redacted diagnostic bundle", "*.zip")],
        )
        if dst and Path(dst).resolve() != Path(self.bundle).resolve():
            try:
                shutil.copyfile(self.bundle, dst)
            except OSError as e:
                messagebox.showerror(APP, str(e))

    def folder(self):
        if self.bundle:
            os.startfile(str(Path(self.bundle).parent))

    def visit(self):
        if self.release and self.release.startswith(
            "https://github.com/" + REPO + "/releases/tag/android-diagnostic-pc-"
        ):
            webbrowser.open(self.release)


def smoke(dest):
    # Exercise the shipped GUI, bundled CLI, ZIP, real Windows extraction and warm reuse.
    # This path has NO code to run Unity or create a release.
    # Fixtures below include a simulated database and a lock holder. Never run
    # them in an existing directory (especially a user's real warm workspace).
    try:
        dest.mkdir(parents=True, exist_ok=False)
    except OSError:
        return 2
    try:
        root = tk.Tk()
        root.withdraw()
        Window(root)
        root.update_idletasks()
        assert root.title() == APP
        root.destroy()
        spec, commit = kit()
        r = Report(dest / "test-run", [(dest, "<work>")])
        ex = Executor(r, threading.Event())
        gh = gh_exe()
        ex.cmd("Bundled GitHub CLI", [gh, "--version"], github=True)

        def download(p):
            with p.open("xb") as f:
                ex.cmd(
                    "Read pinned private artifact",
                    [
                        gh,
                        "api",
                        f"repos/{REPO}/actions/artifacts/{spec['artifact']}/zip",
                    ],
                    github=True,
                    output=f,
                )

        p = open_project(dest, spec, None, download, r, ex.check)

        def no_download(_):
            raise AssertionError("Downloaded twice")

        assert open_project(dest, spec, None, no_download, r, ex.check) == p
        # Exercise the same in-place upgrade a returning user gets. No real Unity cache
        # exists on this runner; a sentinel checks that the updater never clears it.
        sentinel = p / "Library/Bee/smoke-cache-marker"
        sentinel.parent.mkdir(parents=True, exist_ok=True)
        sentinel.write_bytes(b"unchanged")
        # Reproduce the user's warm retry (including the separate builder.lock) on
        # the real extracted input. First a genuine Windows sharing violation,
        # then the very same marker after its owner has gone. Never start Unity.
        with (p / "Library/ArtifactDB").open("xb") as db:
            db.write(b"import cache test sentinel")
        (p / "Library/Artifacts").mkdir(exist_ok=True)
        lock = p / "Temp/UnityLockfile"
        lock.parent.mkdir(exist_ok=True)
        with lock.open("xb") as marker:
            marker.write(b"test marker")

        def no_close():
            raise AssertionError("Cannot close an unknown file user")

        with exclusive(dest):
            assert has_import_cache(dest, spec)
            assert (
                open_project(
                    dest, spec, None, no_download, r, ex.check, reuse_only=True
                )
                == p
            )
            with lock.open("rb") as held:
                try:
                    recover_editor_lock(p, DEFAULT_EDITOR, r, ex.check, no_close)
                except ProjectBusy as exc:
                    assert "still reports the project lock in use" in str(exc), str(exc)
                else:
                    raise AssertionError("Cleared a live lock")
                assert held.read() == b"test marker" and lock.exists()
            recover_editor_lock(p, DEFAULT_EDITOR, r, ex.check, no_close)
            assert not lock.exists() and has_import_cache(dest, spec)
            assert sentinel.read_bytes() == b"unchanged"
        first = repair_linker_inputs(p)
        assert len(first["corrected"]) == 10 and not first["alreadyLibrary"]
        assert open_project(dest, spec, None, no_download, r, ex.check) == p
        second = repair_linker_inputs(p)
        assert not second["corrected"] and len(second["alreadyLibrary"]) == 10
        # Model a 1.0.1 workspace with its ten DLLs already corrected. Upgrade this
        # exact old project in place; the second repair must not dirty inputs again.
        changes = repair_android_settings(p)
        assert changes == {
            "previousVersionCode": 0,
            "versionCode": 1,
            "cursorImport": "corrected",
        }, changes
        assert (
            open_project(dest, spec, None, no_download, r, ex.check, reuse_only=True)
            == p
        )
        assert repair_android_settings(p) == {
            "previousVersionCode": 1,
            "versionCode": 1,
            "cursorImport": "already configured",
        }
        assert sentinel.read_bytes() == b"unchanged"
        # Now upgrade the very same project from 1.0.3 to the original-title build.
        assert repair_android_settings(p, minimum_code=2)["versionCode"] == 2
        assert repair_startup(p)["reboundAssets"] == 26
        assert not repair_linker_inputs(p, pins=RETAINED)["corrected"]
        assert repair_startup(p)["changedFiles"] == 0
        # Exact state produced by the previous 1.1.1 upgrade, not a mock font graph.
        assert repair_font_atlases(p) == {
            "installed": 4,
            "referencesChecked": 17,
            "changedFiles": 25,
        }
        assert repair_font_atlases(p) == {
            "installed": 0,
            "referencesChecked": 17,
            "changedFiles": 0,
        }
        assert repair_startup(p)["changedFiles"] == 0
        assert has_import_cache(dest, spec) and sentinel.read_bytes() == b"unchanged"
        r.finish(
            "Windows GUI, live/stale project lock checks, project extraction, ten linker header repairs, positive Android version code, cursor import, cache sentinel and reuse passed"
        )
        (dest / "smoke.txt").write_text(
            "Verified GUI, CLI, held marker preserved, stale marker recovered in the same warm workspace, pinned Windows project, ten repaired libraries, versionCode 0 to 1, cursor settings, 26 original UI assets rebound, reference-only UI DLLs retired, Android boot/icon upgrade, four restored dynamic TMP atlases and idempotent warm reuse. Builder revision "
            + commit
        )
        return 0
    except Exception:  # noqa: BLE001 - windowed EXE must return a visible CI diagnostic
        (dest / "smoke.txt").write_text(traceback.format_exc(), encoding="utf-8")
        return 1


if __name__ == "__main__":
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDPIAware()
        # Don't make external tools load DLLs from PyInstaller's private extraction directory.
        if getattr(sys, "frozen", False):
            ctypes.windll.kernel32.SetDllDirectoryW(None)
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test":
        sys.exit(smoke(Path(sys.argv[2])))
    root = tk.Tk()
    Window(root)
    root.mainloop()
