"""Recover only this prepared project's Unity marker, inside project.exclusive().

A previous builder (including 1.0.0–1.0.2) ran an Editor in the background. A
filename isn't proof that it is still running, nor is a process name proof of
ownership. Never clear a busy file, stop by image name, or touch Library/Bee.
"""

import os
import re
import stat
import tempfile
import time
from pathlib import Path


class ProjectBusy(RuntimeError):
    pass


KEEP = " Keep this workspace and Library/Bee; do not rename the lock."


def unity_command(editor, project, log):
    # Also the exact argv of the older builders which left no PID receipt.
    return [
        editor,
        "-batchmode",
        "-nographics",
        "-quit",
        "-projectPath",
        project,
        "-buildTarget",
        "Android",
        "-executeMethod",
        "BuffersPcBuild.Run",
        "-logFile",
        log,
    ]


def session_kind(image, args, editor, project):
    """Only a single, absolute project argument can exclude an unrelated Editor.
    For a close offer require the *entire* old launch signature and selected binary,
    including the private temp log, not just -batchmode or a path substring.
    """
    try:
        paths = [i for i, s in enumerate(args) if s.lower() == "-projectpath"]
        if len(paths) != 1 or not (p := Path(args[paths[0] + 1])).is_absolute():
            return "unknown"
        if not p.samefile(project):
            return "other"
        log = Path(args[-1])
        if (
            image
            and Path(image).is_absolute()
            and Path(image).samefile(editor)
            and Path(args[0]).is_absolute()
            and Path(args[0]).samefile(editor)
            and log.is_absolute()
            and log.name == "Editor.local.log"
            and re.fullmatch(r"buffers-editor-[a-z0-9_]{8}", log.parent.name)
            and log.parent.parent.samefile(tempfile.gettempdir())
            and list(args[1:]) == unity_command(image, str(p), str(log))[1:]
        ):
            return "builder"
        return "local"
    except (OSError, ValueError, IndexError, TypeError):
        return "unknown"


def marker_present(project):
    """Fail closed on inaccessible paths, links and junctions (including dangling ones)."""
    temp = project / "Temp"
    lock = temp / "UnityLockfile"
    for p, expected in (
        (project, stat.S_ISDIR),
        (temp, stat.S_ISDIR),
        (lock, stat.S_ISREG),
    ):
        try:
            info = p.lstat()
        except FileNotFoundError:
            if p == project:
                raise ProjectBusy(
                    "The cached project disappeared. Select the original workspace."
                ) from None
            return False
        except OSError as exc:
            if p == lock and getattr(exc, "winerror", None) in (32, 33):
                return True  # check the owner; don't mistake a sharing violation for absence
            raise ProjectBusy(
                "Could not inspect the project lock path. Nothing changed." + KEEP
            ) from None
        if getattr(
            info, "st_file_attributes", 0
        ) & stat.FILE_ATTRIBUTE_REPARSE_POINT or not expected(info.st_mode):
            raise ProjectBusy(
                "Unexpected linked or nonstandard Unity lock path. Nothing changed."
                + KEEP
            )
    return True


def _candidate(sessions):
    relevant = [(pid, kind) for pid, kind in sessions if kind != "other"]
    if any(k == "local" for _, k in relevant):
        raise ProjectBusy(
            "A Unity Editor is using this project, but it is not the builder's background command. Save and close only that Editor normally, then click Build."
            + KEEP
        )
    if any(k == "unknown" for _, k in relevant) or len(relevant) > 1:
        raise ProjectBusy(
            "Could not uniquely identify which Unity Editor is using this project. No Editor was closed. Wait for it to finish, then click Build."
            + KEEP
        )
    return relevant[0][0] if relevant else None


