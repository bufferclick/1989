"""Local build pipeline. GitHub hosts the source ZIP and verified releases, not the player build."""

import codecs
import contextlib
import datetime as dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import uuid
import zipfile
from collections import deque
from pathlib import Path

from android_settings import repair as repair_android_settings
from editor_lock import ProjectBusy, marker_present, recover_editor_lock, unity_command
from font_atlases import repair as repair_font_atlases
from linker_inputs import repair as repair_linker_inputs
from project import digest, exclusive, has_import_cache, open_project
from startup_repair import RETAINED
from startup_repair import repair as repair_startup
from support import APK, REPO, UNITY, Report, linker_responses

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "original-port" / "ci"))
from verify_apk import check as check_payload
from verify_apk import check_badging

RUN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}")
TAG_PREFIX = "android-diagnostic-pc-"


def new_id():
    return dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8]


def kit():
    spec = json.loads((HERE / "input.json").read_bytes())
    build = json.loads((HERE / "build-stamp.json").read_bytes())
    if not (
        re.fullmatch("[0-9a-f]{64}", spec["sha256"])
        and str(spec["artifact"]).isdigit()
        and re.fullmatch("[0-9a-f]{40}", build["commit"])
    ):
        raise ValueError("Invalid builder provenance")
    return spec, build["commit"]


def gh_exe():
    bundled = HERE / "vendor/gh.exe"
    if bundled.is_file():
        return bundled
    found = shutil.which("gh")
    if not found:
        raise FileNotFoundError("GitHub CLI is missing. Use the packaged Windows EXE.")
    return Path(found).resolve()


def environment(github=False):
    env = os.environ.copy()
    for k in list(env):
        if k.upper() in (
            "GH_DEBUG",
            "GH_REPO",
            "GH_ENTERPRISE_TOKEN",
            "GITHUB_ENTERPRISE_TOKEN",
        ) or (
            not github
            and re.search(
                "TOKEN|PASSWORD|SECRET|CREDENTIAL|UNITY_LICENSE|UNITY_SERIAL|UNITY_EMAIL|KEYSTORE",
                k,
                re.IGNORECASE,
            )
        ):
            env.pop(k, None)
    if github:
        env.update(
            GH_HOST="github.com",
            GH_NO_UPDATE_NOTIFIER="1",
            GH_PROMPT_DISABLED="1",
            NO_COLOR="1",
        )
    return env


