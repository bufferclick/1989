"""Editor recovery must never equate a filename, image name or recycled PID with ownership."""

import contextlib
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from editor_lock import (
    ProjectBusy,
    marker_present,
    recover_editor_lock,
    session_kind,
    unity_command,
)
from project import exclusive


class SignatureTests(unittest.TestCase):
    def test_only_exact_previous_build_is_closeable(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            here, sibling = base / "Project", base / "Project-copy"
            here.mkdir()
            sibling.mkdir()
            editor = base / "Unity.exe"
            editor.touch()
            log = (
                Path(tempfile.gettempdir()).resolve()
                / "buffers-editor-abcd_123/Editor.local.log"
            )
            args = [str(v) for v in unity_command(editor, here, log)]

            def kind(args, image=editor):
                return session_kind(str(image), args, editor, here)

            self.assertEqual(kind(args), "builder")
            self.assertEqual(kind([str(editor), "-projectPath", str(sibling)]), "other")
            self.assertEqual(kind([str(editor), "-projectPath", str(here)]), "local")
            self.assertEqual(kind([str(editor)]), "unknown")
            self.assertEqual(kind([*args, "-projectPath", str(sibling)]), "unknown")
            self.assertEqual(kind([str(editor), "-projectPath", "Project"]), "unknown")
            other_editor = base / "other/Unity.exe"
            other_editor.parent.mkdir()
            other_editor.touch()
            for a, img in [
                (args, other_editor),
                ([*args, "-extra"], editor),
                (args[0:1] + args[2:], editor),
                ([*args[:-3], "Other.Run", *args[-2:]], editor),
                ([*args[:-1], str(base / "Editor.local.log")], editor),
                ([*args[:-1], str(log.parent / "else.log")], editor),
            ]:
                with self.subTest(a=a, image=img):
                    self.assertNotEqual(kind(a, img), "builder")

    def test_nonregular_marker_is_not_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            self.assertFalse(marker_present(project))
            (project / "Temp/UnityLockfile").mkdir(parents=True)
            with self.assertRaises(ProjectBusy):
                marker_present(project)


@unittest.skipUnless(
    os.name == "nt", "real Windows process, Restart Manager and NTFS checks"
)
class WindowsLockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bin_dir = tempfile.TemporaryDirectory(prefix="Editor With Spaces ")
        cls.addClassCleanup(cls.bin_dir.cleanup)
        cls.editor = Path(cls.bin_dir.name) / "Unity.exe"
        csc = (
            Path(os.environ["SystemRoot"])
            / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        )
        subprocess.run(
            [
                str(csc),
                "/nologo",
                "/target:winexe",
                "/reference:System.Windows.Forms.dll",
                "/out:" + str(cls.editor),
                str(Path(__file__).parent / "fixtures/LockHolder.cs"),
            ],
            check=True,
        )

    def setUp(self):
        import windows_editor

        self.api = windows_editor
        base = tempfile.TemporaryDirectory(prefix="Cached Workspace ")
        self.addCleanup(base.cleanup)
        self.work = Path(base.name).resolve()
        self.project = self.work / "Project-test"
        self.lock = self.project / "Temp/UnityLockfile"
        self.lock.parent.mkdir(parents=True)
        self.lock.write_bytes(b"old marker")
        self.cache = self.project / "Library/Bee/already-built"
        self.cache.parent.mkdir(parents=True)
        self.cache.write_bytes(b"preserved")
        self.report = Mock()
        self.log_dir = tempfile.TemporaryDirectory(prefix="buffers-editor-")
        self.addCleanup(self.log_dir.cleanup)
        self.log = Path(self.log_dir.name) / "Editor.local.log"
        self.args = unity_command(self.editor, self.project, self.log)

    def holder(self, args, lock=None):
        cwd = Path(tempfile.mkdtemp(dir=self.work))
        (cwd / "marker-path").write_text(str(lock or self.lock), encoding="utf-8")
        child = subprocess.Popen([str(a) for a in args], cwd=cwd)

        def cleanup():
            if child.poll() is None:
                child.kill()  # test's own fixture only
            child.wait(timeout=5)

        self.addCleanup(cleanup)
        deadline = time.monotonic() + 8
        while not (cwd / "ready").is_file():
            if child.poll() is not None or time.monotonic() >= deadline:
                self.fail("Windows lock fixture did not start")
            time.sleep(0.05)
        return child, cwd

    def recover(self, confirm=None):
        with exclusive(self.work):
            recover_editor_lock(
                self.project, self.editor, self.report, lambda: None, confirm
            )

    def not_asked(self):
        self.fail("Must not offer to close this process")

    def test_stale_marker_and_unrelated_live_editor(self):
        other = self.work / "Project-test-copy"
        other_lock = other / "Temp/UnityLockfile"
        other_lock.parent.mkdir(parents=True)
        child, cwd = self.holder([self.editor, "-projectPath", other], other_lock)
        self.recover(self.not_asked)
        self.assertFalse(self.lock.exists())
        self.assertTrue(other_lock.exists())
        self.assertIsNone(child.poll())
        self.assertFalse((cwd / "close-received").exists())
        self.assertEqual(self.cache.read_bytes(), b"preserved")

    def test_unknown_file_user_cannot_be_force_unlocked(self):
        with (
            self.lock.open("rb"),
            self.assertRaisesRegex(ProjectBusy, "still reports.*in use"),
        ):
            self.recover(self.not_asked)
        self.assertEqual(self.lock.read_bytes(), b"old marker")
        self.assertEqual(self.cache.read_bytes(), b"preserved")

    def test_interactive_project_owner_is_not_closed(self):
        child, cwd = self.holder([self.editor, "-projectPath", self.project])
        with self.assertRaisesRegex(ProjectBusy, "Save and close only that Editor"):
            self.recover(self.not_asked)
        self.assertIsNone(child.poll())
        self.assertTrue(self.lock.exists())
        self.assertFalse((cwd / "close-received").exists())

    def test_unidentified_editor_even_with_shareable_marker_is_left_alone(self):
        # No -projectPath; cannot prove that this Editor is unrelated. A filename
        # alone, or the ability to open the marker, must not trump that uncertainty.
        child, cwd = self.holder([self.editor], self.work / "other-marker")
        with self.assertRaisesRegex(ProjectBusy, "Could not uniquely identify"):
            self.recover(self.not_asked)
        self.assertEqual(self.lock.read_bytes(), b"old marker")
        self.assertIsNone(child.poll())
        self.assertFalse((cwd / "close-received").exists())

    def test_previous_background_build_decline_then_confirm_normal_close(self):
        child, cwd = self.holder(self.args)
        self.assertEqual(
            [
                kind
                for pid, kind in self.api.sessions(self.editor, self.project)
                if pid == child.pid
            ],
            ["builder"],
            "Windows did not identify the exact old invocation",
        )
        self.assertEqual(
            [pid for pid, _ in self.api.file_users(self.lock)],
            [child.pid],
            "Windows did not identify the lock fixture as its sole file user",
        )
        no = Mock(return_value=False)
        with self.assertRaisesRegex(ProjectBusy, "Left the previous"):
            self.recover(no)
        no.assert_called_once_with()
        self.assertFalse((cwd / "close-received").exists())
        self.assertIsNone(child.poll())
        yes = Mock(return_value=True)
        self.recover(yes)
        yes.assert_called_once_with()
        self.assertEqual(child.wait(timeout=3), 0)
        self.assertTrue((cwd / "close-received").is_file())
        self.assertFalse(self.lock.exists())
        self.assertEqual(self.cache.read_bytes(), b"preserved")

    def test_ownership_change_while_user_decides_stops_without_signalling(self):
        child, cwd = self.holder(self.args)
        with contextlib.ExitStack() as changed:

            def confirm():
                changed.enter_context(
                    patch.object(self.api, "file_users", return_value=[])
                )
                return True

            with self.assertRaisesRegex(ProjectBusy, "ownership changed"):
                self.recover(confirm)
        self.assertFalse((cwd / "close-received").exists())
        self.assertIsNone(child.poll())
        self.assertTrue(self.lock.exists())

    def test_an_unresponsive_batch_editor_is_not_killed(self):
        child, cwd = self.holder(self.args)
        (cwd / "ignore-close").touch()
        wait = self.api.wait_exit
        # Exercise real WM_CLOSE, shorten grace periods for the intentionally hung fixture.
        with (
            patch.object(
                self.api,
                "wait_exit",
                side_effect=lambda h, s, c: wait(h, min(s, 0.5), c),
            ),
            self.assertRaisesRegex(ProjectBusy, "not force-stopped"),
        ):
            self.recover(lambda: True)
        self.assertTrue((cwd / "close-received").exists())
        self.assertIsNone(child.poll())
        self.assertTrue(self.lock.exists())
