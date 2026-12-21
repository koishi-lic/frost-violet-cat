"""
Frost & Violet Cat — Ultra-Lightweight AGY Auto-Start / Auto-Stop Watcher
- Runs silently via pythonw.exe (no window, ~0% CPU via Win32 WaitForSingleObject).
- Watches purely for antigravity.exe using public Win32 Toolhelp & EnumWindows APIs.
- When AGY opens -> automatically launches violet_cat_pet.py --follow-agy once per AGY session.
- When AGY closes -> violet_cat_pet.py auto-exits cleanly, and watcher resets for the next launch.
- If you manually right-click Quit the pet while AGY is open, watcher respects your choice
  and will NOT respawn it until the next time you open AGY.
"""

import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time
from pathlib import Path

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32

TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
CREATE_NO_WINDOW = 0x08000000
WAIT_OBJECT_0 = 0x00000000

PET_MUTEX_NAME = "Local\\FrostVioletCatDesktopPetMutex"
WATCHER_MUTEX_NAME = "Local\\FrostVioletCatWatcherMutex"
WATCHER_STOP_EVENT = "Local\\FrostVioletCatWatcherStopEvent"
TARGET_EXE = "antigravity.exe"


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", wt.LONG),
        ("dwFlags", wt.DWORD),
        ("szExeFile", wt.WCHAR * 260),
    ]


def is_process_running(exe_name=TARGET_EXE):
    target = exe_name.lower()
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE or not snap:
        return False
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snap, ctypes.byref(pe)):
            return False
        while True:
            if pe.szExeFile.lower() == target:
                return True
            if not kernel32.Process32NextW(snap, ctypes.byref(pe)):
                break
        return False
    finally:
        kernel32.CloseHandle(snap)


def has_visible_window_for_exe(exe_name=TARGET_EXE):
    target = exe_name.lower()
    found = [False]

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def enum_cb(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        r = RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
            return True
        if (r.right - r.left) < 200 or (r.bottom - r.top) < 150:
            return True
        pid = wt.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return True
        hproc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not hproc:
            return True
        try:
            buf = ctypes.create_unicode_buffer(512)
            size = wt.DWORD(512)
            if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
                if os.path.basename(buf.value).lower() == target:
                    found[0] = True
                    return False
        finally:
            kernel32.CloseHandle(hproc)
        return True

    user32.EnumWindows(enum_cb, 0)
    return found[0]


def is_pet_running():
    h = kernel32.OpenMutexW(0x00100000, False, PET_MUTEX_NAME)  # SYNCHRONIZE
    if h:
        kernel32.CloseHandle(h)
        return True
    return False


def find_pythonw():
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        return str(exe)
    cand = exe.with_name("pythonw.exe")
    if cand.is_file():
        return str(cand)
    return "pythonw.exe"


def main():
    mtx = kernel32.CreateMutexW(None, False, WATCHER_MUTEX_NAME)
    if kernel32.GetLastError() == 183:  # Already running
        return

    stop_ev = kernel32.CreateEventW(None, True, False, WATCHER_STOP_EVENT)
    if stop_ev:
        kernel32.ResetEvent(stop_ev)

    pet_script = Path(__file__).resolve().parent / "violet_cat_pet.py"
    pythonw = find_pythonw()

    launched_for_session = False
    agy_gone_since = 0.0

    try:
        while True:
            agy_alive = is_process_running(TARGET_EXE)
            now = time.monotonic()

            if agy_alive:
                agy_gone_since = 0.0
                if not launched_for_session:
                    if is_pet_running():
                        launched_for_session = True
                    elif has_visible_window_for_exe(TARGET_EXE) and pet_script.is_file():
                        try:
                            subprocess.Popen(
                                [pythonw, str(pet_script), "--follow-agy"],
                                creationflags=CREATE_NO_WINDOW,
                                close_fds=True,
                            )
                            launched_for_session = True
                        except Exception:
                            pass
            else:
                if launched_for_session:
                    if agy_gone_since == 0.0:
                        agy_gone_since = now
                    elif now - agy_gone_since >= 3.0:
                        launched_for_session = False
                        agy_gone_since = 0.0

            # Kernel wait 1800ms (~0% CPU; wakes instantly if stop event is signaled)
            if stop_ev:
                res = kernel32.WaitForSingleObject(stop_ev, 1800)
                if res == WAIT_OBJECT_0:
                    break
            else:
                time.sleep(1.8)
    finally:
        if stop_ev:
            kernel32.CloseHandle(stop_ev)
        if mtx:
            kernel32.CloseHandle(mtx)


if __name__ == "__main__":
    main()