def login():
    # The interactive code belongs in GitHub CLI's own window, never in the debugger.
    env = environment(True)
    env.pop("GH_PROMPT_DISABLED", None)
    return subprocess.Popen(
        [
            str(gh_exe()),
            "auth",
            "login",
            "--hostname",
            "github.com",
            "--git-protocol",
            "https",
            "--web",
        ],
        env=env,
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


class Cancelled(Exception):
    pass


class Executor:
    def __init__(self, report, event):
        self.report = report
        self.event = event

    def check(self):
        if self.event.is_set():
            raise Cancelled("Cancelled by user; the workspace and caches were kept.")

    def cmd(
        self,
        label,
        args,
        *,
        github=False,
        output=None,
        loud=True,
        logfile=None,
        capture=False,
        timeout=None,
    ):
        self.check()
        start = time.monotonic()
        self.report.line("Starting " + label)
        # Never run user input in a shell. Never combine binary download bytes with stderr.
        pipe = subprocess.PIPE if output is None else output
        proc = subprocess.Popen(
            [str(a) for a in args],
            stdin=subprocess.DEVNULL,
            stdout=pipe,
            stderr=subprocess.STDOUT if output is None else subprocess.PIPE,
            env=environment(github),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            cwd=self.report.run,
        )
        lines = deque(maxlen=4000 if capture else 12)
        stream = proc.stdout if output is None else proc.stderr
        stream_errors = []
        pipe_line = self.report.stream()
        editor_line = self.report.stream()

        def drain():
            try:
                with stream:
                    for b in stream:
                        s = b.decode("utf-8", errors="replace").rstrip()
                        lines.append(s[:24000])
                        if loud:
                            pipe_line(s)
            except (OSError, ValueError) as e:
                stream_errors.append(e)

        reader = threading.Thread(target=drain, daemon=True)
        reader.start()
        offset = 0
        pending = ""
        decoder = codecs.getincrementaldecoder("utf-8-sig")(errors="replace")

        def tail(final=False):
            nonlocal offset, pending
            if not logfile or not logfile.exists():
                return
            try:
                with logfile.open("rb") as f:
                    f.seek(offset)
                    while chunk := f.read(256 * 1024):
                        offset += len(chunk)
                        s = pending + decoder.decode(chunk)
                        rows = s.split("\n")
                        pending = rows.pop()
                        for row in rows:
                            editor_line(row.rstrip("\r"))
                        if len(pending) > 128000:
                            pending = "[long Unity log record omitted]"
                        if not final:
                            break
                if final and pending:
                    editor_line(pending + decoder.decode(b"", final=True))
            except PermissionError:
                if final:
                    self.report.line(
                        "Editor log still locked after exit; see the structured BuildReport."
                    )

        try:
            while proc.poll() is None:
                self.check()
                tail()
                if timeout and time.monotonic() - start > timeout:
                    raise TimeoutError(label + " timed out")
                self.event.wait(0.25)
        finally:
            if proc.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        [
                            str(
                                Path(os.environ["SystemRoot"]) / "System32/taskkill.exe"
                            ),
                            "/PID",
                            str(proc.pid),
                            "/T",
                            "/F",
                        ],
                        capture_output=True,
                        check=False,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
            reader.join(timeout=12)
            tail(True)
        self.report.line(
            f"{label}: exit {proc.returncode} in {time.monotonic() - start:.1f}s"
        )
        self.report.data.setdefault("processes", []).append(
            {
                "tool": label,
                "exit": proc.returncode,
                "seconds": round(time.monotonic() - start, 2),
            }
        )
        self.check()
        if stream_errors:
            raise OSError(f"Could not read {label} output: {stream_errors[0]}")
        if proc.returncode:
            if not loud:
                for s in list(lines)[-8:]:
                    self.report.line(s)
            detail = self.report.data.get("unityFailure") if logfile else None
            hint = " " + detail + "." if detail else ""
            raise RuntimeError(
                f"{label} exited {proc.returncode}.{hint} See errors-and-context.txt and build.log."
            )
        return "\n".join(lines) if capture else ""


def tools(editor, verify_only=False):
    if not editor.is_file() or editor.name.lower() != "unity.exe":
        raise ValueError(
            "Select Unity.exe from your Unity 2022.3.62f2 Editor installation."
        )
    android = editor.parent / "Data/PlaybackEngines/AndroidPlayer"
    java = android / "OpenJDK/bin/java.exe"
    sdk = android / "SDK"
    ndk = android / "NDK/source.properties"
    versions = sorted(
        (
            p
            for p in (sdk / "build-tools").glob("*")
            if re.fullmatch(r"\d+(\.\d+)+", p.name)
        ),
        key=lambda p: tuple(map(int, p.name.split("."))),
        reverse=True,
    )
    for p in versions:
        aapt = p / "aapt.exe"
        signer = p / "lib/apksigner.jar"
        if (
            aapt.is_file()
            and signer.is_file()
            and java.is_file()
            and (verify_only or ndk.is_file())
        ):
            return java, aapt, signer, ndk
    raise ValueError(
        "In Unity Hub add Android Build Support, Android SDK & NDK Tools, and OpenJDK to 2022.3.62f2. Use the Hub-supplied tools in External Tools."
    )


def verify(apk, scenes, toolset, execute):
    java, aapt, signer, _ = toolset
    if not apk.is_file() or apk.stat().st_size == 0:
        raise ValueError("Unity did not produce a new APK.")
    execute.cmd(
        "APK signature verification", [java, "-jar", signer, "verify", "--verbose", apk]
    )
    badging = execute.cmd(
        "Android manifest check",
        [aapt, "dump", "badging", apk],
        capture=True,
        loud=False,
    )
    code = check_badging(badging)
    execute.report.line(f"Verified packaged Android versionCode: {code}")
    if code < 2:
        raise ValueError(
            "Not the startup-repaired APK (expected versionCode 2 or newer)"
        )
    startup = json.loads((scenes.parent / "android-startup.json").read_bytes())
    icons = re.findall(
        r"^application-icon-[0-9]+:'(res/[^'\r\n]+)'\r?$", badging, re.MULTILINE
    )
    with zipfile.ZipFile(apk) as z:
        if (
            startup.get("schema") != 1
            or startup.get("customLogos") != 0
            or startup.get("firstScene") != "Menu"
            or startup.get("playScene") != "Scene"
            or not all(
                isinstance(startup.get(k), int) and startup[k] > 0
                for k in ("flatIconSlots", "adaptiveIconSlots")
            )
            or not icons
            or any(z.getinfo(path).file_size <= 0 for path in set(icons))
        ):
            raise ValueError(
                "Missing startup, splash or Android launcher icon evidence. Not publishing."
            )
    execute.report.line(
        "Original menu/house import, zero custom logos and Android launcher icon resources verified (not a device test)."
    )
    check_payload(apk, scenes)
    execute.report.line(
        "Scene/import report, Unity data, original package and both ARM64/x86_64 ELF payloads verified."
    )
    return digest(apk, execute.check)


def publish(receipt, apk, gh, execute):
    tag = TAG_PREFIX + receipt["attempt"]
    url = f"https://github.com/{REPO}/releases/tag/{tag}"
    args = [
        gh,
        "release",
        "create",
        tag,
        apk,
        "--repo",
        REPO,
        "--target",
        receipt["commit"],
        "--prerelease",
        "--latest=false",
        "--title",
        "Original Android diagnostic · " + receipt["attempt"],
        "--notes",
        f"Verified local development APK from buffers mobile port builder. Partial original-code Android port; not device-tested.\n\nAPK SHA-256: {receipt['sha256']}\nPrepared project ZIP SHA-256: {receipt['source']}\nBuilder revision: {receipt['commit']}",
    ]
    try:
        execute.cmd("Create release and upload verified APK", args, github=True)
    except RuntimeError:
        execute.report.line(
            "Checking whether this exact release already completed. No overwrite or deletion will be attempted."
        )
    # Also confirms success after an interrupted response. Never accept a stale/different asset.
    result = json.loads(
        execute.cmd(
            "Confirm published release asset",
            [gh, "api", f"repos/{REPO}/releases/tags/{tag}"],
            github=True,
            loud=False,
            capture=True,
        )
    )
    if (
        result.get("draft")
        or not result.get("prerelease")
        or result.get("tag_name") != tag
        or not any(
            a["name"] == APK
            and a["state"] == "uploaded"
            and a["size"] == apk.stat().st_size
            and a.get("digest") == "sha256:" + receipt["sha256"]
            for a in result.get("assets", [])
        )
    ):
        raise ValueError(
            "The published APK digest/size was not confirmed. The verified local APK is retained; use Retry upload."
        )
    return url


def access(gh, execute):
    try:
        can = execute.cmd(
            "GitHub repository write-access check",
            [gh, "api", f"repos/{REPO}", "--jq", ".permissions.push"],
            github=True,
            loud=False,
            capture=True,
            timeout=45,
        )
    except RuntimeError as e:
        raise RuntimeError(
            "Sign in with the GitHub sign-in button and an account with write access to bufferclick/captest, then try again."
        ) from e
    if can.strip() != "true":
        raise PermissionError(
            "This GitHub account needs repository write access to publish the APK."
        )


def atomic_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, path)