def _clear_if_idle(api, project, editor, report, check):
    """Allow a brief shutdown/sharing delay. The exclusive handle is never dropped
    between checking for active Editors and disposing of *that same file*.
    """
    lock = project / "Temp/UnityLockfile"
    for attempt in range(5):
        check()
        try:
            with api.exclusive_marker(lock) as handle:
                if _candidate(api.sessions(editor, project)) is not None:
                    raise ProjectBusy(
                        "A previous background build is still running, but Windows does not identify it as holding this marker. Wait for it to finish and click Build."
                        + KEEP
                    )
                check()
                if handle is None:
                    report.line(
                        "Unity released the project marker while the builder was checking it."
                    )
                    return True
                api.clear_marker(handle)
        except api.MarkerInUse:
            if attempt < 4:
                time.sleep(0.25)
            continue
        if marker_present(project):
            raise ProjectBusy(
                "The project lock reappeared during recovery. Stopped before changing build inputs."
                + KEEP
            )
        report.line(
            "Stale UnityLockfile cleared: Windows granted exclusive access and no Editor was using this project. No process was closed to clear the file."
        )
        return True
    return False


def recover_editor_lock(project, editor, report, check, confirm=None):
    """Called before any input repairs or output moves. A UI decision is optional;
    without one, a live process is never signalled. No force-close fallback.
    """
    check()
    if not marker_present(project):
        return
    report.line(
        "Found Temp/UnityLockfile. Checking Windows ownership before touching the project…"
    )
    if os.name != "nt":
        raise ProjectBusy(
            "Cannot verify a Windows project lock on this platform." + KEEP
        )
    import windows_editor as api

    lock = project / "Temp/UnityLockfile"
    if _clear_if_idle(api, project, editor, report, check):
        return
    # An exclusive open failed. Only offer to close a positively identified sole
    # holder. Restart Manager supplies the actual file user's PID AND creation time.
    sessions = api.sessions(editor, project)
    owners = api.file_users(lock)
    if _clear_if_idle(api, project, editor, report, check):
        return  # a slow exit, not something to close
    # Share classifications, never another application's arguments, PID or paths.
    report.line(
        "Windows lock probe: "
        + ", ".join(
            f"{k}={sum(kind == k for _, kind in sessions)}"
            for k in ("builder", "local", "unknown", "other")
        )
        + f"; file users identified={len(owners)}."
    )
    pid = _candidate(sessions)
    if not pid or len(owners) != 1 or owners[0][0] != pid:
        raise ProjectBusy(
            "Windows still reports the project lock in use, not solely by an identifiable previous builder run. Nothing was closed or removed. Wait a moment and click Build; save the diagnostic ZIP if it persists."
            + KEEP
        )
    owner = owners[0]
    with api.process_handle(owner) as handle:
        report.line(
            "Windows identified the previous background build for this exact project. Giving it time to exit normally…"
        )
        if handle is not None and not api.wait_exit(handle, 3, check):
            check()
            approved = confirm is not None and confirm()
            check()
            if not approved:
                raise ProjectBusy(
                    "Left the previous background build running. Click Build again after it exits."
                    + KEEP
                )
            if not api.wait_exit(handle, 0, check):
                if _candidate(api.sessions(editor, project)) != pid or api.file_users(
                    lock
                ) != [owner]:
                    raise ProjectBusy(
                        "Lock ownership changed during confirmation. No close request was sent. Click Build to check again."
                        + KEEP
                    )
                if not api.wait_exit(handle, 0, check):
                    sent = api.request_normal_close(pid)
                    report.line(
                        "Normal close requested for the confirmed background Editor only."
                        if sent
                        else "The background Editor has no window accepting a close request. Waiting for its batch command to exit…"
                    )
                    if not api.wait_exit(handle, 15, check):
                        raise ProjectBusy(
                            "The background build has not exited. It was not force-stopped. Let it finish, then click Build; save the diagnostic ZIP if it persists."
                            + KEEP
                        )
    report.line(
        "Previous background Editor exited. Rechecking the project lock before continuing."
    )
    if not _clear_if_idle(api, project, editor, report, check):
        raise ProjectBusy(
            "The Editor exited but another handle still holds the lock. Nothing was removed. Wait, then click Build."
            + KEEP
        )
