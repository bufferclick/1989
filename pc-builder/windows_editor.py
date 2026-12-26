"""Windows-only, least-privilege operations for the local Unity project lock.

Restart Manager is queried for one file, never asked to shut applications down.
Process inspection is restricted to Unity.exe. No command lines, paths, window
titles or raw WMI output go to the debugger or to the diagnostic ZIP.
"""

import contextlib
import ctypes as C
import json
import os
import subprocess
import time
from ctypes import wintypes as W
from pathlib import Path

from editor_lock import KEEP, ProjectBusy, session_kind

kernel = C.WinDLL("kernel32", use_last_error=True)
rm = C.WinDLL("rstrtmgr", use_last_error=True)
user = C.WinDLL("user32", use_last_error=True)
P = C.POINTER
ref = C.byref


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn


open_file = bind(
    kernel,
    "CreateFileW",
    W.HANDLE,
    W.LPCWSTR,
    W.DWORD,
    W.DWORD,
    W.LPVOID,
    W.DWORD,
    W.DWORD,
    W.HANDLE,
)
close = bind(kernel, "CloseHandle", W.BOOL, W.HANDLE)
file_info = bind(
    kernel, "GetFileInformationByHandleEx", W.BOOL, W.HANDLE, C.c_int, W.LPVOID, W.DWORD
)
file_path = bind(
    kernel, "GetFinalPathNameByHandleW", W.DWORD, W.HANDLE, W.LPWSTR, W.DWORD, W.DWORD
)
set_info = bind(
    kernel, "SetFileInformationByHandle", W.BOOL, W.HANDLE, C.c_int, W.LPVOID, W.DWORD
)


class StandardInfo(C.Structure):
    _fields_ = [
        ("allocation", C.c_longlong),
        ("size", C.c_longlong),
        ("links", W.DWORD),
        ("deleting", C.c_ubyte),
        ("directory", C.c_ubyte),
    ]


class MarkerInUse(Exception):
    pass


@contextlib.contextmanager
def exclusive_marker(path):
    # GENERIC_READ | DELETE, share NOTHING, OPEN_EXISTING, OPEN_REPARSE_POINT.
    # No write/truncate, create, follow-final-link or forced delete flags.
    h = open_file(str(path), 0x80010000, 0, None, 3, 0x00200000, None)
    if h == W.HANDLE(-1).value:
        err = C.get_last_error()
        if err in (2, 3):  # file or Temp directory vanished
            yield None
            return
        if err in (32, 33):  # sharing/lock violation, NOT evidence of a stale marker
            raise MarkerInUse
        raise ProjectBusy(
            f"Windows denied exclusive access to the Unity lock (error {err}). Nothing removed."
            + KEEP
        )
    try:
        # Check the object actually opened (including through intermediate paths),
        # not just an earlier lstat. The builder operates on a local SSD workspace.
        attrs = (W.DWORD * 2)()  # FILE_ATTRIBUTE_TAG_INFO
        details = StandardInfo()
        final = C.create_unicode_buffer(32768)
        n = file_path(h, final, len(final), 0)
        if (
            not file_info(h, 9, attrs, C.sizeof(attrs))
            or attrs[0] & (0x10 | 0x400)
            or not file_info(h, 1, ref(details), C.sizeof(details))
            or details.links != 1
            or details.deleting
            or details.directory
            or not 0 < n < len(final)
            or Path(final.value.removeprefix("\\\\?\\")) != path
        ):
            raise ProjectBusy(
                "Could not verify a regular UnityLockfile at the exact local project path. Nothing removed."
                + KEEP
            )
        yield h
    finally:
        close(h)


def clear_marker(handle):
    # FileDispositionInfo, ordinary NT deletion on *close of this exclusive handle*.
    # No close-then-unlink race and no POSIX override of another user's open file.
    delete = C.c_ubyte(1)
    if not set_info(handle, 4, ref(delete), C.sizeof(delete)):
        raise ProjectBusy(
            f"Windows would not clear the idle Unity marker (error {C.get_last_error()})."
            + KEEP
        )


# Built-in Windows PowerShell/CIM (not an optional module, no scripts or elevation).
# Fixed script, no interpolated paths, shell input, environment dump or process list
# in logs. Select only the fields needed; an inaccessible Editor remains ambiguous.
_CIM = """$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);
$rows=@(Get-CimInstance Win32_Process -Filter 'Name=''Unity.exe''' -Property ProcessId,ExecutablePath,CommandLine | Select-Object ProcessId,ExecutablePath,CommandLine);
ConvertTo-Json -InputObject $rows -Compress"""
parse_args = bind(
    C.WinDLL("shell32"), "CommandLineToArgvW", P(W.LPWSTR), W.LPCWSTR, P(C.c_int)
)
local_free = bind(kernel, "LocalFree", W.HANDLE, W.HANDLE)


def argv(command):
    if not command:
        return []
    count = C.c_int()
    values = parse_args(command, ref(count))
    if not values:
        return []
    try:
        return values[: count.value]
    finally:
        local_free(C.cast(values, W.HANDLE))