@contextlib.contextmanager
def private_editor_log(report):
    """Unity helpers can keep the raw log open briefly after Unity.exe exits on Windows."""
    folder = Path(tempfile.mkdtemp(prefix="buffers-editor-"))
    try:
        yield folder / "Editor.local.log"
    finally:
        # Best effort only: never replace a linker error, cancellation or successful
        # result with a cleanup exception. Never copy this raw log into the share ZIP.
        removed = False
        for delay in (0, 0.15, 0.4, 0.8):
            if delay:
                time.sleep(delay)
            try:
                shutil.rmtree(folder)
                removed = True
                break
            except FileNotFoundError:
                removed = True
                break
            except PermissionError:
                continue
            except OSError:
                break
        if not removed:
            report.line(
                "Cleanup warning: a private Editor log remains in the local Temp directory. It is not in the diagnostic ZIP."
            )


def build(
    work,
    editor,
    archive,
    spec,
    commit,
    r,
    ex,
    gh,
    *,
    allow_cold=False,
    confirm_close=None,
):
    r.stage("Preflight")
    cold = not has_import_cache(work, spec)
    if cold and not allow_cold:
        raise RuntimeError(
            "No matching import cache in this SSD workspace. Stopped before download or Unity; select the folder used on the previous attempt."
        )
    ts = tools(editor)
    access(gh, ex)
    free = shutil.disk_usage(work).free / 1024**3
    r.data.update(
        builderCommit=commit,
        source=spec,
        system=platform.system() + " " + platform.version(),
        architecture=platform.machine(),
        cpuThreads=os.cpu_count(),
        freeGiB=round(free, 1),
        hadLocalLibrary=not cold,
        sdkBuildTools=ts[1].parent.name,
    )
    r.line(
        f"{platform.system()} {platform.version()} · {platform.machine()} · {os.cpu_count()} logical CPUs · {free:.1f} GiB free · build-tools {ts[1].parent.name}"
    )
    r.line(ts[3].read_text(encoding="utf-8", errors="replace")[:500])
    r.line("No overclock, voltage changes, forced clean build or priority overrides.")
    if free < (20 if cold else 8):
        raise OSError(
            "Choose a local SSD workspace with at least 20 GiB free for the first build (8 GiB for retries)."
        )
    r.stage("Project")

    def download(dest):
        with dest.open("xb") as f:
            ex.cmd(
                "Download Windows-safe source ZIP",
                [gh, "api", f"repos/{REPO}/actions/artifacts/{spec['artifact']}/zip"],
                github=True,
                output=f,
            )

    p = open_project(
        work, spec, archive, download, r, ex.check, reuse_only=not allow_cold
    )
    d = p / "Diagnostics"
    out = d / APK
    recover_editor_lock(p, editor, r, ex.check, confirm_close)
    # A warm retry may be the only chance to inspect the actual failed command before Bee replaces it.
    previous = linker_responses(p)
    if previous:
        r.data["previousLinkerResponses"] = previous
    repair = repair_linker_inputs(p, pins=RETAINED)
    r.data["linkerInputRepair"] = repair
    r.line(
        f"Verified DLL module kind for {len(RETAINED)} retained exported plug-ins: {len(repair['corrected'])} corrected, {len(repair['alreadyLibrary'])} previously corrected. Project ZIP and Library/Bee unchanged."
    )
    settings = repair_android_settings(p, minimum_code=2)
    r.data["androidSettings"] = settings
    r.line(
        f"Android versionCode: {settings['previousVersionCode']} -> {settings['versionCode']}; cursor import: {settings['cursorImport']}. Library/Bee kept."
    )

    startup = repair_startup(p, ex.check)
    r.data["startupRepair"] = startup
    r.line(
        f"Original Android startup: {startup['verifiedAssets']} UI assets checked; {startup['reboundAssets']} rebound to live Unity UI, text and navigation packages. Menu, Play, house handoff and launcher art installed. Keeping Library/Bee."
    )

    fonts = repair_font_atlases(p, ex.check)
    r.data["fontAtlasRepair"] = fonts
    r.line(
        f"Dynamic TMP font atlases: {fonts['installed']} installed; {fonts['referencesChecked']} original font/material references checked. Source fonts and Library/Bee retained."
    )

    def still_closed():
        ex.check()
        if marker_present(p):
            raise ProjectBusy(
                "A Unity lock appeared after preflight. Stopped before launching another Editor. Keep this workspace and click Build to check again."
            )

    still_closed()
    for name in (
        APK,
        "editor-import.json",
        "pc-build-report.json",
        "ci-player-errors.json",
        "android-startup.json",
    ):
        old = d / name
        if old.exists():
            backup = r.run / "prior-output"
            backup.mkdir(exist_ok=True)
            old.rename(backup / name)
    r.stage("Unity")
    r.line(
        f"Launching Unity {UNITY} for Android IL2CPP: BuffersPcBuild.Run (strict development player)."
    )
    try:
        with private_editor_log(r) as log:
            still_closed()
            ex.cmd(
                "Unity Editor / Bee / linker / IL2CPP / Gradle",
                unity_command(editor, p, log),
                logfile=log,
            )
    finally:
        r.collect(p)
    if (
        json.loads((d / "pc-build-report.json").read_bytes()).get("result")
        != "Succeeded"
    ):
        raise ValueError(
            "No successful current-run Unity BuildReport; refusing to publish."
        )
    r.stage("Verify")
    sha = verify(out, d / "editor-import.json", ts, ex)
    r.line("APK SHA-256: " + sha)
    apk = r.run / APK
    out.rename(apk)
    for name in ("editor-import.json", "android-startup.json"):
        shutil.copyfile(d / name, r.run / name)
    receipt = {
        "attempt": r.run.name,
        "sha256": sha,
        "source": spec["sha256"],
        "commit": commit,
    }
    atomic_json(r.run / "verified.json", receipt)
    atomic_json(work / "last-verified.json", {"attempt": r.run.name})
    r.emit("apk", str(apk))
    r.stage("Release")
    return publish(receipt, apk, gh, ex)


