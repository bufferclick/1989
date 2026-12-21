"""Offline tests; fake tool exits and a synthetic APK are never sent to GitHub."""

import contextlib
import json
import os
import shutil
import struct
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import engine
from project import (
    digest,
    exclusive,
    has_import_cache,
    open_project,
    project_path,
    safe_members,
)
from support import APK, Report
from verify_apk import LIBRARIES, SCENES


def import_data():
    return {
        "editor": "2022.3.62f2",
        "scenes": [
            {"path": s, "missingBehaviours": 0, "gameObjects": 3} for s in SCENES
        ],
        "issues": [],
        "resolvedDropChildren": 55,
    }


class FakeExecutor:
    def __init__(self, r, fault=""):
        self.report = r
        self.fault = fault
        self.calls = []
        self.attempt = None
        self.apk = None

    def check(self):
        pass

    def cmd(self, label, args, **kw):
        self.calls.append(label)
        if "access check" in label:
            return "true"
        if label.startswith("Unity Editor"):
            d = Path(args[args.index("-projectPath") + 1]) / "Diagnostics"
            assert not (d / APK).exists() and not (d / "editor-import.json").exists()
            (d / "android-startup.json").write_text(
                json.dumps(
                    {
                        "schema": 1,
                        "customLogos": 1 if self.fault == "logo" else 0,
                        "flatIconSlots": 12,
                        "adaptiveIconSlots": 6,
                        "firstScene": "Menu",
                        "playScene": "Scene",
                    }
                )
            )
            (d / "editor-import.json").write_text(json.dumps(import_data()))
            (d / "pc-build-report.json").write_text(
                json.dumps(
                    {"result": "Failed" if self.fault == "linker" else "Succeeded"}
                )
            )
            with zipfile.ZipFile(d / APK, "w") as z:
                for n in [
                    "res/mipmap-anydpi-v26/app_icon.xml",
                    "AndroidManifest.xml",
                    "classes.dex",
                    "assets/bin/Data/data.unity3d",
                ]:
                    z.writestr(n, "fixture")
                for abi, m in [("arm64-v8a", 183), ("x86_64", 62)]:
                    b = bytearray(64)
                    b[:6] = b"\x7fELF\x02\x01"
                    struct.pack_into("<HH", b, 16, 3, m)
                    for lib in LIBRARIES:
                        if self.fault != "payload" or lib != "libunity.so":
                            z.writestr("lib/" + abi + "/" + lib, b)
            if self.fault == "linker":
                raise RuntimeError(
                    "ManagedStripped: Fatal error in Unity CIL Linker\nSystem.NullReferenceException\n  at Linker.Step()"
                )
        if "signature" in label and self.fault == "signature":
            raise RuntimeError("Signature failed")
        if "manifest check" in label:
            code = 0 if self.fault == "zero-code" else 2
            icon = (
                ""
                if self.fault == "icon"
                else "\napplication-icon-160:'res/mipmap-anydpi-v26/app_icon.xml'"
            )
            return f"package: name='org.grannylegacy.portdiagnostic' versionCode='{code}'\nsdkVersion:'24'\napplication-debuggable{icon}"
        if label.startswith("Create release"):
            assert (
                "--prerelease" in args
                and "--latest=false" in args
                and "--target" in args
                and "--clobber" not in args
            )
            self.attempt = args[3]
            self.apk = args[4]
            if self.fault == "upload":
                raise RuntimeError("Network error")
        if "Confirm published" in label:
            if self.fault == "upload":
                raise RuntimeError("Release not found")
            return json.dumps(
                {
                    "tag_name": self.attempt,
                    "prerelease": True,
                    "draft": False,
                    "assets": [
                        {
                            "name": self.apk.name,
                            "state": "uploaded",
                            "size": self.apk.stat().st_size,
                            "digest": "sha256:" + digest(self.apk),
                        }
                    ],
                }
            )
        return ""


class BuilderTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.w = Path(t.name)
        self.p = self.w / "fixture"
        self.d = self.p / "Diagnostics"
        self.d.mkdir(parents=True)
        self.spec = {"sha256": "a" * 64, "artifact": 42}
        self.commit = "b" * 40
        self.id = engine.new_id()
        self.r = Report(self.w / "runs" / self.id, [(self.w, "<workspace>")])
        self.addCleanup(
            lambda: None if self.r.log.closed else self.r.finish("Test ended")
        )
        ndk = self.w / "source.properties"
        ndk.write_text("Pkg.Revision = fixture")
        self.ts = (
            self.w / "java.exe",
            self.w / "aapt.exe",
            self.w / "apksigner.jar",
            ndk,
        )

    def do_build(self, x):
        with (
            patch.object(engine, "tools", return_value=self.ts),
            patch.object(engine, "open_project", return_value=self.p),
            patch.object(
                engine,
                "repair_linker_inputs",
                return_value={"corrected": [], "alreadyLibrary": []},
            ),
            patch.object(
                engine,
                "repair_android_settings",
                return_value={
                    "previousVersionCode": 0,
                    "versionCode": 1,
                    "cursorImport": "corrected",
                },
            ),
            patch.object(
                engine,
                "repair_font_atlases",
                return_value={"installed": 4, "referencesChecked": 17},
            ),
            patch.object(
                engine,
                "repair_startup",
                return_value={"verifiedAssets": 26, "reboundAssets": 26},
            ),
            patch.object(
                shutil,
                "disk_usage",
                return_value=shutil._ntuple_diskusage(40 * 1024**3, 0, 40 * 1024**3),
            ),
        ):
            return engine.build(
                self.w,
                Path("Unity.exe"),
                None,
                self.spec,
                self.commit,
                self.r,
                x,
                Path("gh.exe"),
                allow_cold=True,
            )

    def test_warm_retry_guard_checks_same_project_and_preserves_cache(self):
        x = FakeExecutor(self.r)
        with self.assertRaisesRegex(RuntimeError, "Stopped before download"):
            engine.build(
                self.w,
                Path("Unity.exe"),
                None,
                self.spec,
                self.commit,
                self.r,
                x,
                Path("gh.exe"),
            )
        self.assertFalse(x.calls)
        p = project_path(self.w, self.spec)
        (p / "Library/Artifacts").mkdir(parents=True)
        (p / "Library/ArtifactDB").write_bytes(b"cached")
        self.assertFalse(has_import_cache(self.w, self.spec))
        (p / ".buffers-input.json").write_text(json.dumps(self.spec))
        self.assertTrue(has_import_cache(self.w, self.spec))
        self.assertFalse(has_import_cache(self.w, dict(self.spec, artifact=99)))
        self.assertEqual((p / "Library/ArtifactDB").read_bytes(), b"cached")

    def test_busy_lock_stops_in_project_before_moving_outputs_or_launching_unity(self):
        lock = self.p / "Temp/UnityLockfile"
        lock.parent.mkdir()
        lock.write_bytes(b"marker")
        (self.d / APK).write_bytes(b"prior")
        x = FakeExecutor(self.r)
        with lock.open("rb"), self.assertRaises(engine.ProjectBusy):
            self.do_build(x)
        self.assertEqual(self.r.stage_name, "Project")
        self.assertEqual(x.calls, ["GitHub repository write-access check"])
        self.assertEqual((self.d / APK).read_bytes(), b"prior")
        self.assertEqual(lock.read_bytes(), b"marker")
        self.assertFalse((self.w / "last-verified.json").exists())

    def test_locked_private_log_does_not_mask_unity_exit(self):
        owned = self.w / "private-temp"
        owned.mkdir()
        with (
            patch.object(engine.tempfile, "mkdtemp", return_value=str(owned)),
            patch.object(
                engine.shutil, "rmtree", side_effect=PermissionError("in use")
            ),
            patch.object(engine.time, "sleep"),
            self.assertRaisesRegex(RuntimeError, "ManagedStripped"),
            engine.private_editor_log(self.r) as path,
        ):
            path.write_text("raw private data")
            raise RuntimeError("ManagedStripped failed")
        with zipfile.ZipFile(self.r.finish("Linker failed")) as z:
            self.assertIn(b"Cleanup warning", z.read("build.log"))
            self.assertNotIn(
                b"raw private data", b"".join(z.read(n) for n in z.namelist())
            )

    @unittest.skipUnless(os.name == "nt", "Win32 delete-sharing regression")
    def test_real_windows_handle_cannot_hide_unity_error(self):
        with contextlib.ExitStack() as held:
            with (
                self.assertRaisesRegex(RuntimeError, "Unity exited 1"),
                patch.object(engine.time, "sleep"),
                engine.private_editor_log(self.r) as path,
            ):
                held.enter_context(path.open("wb")).write(b"private raw editor log")
                raise RuntimeError("Unity exited 1")
            self.assertTrue(path.exists())
        shutil.rmtree(path.parent)

    def test_linker_failure_never_releases_even_with_old_or_partial_apk(self):
        (self.d / APK).write_bytes(b"old")
        (self.d / "editor-import.json").write_text("{}")
        x = FakeExecutor(self.r, "linker")
        with self.assertRaisesRegex(RuntimeError, "ManagedStripped"):
            self.do_build(x)
        self.assertFalse(any("release" in s for s in x.calls))
        self.assertFalse((self.w / "last-verified.json").exists())
        self.assertEqual((self.r.run / "prior-output" / APK).read_bytes(), b"old")
        self.assertTrue((self.r.dir / "pc-build-report.json").is_file())

    def test_unsigned_or_missing_native_payload_never_releases(self):
        for fault in ("signature", "payload"):
            with self.subTest(fault=fault):
                for f in self.d.iterdir():
                    f.unlink()
                x = FakeExecutor(self.r, fault)
                with self.assertRaises((RuntimeError, KeyError)):
                    self.do_build(x)
                self.assertFalse(any("release" in s for s in x.calls))
                self.assertFalse((self.w / "last-verified.json").exists())

    def test_no_release_or_receipt_for_packaged_version_zero(self):
        x = FakeExecutor(self.r, "zero-code")
        with self.assertRaisesRegex(ValueError, "positive Android versionCode"):
            self.do_build(x)
        self.assertFalse(any("release" in s for s in x.calls))
        self.assertFalse((self.w / "last-verified.json").exists())

    def test_missing_icon_or_custom_splash_refuses_release(self):
        for fault in ("icon", "logo"):
            with self.subTest(fault=fault):
                for f in self.d.iterdir():
                    f.unlink()
                x = FakeExecutor(self.r, fault)
                with self.assertRaisesRegex(ValueError, "launcher icon evidence"):
                    self.do_build(x)
                self.assertFalse(any("release" in s for s in x.calls))
                self.assertFalse((self.w / "last-verified.json").exists())

    def test_success_requires_remote_digest_and_prerelease(self):
        x = FakeExecutor(self.r)
        url = self.do_build(x)
        self.assertIn("releases/tag/android-diagnostic-pc-" + self.id, url)
        self.assertTrue((self.r.run / APK).is_file())
        self.assertEqual(x.calls[-1], "Confirm published release asset")

    def test_upload_failure_retries_without_rebuilding_and_refuses_changed_apk(self):
        with self.assertRaisesRegex(RuntimeError, "not found"):
            self.do_build(FakeExecutor(self.r, "upload"))
        x = FakeExecutor(self.r)
        with patch.object(engine, "tools", return_value=self.ts):
            engine.retry(
                self.w,
                Path("Unity.exe"),
                self.spec,
                self.commit,
                self.r,
                x,
                Path("gh.exe"),
            )
            self.assertFalse(any("Unity Editor" in s for s in x.calls))
            with (self.r.run / APK).open("ab") as f:
                f.write(b"extra")
            y = FakeExecutor(self.r)
            with self.assertRaisesRegex(ValueError, "identity or APK bytes changed"):
                engine.retry(
                    self.w,
                    Path("Unity.exe"),
                    self.spec,
                    self.commit,
                    self.r,
                    y,
                    Path("gh.exe"),
                )
            self.assertFalse(any("release" in s for s in y.calls))

    def test_share_zip_is_allowlisted_and_redacted_without_losing_linker_stack(self):
        self.r.line("ghp_" + "X" * 40 + " alice@example.org C:\\Users\\Lena\\Work")
        self.r.line(repr(r"C:\Users\Lena\AppData\Local\Temp\Editor.local.log"))
        self.r.line("authorization: Bearer private-value")
        self.r.line("https://example.invalid/foo?sig=private-value")
        self.r.line(
            "-----BEGIN PRIVATE KEY-----\nsecret-body-bytes\n-----END PRIVATE KEY-----"
        )
        self.r.line(
            "ManagedStripped failed\nSystem.NullReferenceException\n  at Mono.Linker.Steps.MarkStep()"
        )
        (self.r.dir / "private.txt").write_text("private-value")
        (self.d / "ci-player-errors.json").write_text(
            json.dumps(
                {
                    "errors": [
                        {
                            "step": "ManagedStripped",
                            "message": "System.NullReferenceException\n  at Mono.Linker.X()\npassword=private-value",
                        }
                    ]
                }
            )
        )
        self.r.collect(self.p)
        with zipfile.ZipFile(self.r.finish("Failed")) as z:
            self.assertNotIn("private.txt", z.namelist())
            text = b"\n".join(z.read(n) for n in z.namelist())
            for value in [
                "Lena",
                "alice@example.org",
                "private-value",
                "ghp_",
                "secret-body-bytes",
            ]:
                self.assertNotIn(value.encode(), text)
            self.assertIn(b"Mono.Linker.Steps.MarkStep()", text)

    def test_env_dumps_never_enter_live_or_shared_output_but_gradle_error_survives(
        self,
    ):
        live = []
        self.r.emit = lambda kind, value: live.append(value) if kind == "line" else None
        self.r.stage("Unity")
        editor, pipe = self.r.stream(), self.r.stream()
        failure = "android.defaultConfig.versionCode is set to 0, but it should be a positive integer."
        env = "Environment Variables:\r\nUSERNAME = private-user\r\nPROGRAMFILES(X86) = private-programs\r\n\r\nPRIVATE-UNKNOWN = private-line\r\nprivate-continuation"
        editor(env)
        # A delimiter on the other stream must not disclose more of the Editor's dump.
        pipe("stderr[\nOther output")
        editor("COMPUTERNAME = private-host")
        editor("stderr[\nFAILURE: Gradle build failed\n" + failure + "\n]")
        editor("Session Id: private-session\nPlayer connection [5] [Id] private-device")
        self.assertIn("versionCode 0", self.r.data["unityFailure"])
        for n, msg in [
            ("ci-player-errors.json", env + "\nstdout[\n" + failure),
            ("pc-build-report.json", env),
        ]:
            (self.d / n).write_text(
                json.dumps({"errors": [{"step": "Gradle", "message": msg}]})
            )
        self.r.collect(self.p)
        with zipfile.ZipFile(self.r.finish("Failed")) as z:
            payload = b"\n".join(z.read(n) for n in z.namelist()).decode()
            for text in (payload, "\n".join(live)):
                for v in (
                    "private-user",
                    "private-programs",
                    "private-line",
                    "private-continuation",
                    "private-host",
                    "private-device",
                    "private-session",
                ):
                    self.assertNotIn(v, text)
                self.assertIn("[environment dump omitted]", text)
                self.assertIn(failure, text)
            self.assertIn(failure.encode(), z.read("errors-and-context.txt"))
            self.assertIn(failure.encode(), z.read("ci-player-errors.json"))

    def test_rejects_unsafe_or_aliasing_project_members(self):
        for names in [
            ["../outside"],
            ["Assets/A", "assets/a"],
            ["Assets/a", "Assets/a/child"],
            ["C:/bad"],
            ["Assets/x:stream"],
            ["Assets/CON.txt"],
            ["Assets/ends."],
        ]:
            zpath = self.w / "test.zip"
            with zipfile.ZipFile(zpath, "w") as z:
                for n in names:
                    z.writestr(n, "x")
            with zipfile.ZipFile(zpath) as z, self.assertRaises(ValueError):
                safe_members(z)

    def test_wrong_digest_never_extracts(self):
        z = self.w / "wrong.zip"
        z.write_bytes(b"unrelated")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            open_project(self.w, self.spec, z, None, self.r, lambda: None)
        self.assertFalse((self.w / ("Project-" + "a" * 12)).exists())

    def test_single_workspace_and_cancel_before_spawning(self):
        with (
            exclusive(self.w),
            self.assertRaisesRegex(RuntimeError, "Another builder"),
            exclusive(self.w),
        ):
            pass
        ev = threading.Event()
        ev.set()
        x = engine.Executor(self.r, ev)
        with self.assertRaises(engine.Cancelled):
            x.cmd("No process", ["not-an-executable"])

    def test_unity_env_does_not_receive_github_auth(self):
        with patch.dict(
            os.environ,
            {"GH_TOKEN": "dummy", "UNITY_PASSWORD": "dummy", "GH_DEBUG": "1"},
        ):
            env = engine.environment()
            self.assertFalse(set(env) & {"GH_TOKEN", "UNITY_PASSWORD", "GH_DEBUG"})
            self.assertNotIn("GH_DEBUG", engine.environment(True))