def sessions(editor, project):
    try:
        ps = (
            Path(os.environ["SystemRoot"])
            / "System32/WindowsPowerShell/v1.0/powershell.exe"
        )
        proc = subprocess.run(
            [str(ps), "-NoProfile", "-NoLogo", "-NonInteractive", "-Command", _CIM],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=15,
            check=True,
        )
        rows = json.loads(proc.stdout.decode("utf-8-sig"))
        if not isinstance(rows, list):
            raise TypeError
        return [
            (
                int(r["ProcessId"]),
                session_kind(
                    r["ExecutablePath"], argv(r["CommandLine"]), editor, project
                ),
            )
            for r in rows
        ]
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError):
        # Some WMI errors contain the raw command. Do not chain them into a report.
        raise ProjectBusy(
            "Could not verify running Unity Editors with Windows. No Editor was closed and no marker was cleared."
            + KEEP
        ) from None


class UniqueProcess(C.Structure):
    _fields_ = [("pid", W.DWORD), ("start", W.FILETIME)]


class ProcessInfo(C.Structure):
    _fields_ = [
        ("process", UniqueProcess),
        ("app", W.WCHAR * 256),
        ("service", W.WCHAR * 64),
        ("type", C.c_int),
        ("status", W.ULONG),
        ("session", W.DWORD),
        ("restartable", W.BOOL),
    ]


rm_start = bind(rm, "RmStartSession", W.DWORD, P(W.DWORD), W.DWORD, W.LPWSTR)
rm_add = bind(
    rm,
    "RmRegisterResources",
    W.DWORD,
    W.DWORD,
    W.UINT,
    P(W.LPCWSTR),
    W.UINT,
    P(UniqueProcess),
    W.UINT,
    P(W.LPCWSTR),
)
rm_list = bind(
    rm, "RmGetList", W.DWORD, W.DWORD, P(W.UINT), P(W.UINT), P(ProcessInfo), P(W.DWORD)
)
rm_end = bind(rm, "RmEndSession", W.DWORD, W.DWORD)


def ticks(ft):
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def file_users(path):
    session = W.DWORD()
    if rm_start(ref(session), 0, C.create_unicode_buffer(33)):
        return []  # unknown, never authorize a close
    try:
        if rm_add(session, 1, (W.LPCWSTR * 1)(str(path)), 0, None, 0, None):
            return []
        needed, count, reason = W.UINT(), W.UINT(), W.DWORD()
        info = None
        for _ in range(3):
            rc = rm_list(session, ref(needed), ref(count), info, ref(reason))
            if rc == 0:
                return [
                    (p.process.pid, ticks(p.process.start))
                    for p in (info or [])[: count.value]
                ]
            if rc != 234 or not 0 < needed.value <= 64:  # ERROR_MORE_DATA
                break
            count.value = needed.value
            info = (ProcessInfo * count.value)()
        return []
    finally:
        rm_end(session)


open_process = bind(kernel, "OpenProcess", W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
process_times = bind(
    kernel, "GetProcessTimes", W.BOOL, W.HANDLE, *([P(W.FILETIME)] * 4)
)
wait = bind(kernel, "WaitForSingleObject", W.DWORD, W.HANDLE, W.DWORD)
enum_cb = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
enum_windows = bind(user, "EnumWindows", W.BOOL, enum_cb, W.LPARAM)
window_pid = bind(user, "GetWindowThreadProcessId", W.DWORD, W.HWND, P(W.DWORD))
post = bind(user, "PostMessageW", W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)


@contextlib.contextmanager
def process_handle(owner):
    pid, start = owner
    # SYNCHRONIZE + QUERY_LIMITED_INFORMATION; not even PROCESS_TERMINATE.
    # Hold a reference across the UI confirmation. A PID alone is never an identity.
    h = open_process(0x101000, False, pid)
    if not h:
        if C.get_last_error() == 87:  # PID no longer exists
            yield None
            return
        raise ProjectBusy(
            "Windows did not grant access to verify the background Editor. Nothing was closed."
            + KEEP
        )
    try:
        times = [W.FILETIME() for _ in range(4)]
        if not process_times(h, *(ref(ft) for ft in times)) or ticks(times[0]) != start:
            raise ProjectBusy(
                "The lock owner's process identity changed. No close request was sent. Click Build to recheck."
                + KEEP
            )
        yield h
    finally:
        close(h)


def wait_exit(handle, seconds, check):
    deadline = time.monotonic() + seconds
    while True:
        check()
        left = max(0, int((deadline - time.monotonic()) * 1000))
        result = wait(handle, min(250, left))
        if result == 0:
            return True
        if result != 258:  # WAIT_TIMEOUT
            raise ProjectBusy(
                "Could not confirm that the background Editor exited." + KEEP
            )
        if not left:
            return False


def request_normal_close(pid):
    """WM_CLOSE only to windows of the one confirmed, handle-pinned process."""
    sent = False

    @enum_cb
    def visit(hwnd, _):
        nonlocal sent
        owner = W.DWORD()
        if (
            window_pid(hwnd, ref(owner))
            and owner.value == pid
            and post(hwnd, 0x0010, 0, 0)
        ):
            sent = True
        return True

    enum_windows(visit, 0)
    return sent