def retry(work, editor, spec, commit, r, ex, gh):
    r.stage("Verify")
    marker = work / "last-verified.json"
    if not marker.is_file():
        raise ValueError("No verified local APK to upload in this workspace.")
    attempt = json.loads(marker.read_bytes())["attempt"]
    if not RUN_ID.fullmatch(attempt):
        raise ValueError("Invalid verified-build pointer")
    folder = work / "runs" / attempt
    v = json.loads((folder / "verified.json").read_bytes())
    apk = folder / APK
    if (
        v.get("attempt") != attempt
        or v.get("commit") != commit
        or v.get("source") != spec["sha256"]
        or verify(apk, folder / "editor-import.json", tools(editor, True), ex)
        != v["sha256"]
    ):
        raise ValueError("Verified build identity or APK bytes changed; not uploading.")
    access(gh, ex)
    r.stage("Release")
    return publish(v, apk, gh, ex)


def run(
    work,
    editor,
    archive,
    event,
    emit,
    upload_only=False,
    *,
    allow_cold=False,
    confirm_close=None,
):
    attempt = new_id()
    folder = work / "runs" / attempt
    folder.mkdir(parents=True)
    r = Report(folder, [(work, "<workspace>"), (editor.parent, "<editor>")], emit)
    url = None
    result = "Failed"
    try:
        spec, commit = kit()
        ex = Executor(r, event)
        gh = gh_exe()
        with exclusive(work):
            if upload_only:
                url = retry(work, editor, spec, commit, r, ex, gh)
            else:
                url = build(
                    work,
                    editor,
                    archive,
                    spec,
                    commit,
                    r,
                    ex,
                    gh,
                    allow_cold=allow_cold,
                    confirm_close=confirm_close,
                )
        result = "Published"
        r.emit("release", url)
    except Cancelled as e:
        result = "Cancelled"
        r.line(str(e))
    except Exception as e:  # noqa: BLE001 - record all stage failures at the UI boundary
        r.line(traceback.format_exc())
        result = f"Failed at {r.stage_name}: {e}"
    finally:
        z = r.finish(result)
        emit("bundle", str(z))
        emit("done", r.clean_text(result))
    return url
