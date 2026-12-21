"""
Frost & Violet Cat — Independent Interactive Pixel Desktop Pet for Windows (V2)
Zero client injection. Zero keylogging (only detects abstract typing/Enter/Backspace activity).

V2 Upgrades:
  - Dedicated cozy pixel Cat Bed window in the bottom-right gutter beside the chat box
    (follows AGY window automatically; drag the bed itself anytime to fine-tune its spot!).
  - Stable chat-box snow-ridge perch that never breaks when casually dragging the cat:
      * Drop ABOVE the chat box -> real gravity FREE_FALL onto the snow ridge & resume play!
      * Drop OUTSIDE the chat box -> ultra-fast motion-blur DASH_TO_BED with streaking
        afterimages straight into the cat bed, staying curled asleep until dragged back!
  - Native AGY auto-start & auto-stop lifecycle sync (pure Win32 process check + optional
    zero-CPU background watcher toggled right from the context menu).
"""

import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import random
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path

try:
    from PIL import Image, ImageTk
except ImportError:
    try:
        ctypes.windll.user32.MessageBoxW(
            0,
            "启动「雪霁紫猫」桌宠需要 Pillow 图片库。\n\n"
            "请先打开终端（PowerShell / CMD）运行：\n"
            "    pip install pillow\n\n"
            "安装完成后再重新双击启动即可～",
            "雪霁紫猫桌宠 — 缺少依赖",
            0x30,  # MB_ICONWARNING
        )
    except Exception:
        print("Missing dependency: please run `pip install pillow` first.", file=sys.stderr)
    sys.exit(1)

try:
    import winreg
except ImportError:
    winreg = None

import pet_sprites as sp

# =====================================================================
# Win32 Helpers (Standard public Windows APIs only — zero injection!)
# =====================================================================
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
gdi32 = ctypes.windll.gdi32
try:
    dwmapi = ctypes.windll.dwmapi
except Exception:
    dwmapi = None
DWMWA_CLOAKED = 14
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # Per-monitor DPI aware
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

# Explicit 64-bit safe GDI/User32 signatures (prevents HANDLE truncation on x64!)
user32.GetDC.argtypes = [wt.HWND]
user32.GetDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.ReleaseDC.restype = ctypes.c_int
gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.CreateCompatibleBitmap.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int]
gdi32.CreateCompatibleBitmap.restype = wt.HBITMAP
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.SelectObject.restype = wt.HGDIOBJ
gdi32.BitBlt.argtypes = [
    wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD,
]
gdi32.BitBlt.restype = wt.BOOL
gdi32.GetDIBits.argtypes = [
    wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT,
    ctypes.c_void_p, ctypes.c_void_p, wt.UINT,
]
gdi32.GetDIBits.restype = ctypes.c_int
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
gdi32.DeleteObject.restype = wt.BOOL
gdi32.DeleteDC.argtypes = [wt.HDC]
gdi32.DeleteDC.restype = wt.BOOL

# Multi-monitor & negative-coordinate safe Win32 windowing APIs (x64-safe!)
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.GetCursorPos.argtypes = [ctypes.c_void_p]
user32.GetCursorPos.restype = wt.BOOL
user32.SetWindowPos.argtypes = [
    wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT,
]
user32.SetWindowPos.restype = wt.BOOL
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.MonitorFromWindow.restype = wt.HMONITOR
user32.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]
user32.MonitorFromPoint.restype = wt.HMONITOR
user32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.c_void_p]
user32.GetMonitorInfoW.restype = wt.BOOL
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = wt.LONG

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
MONITOR_DEFAULTTONEAREST = 2
GW_HWNDPREV = 3
WS_EX_TOPMOST = 0x00000008
WS_EX_LAYERED = 0x00080000
HWND_TOP = ctypes.c_void_p(0)
HWND_TOPMOST = ctypes.c_void_p(-1)
HWND_NOTOPMOST = ctypes.c_void_p(-2)
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_NOZORDER = 0x0004
SWP_SHOWWINDOW = 0x0040

SRCCOPY = 0x00CC0020
BI_RGB = 0
DIB_RGB_COLORS = 0

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
GA_ROOT = 2
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
CREATE_NO_WINDOW = 0x08000000

PET_MUTEX_NAME = "Local\\FrostVioletCatDesktopPetMutex"
PET_RELOAD_EVENT = "Local\\FrostVioletCatPetReloadEvent"
WATCHER_MUTEX_NAME = "Local\\FrostVioletCatWatcherMutex"
WATCHER_STOP_EVENT = "Local\\FrostVioletCatWatcherStopEvent"
AUTORUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTORUN_VALUE_NAME = "FrostVioletCatWatcher"

VK_BACK = 0x08
VK_RETURN = 0x0D
VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12  # Alt
VK_ESCAPE = 0x1B
VK_SPACE = 0x20
VK_DELETE = 0x2E
VK_A = 0x41
VK_PROCESSKEY = 0xE5  # IME active composition key

# Keys counted as abstract text typing (letters, digits, space, OEM punctuation, IME)
TYPING_VKS = (
    [VK_SPACE, VK_PROCESSKEY]
    + list(range(0x30, 0x3A))  # 0-9
    + list(range(0x41, 0x5B))  # A-Z
    + list(range(0x60, 0x6A))  # Numpad 0-9
    + [0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE]
)
WATCHED_VKS = sorted(set(TYPING_VKS + [VK_RETURN, VK_BACK, VK_DELETE, VK_ESCAPE]))


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wt.DWORD),
    ]


def get_virtual_screen_rect():
    """Return full multi-monitor virtual desktop bounds (left, top, right, bottom)."""
    vl = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vt = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
    if vw > 0 and vh > 0:
        return (int(vl), int(vt), int(vl + vw), int(vt + vh))
    return (0, 0, 1920, 1080)


def get_monitor_info_for_window(hwnd):
    """Return (hmonitor, (left, top, right, bottom)) for the monitor containing hwnd."""
    if hwnd and user32.IsWindow(hwnd):
        hmon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        if hmon:
            mi = MONITORINFO()
            mi.cbSize = ctypes.sizeof(MONITORINFO)
            if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                r = mi.rcMonitor
                return hmon, (int(r.left), int(r.top), int(r.right), int(r.bottom))
    return None, get_virtual_screen_rect()


def get_cursor_pos_win32(fallback_x=0, fallback_y=0):
    """Exact Per-Monitor DPI virtual-desktop cursor position (supports negative secondary monitors!)."""
    pt = POINT()
    if user32.GetCursorPos(ctypes.byref(pt)):
        return int(pt.x), int(pt.y)
    return int(fallback_x), int(fallback_y)


def move_window_win32(hwnd, x, y, w, h, insert_after=None):
    """
    Native Win32 positioning — 100% safe for negative multi-monitor coordinates & mixed DPI.
    - insert_after=None: move/resize WITHOUT touching Z-order (zero flicker!).
    - insert_after=HWND_TOPMOST / HWND_TOP / other_hwnd: place atomically at that exact Z-layer.
    """
    if not hwnd:
        return False
    if insert_after is None:
        return bool(user32.SetWindowPos(hwnd, None, int(x), int(y), int(w), int(h), SWP_NOACTIVATE | SWP_NOZORDER))
    return bool(user32.SetWindowPos(hwnd, insert_after, int(x), int(y), int(w), int(h), SWP_NOACTIVATE))


def set_window_z_after(hwnd, insert_after):
    """Adjust Z-order ONLY (no move, no resize, no focus steal)."""
    if not hwnd:
        return False
    return bool(
        user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    )


def _is_real_occluding_window(hwnd):
    """
    True if hwnd is a real opaque/visible third-party window that can genuinely cover AGY.
    Skips minimized, invisible, DWM-cloaked UWP shells, click-through transparent overlays
    (e.g., screen dimmers/HUDs), taskbar shells, and tiny tooltips.
    """
    if not hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return False
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    # Skip click-through layered overlays (screen color filters, FPS counters, etc.)
    if (ex & WS_EX_TRANSPARENT) and (ex & WS_EX_LAYERED):
        return False
    # Ignore Windows 10/11 DWM-cloaked invisible background UWP/shell windows
    if dwmapi is not None:
        cloaked = wt.DWORD(0)
        if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) == 0:
            if cloaked.value != 0:
                return False
    r = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return False
    if (r.right - r.left) < 48 or (r.bottom - r.top) < 40:
        return False
    cls_buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, cls_buf, 64)
    if cls_buf.value in (
        "Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
        "Windows.UI.Core.CoreWindow", "NotifyIconOverflowWindow",
    ):
        return False
    return (r.left, r.top, r.right, r.bottom)


def find_occluding_window_above(anchor_hwnd, target_rect, ignore_hwnds):
    """
    Walk upward (GW_HWNDPREV) from anchor_hwnd to check whether ANY real visible third-party
    window sitting above AGY overlaps target_rect=(x1, y1, x2, y2).
    Returns the covering HWND (or None if target_rect on AGY is unobstructed!).
    Note: Works seamlessly on multi-monitor setups — a browser on monitor 2 won't occlude AGY on monitor 1!
    """
    tx1, ty1, tx2, ty2 = target_rect
    cur = user32.GetWindow(anchor_hwnd, GW_HWNDPREV)
    steps = 0
    while cur and steps < 500:
        steps += 1
        if cur not in ignore_hwnds:
            wrect = _is_real_occluding_window(cur)
            if wrect:
                wl, wt_, wr, wb = wrect
                # Slight 4px inset ignores invisible DWM drop-shadow borders around Windows 10/11 windows
                ix1 = max(tx1 + 2, wl + 6)
                iy1 = max(ty1 + 2, wt_ + 4)
                ix2 = min(tx2 - 2, wr - 6)
                iy2 = min(ty2 - 2, wb - 6)
                if ix2 > ix1 and iy2 > iy1:
                    return cur
        cur = user32.GetWindow(cur, GW_HWNDPREV)
    return None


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


def is_process_running(exe_name="antigravity.exe"):
    """Fast zero-subprocess Win32 process existence check."""
    if not exe_name:
        return False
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


def set_toolwindow_style(tk_win, click_through=False):
    """Hide window from taskbar & Alt-Tab; optionally enable mouse click-through."""
    tk_win.update_idletasks()
    hwnd = user32.GetParent(tk_win.winfo_id()) or tk_win.winfo_id()
    try:
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ex = (ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
        if click_through:
            ex |= WS_EX_TRANSPARENT
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex)
    except Exception:
        pass
    return hwnd


def get_window_rect(hwnd):
    if not hwnd or not user32.IsWindow(hwnd):
        return None
    if user32.IsIconic(hwnd) or not user32.IsWindowVisible(hwnd):
        return None
    r = RECT()
    if user32.GetWindowRect(hwnd, ctypes.byref(r)):
        if r.right - r.left > 100 and r.bottom - r.top > 100:
            return (r.left, r.top, r.right, r.bottom)
    return None


def get_window_title(hwnd):
    if not hwnd:
        return ""
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_window_exe(hwnd):
    if not hwnd:
        return ""
    pid = wt.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return ""
    hproc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not hproc:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(512)
        size = wt.DWORD(512)
        if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value).lower()
    finally:
        kernel32.CloseHandle(hproc)
    return ""


def find_target_window(exe_hint="", title_hint="antigravity"):
    matches = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def enum_cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd) and not user32.IsIconic(hwnd):
            rect = get_window_rect(hwnd)
            if not rect:
                return True
            exe = get_window_exe(hwnd)
            title = get_window_title(hwnd)
            score = 0
            if exe_hint and exe == exe_hint.lower():
                score += 10
            if "antigravity" in exe:
                score += 8
            if title_hint and title_hint.lower() in title.lower():
                score += 5
            if "antigravity" in title.lower():
                score += 4
            if score > 0:
                matches.append((score, hwnd, title, exe, rect))
        return True

    user32.EnumWindows(enum_cb, 0)
    if matches:
        matches.sort(key=lambda x: x[0], reverse=True)
        _, hwnd, title, exe, rect = matches[0]
        return hwnd, title, exe, rect
    return None, "", "", None


def window_under_point(x, y, exclude_hwnds=()):
    pt = POINT(int(x), int(y))
    hwnd = user32.WindowFromPoint(pt)
    if not hwnd:
        return None, ""
    root = user32.GetAncestor(hwnd, GA_ROOT) or hwnd
    if root in exclude_hwnds:
        return None, ""
    title = get_window_title(root)
    cls_buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(root, cls_buf, 64)
    cls = cls_buf.value
    if cls in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"):
        return None, ""
    return root, title


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wt.DWORD * 3),
    ]


def capture_screen_bgr24(x, y, w, h):
    """Zero-leak, x64-safe Win32 GDI screen strip capture -> (bytes, w, h, stride) or None."""
    w, h = int(w), int(h)
    if w <= 0 or h <= 0:
        return None
    hdc_screen = user32.GetDC(None)
    if not hdc_screen:
        return None
    hdc_mem = None
    hbmp = None
    old_obj = None
    try:
        hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
        if not hdc_mem:
            return None
        hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
        if not hbmp:
            return None
        old_obj = gdi32.SelectObject(hdc_mem, hbmp)
        if not gdi32.BitBlt(hdc_mem, 0, 0, w, h, hdc_screen, int(x), int(y), SRCCOPY):
            return None

        stride = (w * 3 + 3) & ~3
        buf = (ctypes.c_ubyte * (stride * h))()
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = w
        bmi.bmiHeader.biHeight = -h  # Top-down DIB!
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 24
        bmi.bmiHeader.biCompression = BI_RGB
        bmi.bmiHeader.biSizeImage = stride * h

        lines = gdi32.GetDIBits(hdc_mem, hbmp, 0, h, ctypes.byref(buf), ctypes.byref(bmi), DIB_RGB_COLORS)
        if lines <= 0:
            return None
        return bytes(buf), w, h, stride
    except Exception:
        return None
    finally:
        if hdc_mem and old_obj:
            gdi32.SelectObject(hdc_mem, old_obj)
        if hbmp:
            gdi32.DeleteObject(hbmp)
        if hdc_mem:
            gdi32.DeleteDC(hdc_mem)
        if hdc_screen:
            user32.ReleaseDC(None, hdc_screen)


def _scan_row_snow_bgr(buf, base, w, step_x, max_gap, excl_rects_x=()):
    """
    Scan one BGR24 row for solid ice-blue snow segments:
      1) Ignore pixels inside excluded X spans (e.g., our own ice-blue Cat Bed window!).
      2) Collect strictly contiguous solid ice-blue segments (0-gap inside each segment!).
      3) Discard small specks/clusters < 36px wide (kills falling snow particles, icons, cat collar/eyes!).
      4) Bridge ONLY real solid snow segments separated by <= max_gap (bridges cat body occlusion).
    """
    micro_gap = step_x
    min_seg_w = 36
    segs = []
    cur_l = -1
    cur_r = -1
    cur_cnt = 0
    last_x = -999

    for x in range(0, w, step_x):
        if excl_rects_x:
            skip = False
            for ex1, ex2 in excl_rects_x:
                if ex1 <= x <= ex2:
                    skip = True
                    break
            if skip:
                continue
        off = base + x * 3
        b = buf[off]
        g = buf[off + 1]
        r = buf[off + 2]
        # Ice-blue seasonal snow ridge signature: B > G > R (rejects violet cat fur where R > G!)
        if b >= 135 and g >= 115 and r <= 228 and (b - r) >= 18 and (b - g) >= 5 and (g - r) >= 5:
            if cur_l < 0:
                cur_l = cur_r = x
                cur_cnt = 1
                last_x = x
            elif x - last_x <= micro_gap:
                cur_r = x
                cur_cnt += 1
                last_x = x
            else:
                if (cur_r - cur_l) >= min_seg_w:
                    segs.append((cur_l, cur_r, cur_cnt))
                cur_l = cur_r = x
                cur_cnt = 1
                last_x = x
    if cur_l >= 0 and (cur_r - cur_l) >= min_seg_w:
        segs.append((cur_l, cur_r, cur_cnt))

    if not segs:
        return -1, -1, 0

    # Merge only real solid snow segments separated by <= max_gap (e.g. cat body in the middle)
    best_l, best_r, best_cnt = segs[0]
    m_l, m_r, m_cnt = segs[0]
    for sl, sr, sc in segs[1:]:
        if sl - m_r <= max_gap:
            m_r = sr
            m_cnt += sc
        else:
            if m_cnt > best_cnt:
                best_l, best_r, best_cnt = m_l, m_r, m_cnt
            m_l, m_r, m_cnt = sl, sr, sc
    if m_cnt > best_cnt:
        best_l, best_r, best_cnt = m_l, m_r, m_cnt
    return best_l, best_r, best_cnt


def detect_chatbox_bgr24(buf, w, h, stride, excl_boxes=()):
    """
    Two-stage ~3ms rock-solid visual detector for AGY's chat composer snow ridge, exact bounds,
    and optional side-panel vertical divider (zero injection, immune to snowflakes & cat bed!).
    - excl_boxes: optional iterable of (x1, y1, x2, y2) in local strip coords to ignore (e.g. cat bed).
    Returns dict {left, top, right, bottom, right_divider} in local strip coords, or None.
    """
    if w < 260 or h < 60:
        return None

    def _row_excls(y):
        if not excl_boxes:
            return ()
        return tuple((x1, x2) for (x1, y1, x2, y2) in excl_boxes if y1 <= y <= y2)

    # Stage 1: Fast coarse scan (step_y=2, step_x=4)
    coarse_hits = []
    max_gap = 86  # Bridges cat body standing on snow ridge (only between >=14px solid segments!)
    for y in range(0, h - 28, 2):
        bl, br, cnt = _scan_row_snow_bgr(buf, y * stride, w, step_x=4, max_gap=max_gap, excl_rects_x=_row_excls(y))
        span = br - bl
        if span >= 200 and cnt * 4 >= span * 0.50:
            coarse_hits.append((y, bl, br, cnt, span))

    if not coarse_hits:
        return None

    bands = []
    cur = [coarse_hits[0]]
    for item in coarse_hits[1:]:
        if item[0] - cur[-1][0] <= 4:
            cur.append(item)
        else:
            bands.append(cur)
            cur = [item]
    bands.append(cur)

    best_res = None
    best_score = -1.0

    # Stage 2: Fine 1px-Y / 2px-X scan only inside candidate snow bands
    for band in bands:
        y0 = max(0, band[0][0] - 2)
        y1 = min(h - 22, band[-1][0] + 3)
        fine_rows = []
        for y in range(y0, y1 + 1):
            bl, br, cnt = _scan_row_snow_bgr(buf, y * stride, w, step_x=2, max_gap=max_gap, excl_rects_x=_row_excls(y))
            span = br - bl
            if span >= 210 and cnt * 2 >= span * 0.52:
                fine_rows.append((y, bl, br, cnt, span))
        if len(fine_rows) < 3:
            continue

        top_y = fine_rows[0][0]
        bot_y = fine_rows[-1][0]
        # Use MEDIAN of lower solid core rows (immune to single-row snow/sparkle edge outliers!)
        core_rows = fine_rows[1:] if len(fine_rows) >= 4 else fine_rows
        lefts = sorted(it[1] for it in core_rows)
        rights = sorted(it[2] for it in core_rows)
        box_l = lefts[len(lefts) // 2]
        box_r = rights[len(rights) // 2]
        box_w = box_r - box_l
        if box_w < 210:
            continue

        # Verify composer card interior below snow is uniform neutral card background
        check_y = min(h - 4, bot_y + 18)
        c_base = check_y * stride
        sample_xs = range(box_l + 30, box_r - 30, 14)
        if not sample_xs:
            continue
        samples = []
        non_blue = 0
        for sx in sample_xs:
            o = c_base + sx * 3
            b, g, r = buf[o], buf[o + 1], buf[o + 2]
            samples.append((r, g, b))
            if abs(b - r) <= 24:
                non_blue += 1
        if non_blue < len(samples) * 0.68:
            continue

        med_r = sorted(s[0] for s in samples)[len(samples) // 2]
        med_g = sorted(s[1] for s in samples)[len(samples) // 2]
        med_b = sorted(s[2] for s in samples)[len(samples) // 2]

        # Estimate composer bottom edge
        probe_xs = [int(box_l + box_w * f) for f in (0.25, 0.45, 0.65, 0.80)]
        bottom_ys = []
        for px_i in probe_xs:
            last_in = bot_y + 42
            for sy in range(bot_y + 20, h, 2):
                o = sy * stride + px_i * 3
                if abs(buf[o + 2] - med_r) + abs(buf[o + 1] - med_g) + abs(buf[o] - med_b) <= 36:
                    last_in = sy
            bottom_ys.append(last_in)
        box_bot = sorted(bottom_ys)[len(bottom_ys) // 2] + 3

        # Detect optional vertical pane divider to the right of chatbox (e.g., AGY side panel!)
        right_divider = None
        if box_r + 20 < w - 10:
            bg_x = min(w - 2, box_r + 16)
            bg_y = min(h - 4, bot_y + 40)
            bo = bg_y * stride + bg_x * 3
            bg_b, bg_g, bg_r = buf[bo], buf[bo + 1], buf[bo + 2]
            check_ys = range(max(2, top_y - 25), min(h - 2, box_bot - 4), 8)
            if len(check_ys) >= 8:
                for dx in range(box_r + 18, w - 6):
                    hits = 0
                    for cy in check_ys:
                        o = cy * stride + dx * 3
                        b, g, r = buf[o], buf[o + 1], buf[o + 2]
                        diff = (bg_r - r) + (bg_g - g) + (bg_b - b)
                        if diff >= 45 and abs(r - g) <= 18 and abs(g - b) <= 18:
                            hits += 1
                    if hits >= len(check_ys) * 0.72:
                        right_divider = dx
                        break

        score = box_w + len(fine_rows) * 40 + top_y * 0.4
        if score > best_score:
            best_score = score
            best_res = {
                "left": box_l,
                "top": top_y + 2,
                "right": box_r,
                "bottom": box_bot,
                "right_divider": right_divider,
            }
    return best_res


def key_down(vk):
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


# =====================================================================
# Auto-Start / Auto-Stop Registry & Watcher Helpers
# =====================================================================
def _find_pythonw():
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        return str(exe)
    cand = exe.with_name("pythonw.exe")
    if cand.is_file():
        return str(cand)
    return "pythonw.exe"


def is_auto_sync_enabled():
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTORUN_REG_PATH, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, AUTORUN_VALUE_NAME)
            return bool(val and "agy_pet_watcher" in val.lower())
    except OSError:
        return False


def is_watcher_running():
    h = kernel32.OpenMutexW(0x00100000, False, WATCHER_MUTEX_NAME)  # SYNCHRONIZE
    if h:
        kernel32.CloseHandle(h)
        return True
    return False


def set_auto_sync_enabled(enable: bool):
    """Enable or disable silent HKCU logon watcher that auto-starts/stops the pet with AGY."""
    if winreg is None:
        return False
    watcher_script = Path(__file__).resolve().parent / "agy_pet_watcher.pyw"
    try:
        if enable:
            pythonw = _find_pythonw()
            cmd = f'"{pythonw}" "{watcher_script}"'
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, AUTORUN_REG_PATH) as k:
                winreg.SetValueEx(k, AUTORUN_VALUE_NAME, 0, winreg.REG_SZ, cmd)
            # Clear stale stop event and start watcher if not already active
            ev = kernel32.CreateEventW(None, True, False, WATCHER_STOP_EVENT)
            if ev:
                kernel32.ResetEvent(ev)
                kernel32.CloseHandle(ev)
            if watcher_script.is_file() and not is_watcher_running():
                subprocess.Popen(
                    [pythonw, str(watcher_script)],
                    creationflags=CREATE_NO_WINDOW,
                    close_fds=True,
                )
        else:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTORUN_REG_PATH, 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, AUTORUN_VALUE_NAME)
            except OSError:
                pass
            # Signal running watcher to exit cleanly
            ev = kernel32.OpenEventW(0x0002, False, WATCHER_STOP_EVENT)  # EVENT_MODIFY_STATE
            if ev:
                kernel32.SetEvent(ev)
                kernel32.CloseHandle(ev)
        return True
    except Exception:
        return False


# =====================================================================
# Crisp Pixel Renderer, Motion-Blur Dash & Particle Engine
# =====================================================================
CHROMA_RGB = (1, 2, 3)
CHROMA_HEX = "#010203"

# Main Cat pixel canvas (60x60 gives generous room for motion-blur streaks without clipping!)
GRID_W = 60
GRID_H = 60
CAT_OX = 10
CAT_OY = 16
FOOT_X = CAT_OX + 19  # 29
FOOT_Y = CAT_OY + 41  # 57

# Cat Bed pixel canvas (40x22)
BED_GRID_W = sp.BED_W
BED_GRID_H = sp.BED_H
BED_ANCHOR_X = sp.BED_CENTER_X    # 19
BED_ANCHOR_Y = sp.BED_CUSHION_Y   # 16


class Particle:
    def __init__(self, kind, gx, gy, vx, vy, life):
        self.kind = kind  # "Z", "HEART", "Q"
        self.gx = gx
        self.gy = gy
        self.vx = vx
        self.vy = vy
        self.age = 0.0
        self.life = life

    def update(self, dt):
        self.age += dt
        self.gx += self.vx * dt
        self.gy += self.vy * dt
        return self.age < self.life


class SpriteRenderer:
    def __init__(self, mode="light", scale=1.5):
        self.mode = mode
        self.scale = scale
        self.cache = {}
        self.tk_cache = {}
        self.bed_tk_cache = {}
        self._update_size()

    def _update_size(self):
        self.win_w = int(round(GRID_W * self.scale))
        self.win_h = int(round(GRID_H * self.scale))
        self.foot_px_x = int(round(FOOT_X * self.scale))
        self.foot_px_y = int(round(FOOT_Y * self.scale))

        self.bed_win_w = int(round(BED_GRID_W * self.scale))
        self.bed_win_h = int(round(BED_GRID_H * self.scale))
        self.bed_anchor_px_x = int(round(BED_ANCHOR_X * self.scale))
        self.bed_anchor_px_y = int(round(BED_ANCHOR_Y * self.scale))

    def configure(self, mode=None, scale=None):
        changed = False
        if mode and mode != self.mode:
            self.mode = mode
            changed = True
        if scale and abs(scale - self.scale) > 1e-4:
            self.scale = scale
            changed = True
        if changed:
            self.cache.clear()
            self.tk_cache.clear()
            self.bed_tk_cache.clear()
            self._update_size()

    def _stamp_cat_grid(self, px, grid, pal, ox, oy, flip_x=False, color_override=None, dither_mod=1, dither_rem=0):
        for y, row in enumerate(grid):
            gy = oy + y
            if gy < 0 or gy >= GRID_H:
                continue
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                if dither_mod > 1 and ((x + y) % dither_mod != dither_rem):
                    continue
                gx = ox + ((sp.W - 1 - x) if flip_x else x)
                if 0 <= gx < GRID_W:
                    if color_override is not None:
                        px[gx, gy] = color_override
                    else:
                        r, g, b, _ = pal[ch]
                        px[gx, gy] = (r, g, b)

    def _build_base(self, layers, flip_x=False):
        pal = sp.PALETTES[self.mode]
        img = Image.new("RGB", (GRID_W, GRID_H), CHROMA_RGB)
        px = img.load()
        for grid in layers:
            self._stamp_cat_grid(px, grid, pal, CAT_OX, CAT_OY, flip_x=flip_x)
        return img

    def render(self, key, layers, flip_x=False, particles=None):
        cache_key = (self.mode, key, flip_x)
        base = self.cache.get(cache_key)
        if base is None:
            base = self._build_base(layers, flip_x=flip_x)
            self.cache[cache_key] = base

        if not particles:
            tk_img = self.tk_cache.get(cache_key)
            if tk_img is None:
                scaled = base.resize((self.win_w, self.win_h), Image.NEAREST)
                tk_img = ImageTk.PhotoImage(scaled)
                self.tk_cache[cache_key] = tk_img
            return tk_img

        pal = sp.PALETTES[self.mode]
        frame = base.copy()
        px = frame.load()
        for pt in particles:
            ratio = pt.age / pt.life
            if ratio > 0.82 and int(pt.age * 16) % 2 == 0:
                continue
            if pt.kind == "Z":
                pgrid = sp.PARTICLE_Z
            elif pt.kind == "HEART":
                pgrid = sp.PARTICLE_HEART
            else:
                pgrid = sp.PARTICLE_QUESTION
            bx, by = int(round(pt.gx)), int(round(pt.gy))
            for dy, row in enumerate(pgrid):
                for dx, ch in enumerate(row):
                    if ch == ".":
                        continue
                    xx, yy = bx + dx, by + dy
                    if 0 <= xx < GRID_W and 0 <= yy < GRID_H:
                        r, g, b, _ = pal[ch]
                        px[xx, yy] = (r, g, b)
        scaled = frame.resize((self.win_w, self.win_h), Image.NEAREST)
        return ImageTk.PhotoImage(scaled)

    def render_dash_main(self, flip_x, ux, uy, phase=0):
        """Crisp high-speed streaking dash cat with layered motion-blur smears & wind lines."""
        pal = sp.PALETTES[self.mode]
        img = Image.new("RGB", (GRID_W, GRID_H), CHROMA_RGB)
        px = img.load()

        # Layer 1: far trailing lavender smear (-8px along -velocity)
        self._stamp_cat_grid(
            px, sp.DASH_RIGHT, pal,
            int(round(CAT_OX - ux * 8.5)), int(round(CAT_OY - uy * 8.5)),
            flip_x=flip_x, color_override=pal['E'][:3], dither_mod=2, dither_rem=(phase % 2),
        )
        # Layer 2: mid trailing violet smear (-4px along -velocity)
        self._stamp_cat_grid(
            px, sp.DASH_RIGHT, pal,
            int(round(CAT_OX - ux * 4.2)), int(round(CAT_OY - uy * 4.2)),
            flip_x=flip_x, color_override=pal['H'][:3], dither_mod=2, dither_rem=((phase + 1) % 2),
        )

        # Layer 3: sharp frost-blue / white / lilac speed lines behind the cat
        line_specs = [
            (-7, 17, 'L'),
            (-3, 22, 'W'),
            (1, 20, 'E'),
            (5, 16, 'R'),
            (8, 12, 'H'),
        ]
        for idx, (off_n, length, col_k) in enumerate(line_specs):
            jitter = ((phase + idx) % 3) - 1
            cx = (CAT_OX + 20) - ux * (4 + jitter) + (-uy) * off_n
            cy = (CAT_OY + 29) - uy * (4 + jitter) + (ux) * off_n
            col = pal[col_k][:3]
            for s in range(length):
                gx = int(round(cx - ux * s))
                gy = int(round(cy - uy * s))
                if 0 <= gx < GRID_W and 0 <= gy < GRID_H:
                    if s < length - 4 or s % 2 == 0:
                        px[gx, gy] = col

        # Layer 4: crisp forward dashing cat silhouette on top
        self._stamp_cat_grid(px, sp.DASH_RIGHT, pal, CAT_OX, CAT_OY, flip_x=flip_x)
        scaled = img.resize((self.win_w, self.win_h), Image.NEAREST)
        return ImageTk.PhotoImage(scaled)

    def render_dash_ghost(self, flip_x, ux, uy, level=1):
        """Translucent-feel pixel-dithered afterimage streak for trailing ghost windows."""
        pal = sp.PALETTES[self.mode]
        img = Image.new("RGB", (GRID_W, GRID_H), CHROMA_RGB)
        px = img.load()
        col_main = pal['H'][:3] if level == 1 else pal['E'][:3]
        col_streak = pal['R'][:3] if level == 1 else pal['L'][:3]
        dither_m = 2 if level == 1 else 3

        # Dithered silhouette smear
        self._stamp_cat_grid(
            px, sp.DASH_RIGHT, pal, CAT_OX, CAT_OY,
            flip_x=flip_x, color_override=col_main, dither_mod=dither_m, dither_rem=0,
        )
        # Elongated streak behind ghost
        for off_n, length in [(-4, 14), (0, 18), (4, 13)]:
            cx = (CAT_OX + 18) + (-uy) * off_n
            cy = (CAT_OY + 29) + (ux) * off_n
            for s in range(length):
                gx = int(round(cx - ux * s))
                gy = int(round(cy - uy * s))
                if 0 <= gx < GRID_W and 0 <= gy < GRID_H and s % (1 if level == 1 else 2) == 0:
                    px[gx, gy] = col_streak

        scaled = img.resize((self.win_w, self.win_h), Image.NEAREST)
        return ImageTk.PhotoImage(scaled)

    def render_bed(self, squished=False):
        cache_key = (self.mode, "bed_squish" if squished else "bed_normal")
        tk_img = self.bed_tk_cache.get(cache_key)
        if tk_img is not None:
            return tk_img
        pal = sp.PALETTES[self.mode]
        grid = sp.CAT_BED_SQUISH if squished else sp.CAT_BED
        img = Image.new("RGB", (BED_GRID_W, BED_GRID_H), CHROMA_RGB)
        px = img.load()
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch == ".":
                    continue
                r, g, b, _ = pal[ch]
                px[x, y] = (r, g, b)
        scaled = img.resize((self.bed_win_w, self.bed_win_h), Image.NEAREST)
        tk_img = ImageTk.PhotoImage(scaled)
        self.bed_tk_cache[cache_key] = tk_img
        return tk_img


# =====================================================================
# Main Independent Violet Cat Desktop Pet
# =====================================================================
CONFIG_PATH = Path(__file__).resolve().parent / "pet_config.json"

DEFAULT_CONFIG = {
    "mode": "light",
    "scale": 1.5,
    "patrol_width": 0,          # 0 = auto-fit exact detected chatbox snow-ridge width!
    "typing_react": True,
    "follow_window": True,
    "auto_detect_chatbox": True,
    "auto_exit_with_agy": True,
    "anchor_exe": "antigravity.exe",
    "anchor_title_hint": "Antigravity",
    "anchor_rel_cx": 0.0,       # fallback horizontal offset from host window center
    "anchor_rel_bottom": 119.0, # fallback vertical offset up from host window bottom
    "detected_box_width": 740.0,
    "bed_from_box_right": 66.0,   # cat bed center X offset right from chatbox right edge
    "bed_from_box_bottom": -20.0, # cat bed cushion Y offset relative to chatbox bottom edge
    "nap_dx": 204.0,            # legacy fallback offset when visual box is unavailable
    "nap_dy": 74.0,
    "screen_perch_x": None,
    "screen_perch_y": None,
}


class VioletCatPet:
    def __init__(self, follow_agy_launch=False, reload_event_handle=None):
        self.follow_agy_launch = follow_agy_launch
        self.reload_event_handle = reload_event_handle
        self.cfg = self._load_config()

        # 1. Main Cat Window (Z-order binds directly above AGY when following AGY; topmost only if unbound)
        self.root = tk.Tk()
        self.root.title("雪霁紫猫桌宠")
        self.root.overrideredirect(True)
        self.root.wm_attributes("-topmost", False)
        self.root.wm_attributes("-transparentcolor", CHROMA_HEX)
        self.root.configure(bg=CHROMA_HEX)

        self.renderer = SpriteRenderer(mode=self.cfg["mode"], scale=self.cfg["scale"])
        self.label = tk.Label(self.root, bg=CHROMA_HEX, bd=0, highlightthickness=0)
        self.label.pack()
        self.hwnd = set_toolwindow_style(self.root, click_through=False)

        # 2. Dedicated Cozy Cat Bed Window (sits atomically directly below the cat!)
        self.bed_win = tk.Toplevel(self.root)
        self.bed_win.title("雪霁紫猫猫窝")
        self.bed_win.overrideredirect(True)
        self.bed_win.wm_attributes("-topmost", False)
        self.bed_win.wm_attributes("-transparentcolor", CHROMA_HEX)
        self.bed_win.configure(bg=CHROMA_HEX)
        self.bed_label = tk.Label(self.bed_win, bg=CHROMA_HEX, bd=0, highlightthickness=0)
        self.bed_label.pack()
        self.bed_hwnd = set_toolwindow_style(self.bed_win, click_through=False)

        # 3. Two Ultra-Light Click-Through Motion-Blur Ghost Trail Windows (hidden except during dash)
        self.ghost_wins = []
        self.ghost_labels = []
        self.ghost_hwnds = []
        self.ghost_imgs = [None, None]
        self.ghosts_visible = False
        for i in range(2):
            gw = tk.Toplevel(self.root)
            gw.overrideredirect(True)
            gw.wm_attributes("-topmost", False)
            gw.wm_attributes("-transparentcolor", CHROMA_HEX)
            gw.configure(bg=CHROMA_HEX)
            gl = tk.Label(gw, bg=CHROMA_HEX, bd=0, highlightthickness=0)
            gl.pack()
            gh = set_toolwindow_style(gw, click_through=True)
            gw.withdraw()
            self.ghost_wins.append(gw)
            self.ghost_labels.append(gl)
            self.ghost_hwnds.append(gh)

        # Anchor & live detected chat-box bounds (left, top, right, bottom, right_divider)
        self.anchor_hwnd = None
        self.anchor_rect = None
        self.anchor_monitor = None
        self.detected_box = None
        self._pending_box = None       # 2-frame debounce candidate so transient noise NEVER causes jitter!
        self._force_rescan_until = 0.0 # Fast single-frame relock right after monitor switch or window resize!
        self._last_rect_change_at = 0.0
        self.last_visual_poll = 0.0
        self.last_z_poll = 0.0
        self._cat_z_state = None       # ("TOP", None) or ("OCC", occluder_hwnd)
        self._bed_z_state = None       # ("TOP", None) or ("OCC", occluder_hwnd)
        self.hidden_for_minimize = False
        self._init_position()

        # Cat physics & state machine
        self.cat_x = float(self.perch_x)
        self.cat_y = float(self.perch_y)
        self.facing_right = False

        self.state = "SIT"
        self.state_timer = 0.0
        self.state_duration = random.uniform(2.5, 4.5)
        self.last_action = "SIT"

        # Walk parameters
        self.walk_start_x = self.cat_x
        self.walk_target_x = self.cat_x
        self.walk_speed = 44.0
        self.walk_dist = 0.0
        self.walk_elapsed = 0.0
        self.walk_total_time = 1.0
        self.walk_anim_phase = 0.0

        # Jump physics parameters
        self.jump_phase = "CROUCH"  # CROUCH -> AIR -> LAND
        self.jump_sx = self.cat_x
        self.jump_sy = self.cat_y
        self.jump_tx = self.cat_x
        self.jump_ty = self.cat_y
        self.jump_air_dur = 0.58
        self.jump_arc_h = 46.0
        self.jump_elapsed = 0.0

        # Gravity Free-Fall parameters (dropped above chat box)
        self.fall_vy = 0.0
        self.fall_gravity = 2150.0
        self.fall_target_x = self.cat_x
        self.fall_height = 0.0

        # Ultra-Fast Motion-Blur Dash parameters (dropped outside chat box -> zip into bed!)
        self.dash_sx = self.cat_x
        self.dash_sy = self.cat_y
        self.dash_tx = self.cat_x
        self.dash_ty = self.cat_y
        self.dash_ux = 1.0
        self.dash_uy = 0.0
        self.dash_elapsed = 0.0
        self.dash_dur = 0.20
        self.dash_frame_idx = 0
        self.dash_trail = []  # recent (x, y) positions for ghost windows

        # Bed bounce & lock state
        self.bed_squish_until = 0.0
        self.stay_in_bed_locked = False  # True when dropped outside chat box -> stays asleep until dragged back!

        # Stretch / Groom / Sleep / Petted sub-state
        self.sleep_from_typing = False
        self.sleep_self_dur = 0.0
        self.pet_happy_until = 0.0

        # Layered Sit micro-animations (independent randomized timers!)
        now = time.perf_counter()
        self.blink_stage = "OPEN"
        self.next_blink_at = now + random.uniform(2.0, 5.0)
        self.blink_step_at = 0.0

        self.ear_twitched = False
        self.ear_pulses = 0
        self.next_ear_at = now + random.uniform(3.5, 8.0)
        self.ear_step_at = 0.0

        self.tail_idx = 1  # 0=left, 1=mid, 2=right
        self.tail_dir = 1
        self.next_tail_at = now + random.uniform(0.45, 0.95)

        self.glance_dir = 0  # -1 left, 0 center, +1 right
        self.glance_until = 0.0
        self.next_glance_at = now + random.uniform(4.5, 10.0)

        # Particles
        self.particles = []
        self.next_zzz_at = now + 1.2

        # Cat Drag interaction state
        self.mouse_down = False
        self.dragging = False
        self.drag_press_screen = (0, 0)
        self.drag_offset = (0, 0)
        self.drag_vel_x = 0.0
        self.drag_last_x = 0.0
        self.drag_anim_phase = 0.0
        self.last_click_time = 0.0
        self.calibrate_perch_armed = False  # Only mutates perch baseline when explicitly armed!

        # Bed Drag interaction state
        self.bed_mouse_down = False
        self.bed_dragging = False
        self.bed_drag_press = (0, 0)
        self.bed_drag_offset = (0, 0)

        # Abstract keyboard activity monitor (NO keylogging — only edge counts!)
        self.prev_keys = {vk: False for vk in WATCHED_VKS}
        self.approx_chars = 0
        self.typing_active = False
        self.last_type_time = 0.0
        self.select_all_time = 0.0
        self.pending_return_at = 0.0
        self.last_win_poll = 0.0

        # AGY lifecycle watcher (auto-exit when AGY closes!)
        self.last_proc_poll = 0.0
        self.last_reload_poll = 0.0
        self.agy_ever_seen = bool(
            self.follow_agy_launch or is_process_running(self.cfg.get("anchor_exe") or "antigravity.exe")
        )
        self.agy_missing_since = 0.0

        # Bind mouse events on Cat
        self.label.bind("<ButtonPress-1>", self._on_left_down)
        self.label.bind("<B1-Motion>", self._on_left_drag)
        self.label.bind("<ButtonRelease-1>", self._on_left_up)
        self.label.bind("<ButtonPress-3>", self._on_right_click)

        # Bind mouse events on Cat Bed (drag bed directly to reposition it anywhere!)
        self.bed_label.bind("<ButtonPress-1>", self._on_bed_left_down)
        self.bed_label.bind("<B1-Motion>", self._on_bed_left_drag)
        self.bed_label.bind("<ButtonRelease-1>", self._on_bed_left_up)
        self.bed_label.bind("<ButtonPress-3>", self._on_right_click)

        # Keep references to active Tk PhotoImages & last native Win32 geometries (zero flicker!)
        self._current_tk_img = None
        self._current_bed_img = None
        self._last_bed_squished = None
        self._last_cat_geom = None
        self._last_bed_geom = None
        self._last_tick = time.perf_counter()

        self._build_menu()
        self._apply_layer_mode()
        self._render_bed_frame(now, force=True)
        self._render_current_frame()
        self._apply_window_geometry(force=True)
        self._apply_bed_geometry(force=True)
        self._sync_z_order(now, force=True)
        self._tick()

    # -----------------------------------------------------------------
    # Config & Window Anchor Management
    # -----------------------------------------------------------------
    def _load_config(self):
        cfg = dict(DEFAULT_CONFIG)
        try:
            if CONFIG_PATH.is_file():
                saved = json.loads(CONFIG_PATH.read_text("utf-8"))
                cfg.update(saved)
                # One-time migration from pre-visual-lock configs: switch old fixed 340px patrol to auto-fit!
                if "auto_detect_chatbox" not in saved and saved.get("patrol_width") == 340:
                    cfg["patrol_width"] = 0
        except Exception:
            pass
        return cfg

    def _save_config(self):
        try:
            CONFIG_PATH.write_text(
                json.dumps(self.cfg, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except Exception:
            pass

    def _get_active_screen_bounds(self):
        """Return multi-monitor safe bounds (left, top, right, bottom) for the active display."""
        if self.anchor_hwnd and self.cfg.get("follow_window", True):
            _, mon_rect = get_monitor_info_for_window(self.anchor_hwnd)
            if mon_rect:
                return mon_rect
        return get_virtual_screen_rect()

    def _init_position(self):
        vl, vt, vr, vb = get_virtual_screen_rect()

        if self.cfg["follow_window"]:
            hwnd, title, exe, rect = find_target_window(
                exe_hint=self.cfg.get("anchor_exe", ""),
                title_hint=self.cfg.get("anchor_title_hint", "Antigravity"),
            )
            if hwnd and rect:
                self.anchor_hwnd = hwnd
                self.anchor_rect = rect
                self.anchor_monitor, _ = get_monitor_info_for_window(hwnd)
                if exe:
                    self.cfg["anchor_exe"] = exe
                if title:
                    self.cfg["anchor_title_hint"] = title
                self._sync_perch_from_rect(rect)
                # Immediately try live visual snow-ridge lock so frame 1 is already centered!
                if self.cfg.get("auto_detect_chatbox", True):
                    self._scan_visual_chatbox(initial=True)
                return

        px = self.cfg.get("screen_perch_x")
        py = self.cfg.get("screen_perch_y")
        if px is None or py is None:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            px = sw * 0.62
            py = sh - 150
        self.perch_x = float(max(vl + 100, min(vr - 100, px)))
        self.perch_y = float(max(vt + 100, min(vb - 80, py)))

    def _sync_perch_from_rect(self, rect):
        l, t, r, b = rect
        win_cx = (l + r) * 0.5
        self.perch_x = win_cx + float(self.cfg["anchor_rel_cx"])
        self.perch_y = b - float(self.cfg["anchor_rel_bottom"])

    def _get_bed_pos(self):
        ml, mt, mr, mb = self._get_active_screen_bounds()
        if self.detected_box is not None:
            sl, st, sr, sb, sdiv = self.detected_box
            off_r = float(self.cfg.get("bed_from_box_right", 66.0))
            off_b = float(self.cfg.get("bed_from_box_bottom", -20.0))
            bx = sr + off_r
            by = sb + off_b
            # Keep cat bed comfortably inside chat column (never crossing side-panel divider!)
            if sdiv is not None and off_r >= 0.0 and off_r <= 180.0:
                if sdiv - sr >= 52.0:
                    bx = min(bx, sdiv - 34.0)
                else:
                    bx = min(bx, max(sr + 22.0, sdiv - 28.0))
        else:
            bx = self.perch_x + float(self.cfg["nap_dx"])
            by = self.perch_y + float(self.cfg["nap_dy"])
        if self.anchor_rect and self.cfg["follow_window"]:
            al, at, ar, ab = self.anchor_rect
            bx = max(al + 32.0, min(ar - 32.0, bx))
            by = max(at + 48.0, min(ab - 14.0, by))
        bx = max(ml + 36.0, min(mr - 36.0, bx))
        by = max(mt + 60.0, min(mb - 18.0, by))
        return bx, by

    def _get_patrol_bounds(self):
        ml, _, mr, _ = self._get_active_screen_bounds()
        pref_w = int(self.cfg.get("patrol_width", 0))

        if self.detected_box is not None:
            sl, _, sr, _, _ = self.detected_box
            # Strict inner inset so the cat's paws NEVER step off the rounded snow ridge!
            real_l = sl + 32.0
            real_r = sr - 32.0
            if real_r - real_l < 48.0:
                mid = (sl + sr) * 0.5
                real_l, real_r = mid - 24.0, mid + 24.0
            if pref_w > 0:
                half = pref_w * 0.5
                left = max(real_l, self.perch_x - half)
                right = min(real_r, self.perch_x + half)
            else:
                left, right = real_l, real_r
        else:
            w_use = float(pref_w) if pref_w > 0 else float(self.cfg.get("detected_box_width", 620.0)) - 64.0
            half = max(60.0, w_use * 0.5)
            left = self.perch_x - half
            right = self.perch_x + half
            if self.anchor_rect:
                al, _, ar, _ = self.anchor_rect
                left = max(left, al + 75.0)
                right = min(right, ar - 75.0)

        left = max(ml + 45.0, left)
        right = min(mr - 45.0, right)
        if right - left < 48.0:
            mid = (left + right) * 0.5
            left, right = mid - 24.0, mid + 24.0
        return left, right

    def _is_above_chatbox(self, x, y):
        """True if release point (x, y) is horizontally over the real chat box and above/on its snow ridge."""
        if self.detected_box is not None:
            sl, st, sr, _, _ = self.detected_box
            return (sl - 26.0 <= x <= sr + 26.0) and (y <= st + 44.0)
        left, right = self._get_patrol_bounds()
        return (left - 34.0 <= x <= right + 34.0) and (y <= self.perch_y + 44.0)

    def _apply_detected_box(self, sl, st, sr, sb, sdiv, initial=False):
        """Sync perch, patrol limits, active cat position & cat bed to the live chat box (jitter-free!)."""
        old_box = self.detected_box
        now_t = time.perf_counter()
        fast_relock = initial or (now_t < self._force_rescan_until)

        # Guard against single-edge shrinking when the cat itself stands near the left or right snow corner
        if old_box is not None and (not fast_relock) and hasattr(self, "cat_x") and self.state != "SLEEP":
            ol, ot, or_, ob, odiv = old_box
            scale_f = max(1.0, float(self.cfg.get("scale", 1.5)))
            occlude_span = 62.0 * scale_f
            edge_prox = 76.0 * scale_f
            div_same_e = (sdiv == odiv) or (sdiv is not None and odiv is not None and abs(sdiv - odiv) <= 8)
            if abs(st - ot) <= 6 and div_same_e:
                if abs(sr - or_) <= 6 and 0 < (sl - ol) < occlude_span and abs(self.cat_x - ol) < edge_prox:
                    sl = ol
                elif abs(sl - ol) <= 6 and 0 < (or_ - sr) < occlude_span and abs(self.cat_x - or_) < edge_prox:
                    sr = or_

        # Ignore tiny jitter within deadband when layout hasn't genuinely moved
        if old_box is not None and not fast_relock:
            ol, ot, or_, ob, odiv = old_box
            div_same = (sdiv == odiv) or (sdiv is not None and odiv is not None and abs(sdiv - odiv) <= 8)
            if (
                abs(sl - ol) <= 6
                and abs(sr - or_) <= 6
                and abs(st - ot) <= 4
                and abs(sb - ob) <= 8
                and div_same
            ):
                self._pending_box = None
                return

            # 2-frame consistency confirmation: require 2 consecutive matching scans before shifting!
            # Kills 100% of single-frame transient glitches (snowflakes, tooltips, hover effects).
            cand = (float(sl), float(st), float(sr), float(sb), float(sdiv) if sdiv is not None else None)
            if self._pending_box is None:
                self._pending_box = cand
                return
            pl, pt, pr, pb, pdiv = self._pending_box
            pdiv_same = (sdiv == pdiv) or (sdiv is not None and pdiv is not None and abs(sdiv - pdiv) <= 10)
            if not (abs(sl - pl) <= 8 and abs(sr - pr) <= 8 and abs(st - pt) <= 6 and pdiv_same):
                self._pending_box = cand
                return
            # Confirmed across 2 consecutive frames -> average the two frames and commit!
            sl = (sl + pl) * 0.5
            st = (st + pt) * 0.5
            sr = (sr + pr) * 0.5
            sb = (sb + pb) * 0.5
            self._pending_box = None
        else:
            self._pending_box = None

        new_px = (sl + sr) * 0.5
        new_py = float(st)
        old_px, old_py = self.perch_x, self.perch_y
        self.detected_box = (float(sl), float(st), float(sr), float(sb), float(sdiv) if sdiv is not None else None)
        self.perch_x = new_px
        self.perch_y = new_py

        # Keep fallback window-relative config in sync (saved on quit or preference change)
        if self.anchor_rect:
            al, _, ar, ab = self.anchor_rect
            self.cfg["anchor_rel_cx"] = round(new_px - (al + ar) * 0.5, 1)
            self.cfg["anchor_rel_bottom"] = round(ab - new_py, 1)
        self.cfg["detected_box_width"] = round(sr - sl, 1)

        if initial or not hasattr(self, "cat_x") or self.dragging:
            return

        dx = new_px - old_px
        dy = new_py - old_py
        new_l, new_r = self._get_patrol_bounds()

        # Instantly slide cat along with chatbox when side panel opens/closes or composer resizes!
        if self.state in ("SIT", "STRETCH", "GROOM", "FALL_LAND"):
            self.cat_x = max(new_l, min(new_r, self.cat_x + dx))
            self.cat_y = new_py
        elif self.state == "WALK":
            self.cat_x = max(new_l, min(new_r, self.cat_x + dx))
            self.cat_y = new_py
            self.walk_start_x = max(new_l, min(new_r, self.walk_start_x + dx))
            self.walk_target_x = max(new_l, min(new_r, self.walk_target_x + dx))
            if abs(self.walk_target_x - self.walk_start_x) < 16.0:
                self._start_sit(1.4, 3.2)
        elif self.state == "FREE_FALL":
            self.fall_target_x = max(new_l, min(new_r, self.fall_target_x + dx))
        elif self.state == "JUMP_UP":
            self.jump_tx = max(new_l, min(new_r, self.jump_tx + dx))
            self.jump_ty = new_py
        elif self.state in ("SLEEP", "WAKE_PEEK"):
            bx, by = self._get_bed_pos()
            self.cat_x, self.cat_y = bx, by

    def _scan_visual_chatbox(self, initial=False):
        """Capture only AGY's bottom strip (~3ms) to track exact chat-box snow ridge & side panel!"""
        if not self.anchor_hwnd or not self.anchor_rect:
            return
        if not initial:
            fg = user32.GetForegroundWindow()
            if fg not in (self.anchor_hwnd, self.hwnd, self.bed_hwnd):
                return

        al, at, ar, ab = self.anchor_rect
        win_w = ar - al
        win_h = ab - at
        if win_w < 300 or win_h < 220:
            return

        scan_h = min(420, max(190, int(win_h * 0.45)))
        scan_t = ab - scan_h
        cap = capture_screen_bgr24(al, scan_t, win_w, scan_h)
        if not cap:
            return
        buf, bw, bh, stride = cap

        # Exclude our own ice-blue Cat Bed window rect so the bed can NEVER fool the snow scanner!
        excl_boxes = []
        if not initial and not self.hidden_for_minimize:
            bx, by = self._get_bed_pos()
            bl = int(bx - self.renderer.bed_anchor_px_x) - al - 4
            bt = int(by - self.renderer.bed_anchor_px_y) - scan_t - 4
            br = bl + self.renderer.bed_win_w + 8
            bb = bt + self.renderer.bed_win_h + 8
            if bb >= 0 and bt < bh:
                excl_boxes.append((bl, bt, br, bb))

        res = detect_chatbox_bgr24(buf, bw, bh, stride, excl_boxes=excl_boxes)
        if not res:
            self._pending_box = None
            return

        sl = al + res["left"]
        st = scan_t + res["top"]
        sr = al + res["right"]
        sb = scan_t + res["bottom"]
        sdiv = (al + res["right_divider"]) if res["right_divider"] is not None else None
        self._apply_detected_box(sl, st, sr, sb, sdiv, initial=initial)

    def _poll_visual_chatbox(self, now):
        if (
            not self.cfg.get("follow_window", True)
            or not self.cfg.get("auto_detect_chatbox", True)
            or self.hidden_for_minimize
            or self.dragging
            or self.bed_dragging
        ):
            return
        if now - self.last_visual_poll < 0.15:
            return
        self.last_visual_poll = now
        self._scan_visual_chatbox(initial=False)

    def _is_bound_to_anchor_layer(self):
        return bool(
            self.cfg.get("follow_window", True)
            and self.anchor_hwnd
            and user32.IsWindow(self.anchor_hwnd)
        )

    def _apply_layer_mode(self):
        """Reset cached Z-states so next _sync_z_order applies fresh layer rules."""
        self._cat_z_state = None
        self._bed_z_state = None

    def _get_cat_screen_rect(self):
        # Tight bounding box around the actual visible cat pixels (not empty transparent margin!)
        cx = int(round(self.cat_x))
        cy = int(round(self.cat_y))
        s = self.renderer.scale
        half_w = int(round(13 * s))
        h = int(round((22 if self.state == "SLEEP" else 36) * s))
        return (cx - half_w, cy - h, cx + half_w, cy)

    def _get_bed_screen_rect(self):
        bx, by = self._get_bed_pos()
        wx = int(round(bx - self.renderer.bed_anchor_px_x))
        wy = int(round(by - self.renderer.bed_anchor_px_y))
        return (wx, wy, wx + self.renderer.bed_win_w, wy + self.renderer.bed_win_h)

    def _place_hwnd_below_occluder(self, hwnd, occ_hwnd):
        """Drop a topmost pet window to non-topmost and tuck it cleanly behind occ_hwnd."""
        set_window_z_after(hwnd, HWND_NOTOPMOST)
        occ_ex = user32.GetWindowLongW(occ_hwnd, GWL_EXSTYLE)
        if not (occ_ex & WS_EX_TOPMOST):
            set_window_z_after(hwnd, occ_hwnd)

    def _sync_z_order(self, now, force=False):
        """
        Cross-process rock-solid AGY layer binding:
          - Unobstructed on AGY (including when clicking/typing inside AGY!) -> HWND_TOPMOST
            so Win32's foreground lock can NEVER push our cross-process pet behind AGY!
          - Occluded by ANY other visible window sitting above AGY -> immediately drops to
            HWND_NOTOPMOST behind that covering window so pet & bed NEVER float over Chrome/WeChat/etc.!
          - Multi-monitor smart: a window on Monitor 2 does NOT hide the pet on Monitor 1!
          - Zero redundant SetWindowPos calls when state is unchanged -> zero flicker!
        """
        if self.hidden_for_minimize:
            return
        if (not force) and (now - self.last_z_poll < 0.05):
            return
        self.last_z_poll = now

        ignore = {self.hwnd, self.bed_hwnd, *self.ghost_hwnds}
        bound = self._is_bound_to_anchor_layer()

        if bound:
            occ_cat = None if self.dragging else find_occluding_window_above(
                self.anchor_hwnd, self._get_cat_screen_rect(), ignore
            )
            occ_bed = None if self.bed_dragging else find_occluding_window_above(
                self.anchor_hwnd, self._get_bed_screen_rect(), ignore
            )
            want_cat = ("TOP", None) if occ_cat is None else ("OCC", occ_cat)
            want_bed = ("TOP", None) if occ_bed is None else ("OCC", occ_bed)
        else:
            want_cat = ("TOP", None)
            want_bed = ("TOP", None)

        cat_changed = force or (want_cat != self._cat_z_state)
        bed_changed = force or (want_bed != self._bed_z_state)

        # Also verify our non-topmost occluded window didn't get popped above its occluder
        if (not cat_changed) and want_cat[0] == "TOP":
            if not (user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST):
                cat_changed = True
        if (not bed_changed) and want_bed[0] == "TOP":
            if not (user32.GetWindowLongW(self.bed_hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST):
                bed_changed = True

        if not cat_changed and not bed_changed:
            return

        # Apply Cat Z-state first
        if cat_changed:
            self._cat_z_state = want_cat
            if want_cat[0] == "TOP":
                set_window_z_after(self.hwnd, HWND_TOPMOST)
            else:
                self._place_hwnd_below_occluder(self.hwnd, want_cat[1])
            # Re-seat ghosts directly below cat if currently dashing
            if self.ghosts_visible:
                if want_cat[0] == "TOP":
                    set_window_z_after(self.ghost_hwnds[0], self.hwnd)
                    set_window_z_after(self.ghost_hwnds[1], self.ghost_hwnds[0])
                else:
                    self._place_hwnd_below_occluder(self.ghost_hwnds[0], want_cat[1])
                    self._place_hwnd_below_occluder(self.ghost_hwnds[1], want_cat[1])

        # Apply Bed Z-state — always strictly below Cat whenever both share the same Z-band!
        if bed_changed or (cat_changed and want_bed == want_cat):
            self._bed_z_state = want_bed
            if want_bed[0] == "TOP":
                if want_cat[0] == "TOP":
                    below_h = self.ghost_hwnds[1] if self.ghosts_visible else self.hwnd
                    set_window_z_after(self.bed_hwnd, HWND_TOPMOST)
                    set_window_z_after(self.bed_hwnd, below_h)
                else:
                    set_window_z_after(self.bed_hwnd, HWND_TOPMOST)
            else:
                if want_cat[0] == "OCC" and want_cat[1] == want_bed[1]:
                    set_window_z_after(self.bed_hwnd, HWND_NOTOPMOST)
                    set_window_z_after(self.bed_hwnd, self.hwnd)
                else:
                    self._place_hwnd_below_occluder(self.bed_hwnd, want_bed[1])

    def _set_all_windows_hidden(self, hidden):
        if hidden == self.hidden_for_minimize:
            return
        self.hidden_for_minimize = hidden
        if hidden:
            self.root.withdraw()
            self.bed_win.withdraw()
            self._hide_ghosts()
        else:
            self.bed_win.deiconify()
            self.root.deiconify()
            self._last_cat_geom = None
            self._last_bed_geom = None
            self._apply_window_geometry(force=True)
            self._apply_bed_geometry(force=True)
            self._sync_z_order(time.perf_counter(), force=True)

    def _poll_anchor_window(self, now):
        if not self.cfg["follow_window"]:
            if self.hidden_for_minimize:
                self._set_all_windows_hidden(False)
            return

        if now - self.last_win_poll < 0.05:
            return
        self.last_win_poll = now

        if not self.anchor_hwnd or not user32.IsWindow(self.anchor_hwnd):
            hwnd, title, exe, rect = find_target_window(
                exe_hint=self.cfg.get("anchor_exe", ""),
                title_hint=self.cfg.get("anchor_title_hint", "Antigravity"),
            )
            if hwnd and rect:
                self.anchor_hwnd = hwnd
                self.anchor_rect = rect
                self.anchor_monitor, _ = get_monitor_info_for_window(hwnd)
                self._force_rescan_until = now + 1.5
            else:
                return

        if user32.IsIconic(self.anchor_hwnd) or not user32.IsWindowVisible(self.anchor_hwnd):
            self._set_all_windows_hidden(True)
            return
        elif self.hidden_for_minimize:
            self._set_all_windows_hidden(False)

        rect = get_window_rect(self.anchor_hwnd)
        if not rect:
            return

        # Skip redundant recalculation if AGY window hasn't moved/resized at all!
        if rect == self.anchor_rect:
            return

        old_rect = self.anchor_rect
        old_px, old_py = self.perch_x, self.perch_y
        self.anchor_rect = rect
        self._last_rect_change_at = now

        # Detect monitor transition or significant window resize (e.g. mixed-DPI secondary monitor!)
        cur_mon, _ = get_monitor_info_for_window(self.anchor_hwnd)
        mon_changed = (cur_mon is not None and self.anchor_monitor is not None and cur_mon != self.anchor_monitor)
        self.anchor_monitor = cur_mon
        resized = False
        if old_rect:
            old_w, old_h = old_rect[2] - old_rect[0], old_rect[3] - old_rect[1]
            new_w, new_h = rect[2] - rect[0], rect[3] - rect[1]
            if abs(new_w - old_w) > 20 or abs(new_h - old_h) > 20:
                resized = True

        if mon_changed or resized:
            self._force_rescan_until = now + 1.8
            self._pending_box = None

        self._sync_perch_from_rect(rect)
        dx = self.perch_x - old_px
        dy = self.perch_y - old_py

        if abs(dx) > 0.2 or abs(dy) > 0.2:
            if self.detected_box is not None:
                sl, st, sr, sb, sdiv = self.detected_box
                self.detected_box = (
                    sl + dx, st + dy, sr + dx, sb + dy,
                    (sdiv + dx) if sdiv is not None else None,
                )
            if not self.dragging:
                self.cat_x += dx
                self.cat_y += dy
                self.walk_start_x += dx
                self.walk_target_x += dx
                self.jump_sx += dx
                self.jump_sy += dy
                self.jump_tx += dx
                self.jump_ty += dy
                self.fall_target_x += dx
                self.dash_sx += dx
                self.dash_sy += dy
                self.dash_tx += dx
                self.dash_ty += dy

    def _poll_agy_lifecycle(self, now):
        """Auto-exit gracefully when AGY closes (and handle --replace reload signal)."""
        if self.reload_event_handle and (now - self.last_reload_poll >= 0.25):
            self.last_reload_poll = now
            if kernel32.WaitForSingleObject(self.reload_event_handle, 0) == 0:
                self._cmd_quit()
                return

        if not self.cfg.get("auto_exit_with_agy", True) and not self.follow_agy_launch:
            return
        if now - self.last_proc_poll < 1.2:
            return
        self.last_proc_poll = now

        target_exe = self.cfg.get("anchor_exe") or "antigravity.exe"
        if "antigravity" not in target_exe.lower():
            target_exe = "antigravity.exe"

        alive = is_process_running(target_exe)
        if alive:
            self.agy_ever_seen = True
            self.agy_missing_since = 0.0
        elif self.agy_ever_seen:
            if self.agy_missing_since == 0.0:
                self.agy_missing_since = now
            elif now - self.agy_missing_since >= 2.8:
                # AGY has genuinely closed -> save & exit cleanly!
                self._cmd_quit()

    # -----------------------------------------------------------------
    # Abstract Keyboard Activity Detector (Zero keylogging!)
    # -----------------------------------------------------------------
    def _poll_keyboard_activity(self, now):
        if not self.cfg["typing_react"] or self.dragging or self.stay_in_bed_locked:
            for vk in WATCHED_VKS:
                self.prev_keys[vk] = key_down(vk)
            return

        fg = user32.GetForegroundWindow()
        in_target = (not self.anchor_hwnd) or (fg == self.anchor_hwnd) or (not self.cfg["follow_window"])

        ctrl = key_down(VK_CONTROL)
        alt = key_down(VK_MENU)
        shift = key_down(VK_SHIFT)

        typed_now = False
        enter_pressed = False
        back_pressed = False
        esc_pressed = False

        for vk in WATCHED_VKS:
            is_dn = key_down(vk)
            was_dn = self.prev_keys[vk]
            self.prev_keys[vk] = is_dn
            if not (is_dn and not was_dn):
                continue
            if not in_target:
                continue

            if vk == VK_A and ctrl and not alt:
                self.select_all_time = now
            elif vk == VK_RETURN:
                if not shift and not ctrl and not alt:
                    enter_pressed = True
            elif vk in (VK_BACK, VK_DELETE):
                back_pressed = True
            elif vk == VK_ESCAPE:
                esc_pressed = True
            elif not ctrl and not alt and vk in TYPING_VKS:
                typed_now = True

        if typed_now:
            self.approx_chars = min(self.approx_chars + 1, 200)
            self.typing_active = True
            self.last_type_time = now
            self.pending_return_at = 0.0

            if self.state in ("SIT", "WALK", "STRETCH", "GROOM", "FALL_LAND"):
                self._start_jump_to_nap(from_typing=True)
            elif self.state == "JUMP_UP":
                self._start_jump_to_nap(from_typing=True)

        elif enter_pressed and self.typing_active:
            self.pending_return_at = now + 0.65

        elif back_pressed and self.typing_active:
            if now - self.select_all_time < 2.5:
                self.approx_chars = 0
                self.pending_return_at = now + 0.35
            else:
                self.approx_chars = max(0, self.approx_chars - 1)
                if self.approx_chars == 0:
                    self.pending_return_at = now + 0.55

        elif esc_pressed and self.typing_active:
            self.approx_chars = 0
            self.pending_return_at = now + 0.45

        if self.pending_return_at > 0.0 and now >= self.pending_return_at:
            self.pending_return_at = 0.0
            self.typing_active = False
            self.approx_chars = 0
            if not self.stay_in_bed_locked:
                if self.state == "SLEEP":
                    self._start_wake_and_jump_up()
                elif self.state == "JUMP_DOWN":
                    self._start_jump_to_perch()

    # -----------------------------------------------------------------
    # State Machine & Smooth Physics Transitions
    # -----------------------------------------------------------------
    def _choose_next_perch_action(self, now):
        options = [
            ("WALK", 38),
            ("SIT", 30),
            ("GROOM", 15 if self.last_action != "GROOM" else 3),
            ("STRETCH", 12 if self.last_action != "STRETCH" else 2),
            ("SELF_NAP", 5 if self.last_action != "SLEEP" else 0),
        ]
        total = sum(w for _, w in options)
        r = random.uniform(0, total)
        acc = 0.0
        chosen = "SIT"
        for name, w in options:
            acc += w
            if r <= acc:
                chosen = name
                break

        if chosen == "WALK":
            self._start_walk()
        elif chosen == "STRETCH":
            self._start_stretch()
        elif chosen == "GROOM":
            self._start_groom()
        elif chosen == "SELF_NAP":
            self._start_jump_to_nap(from_typing=False)
        else:
            self._start_sit()

    def _start_sit(self, min_d=2.2, max_d=5.8):
        self.state = "SIT"
        self.last_action = "SIT"
        self.state_timer = 0.0
        self.state_duration = random.uniform(min_d, max_d)
        self.cat_y = self.perch_y

    def _start_walk(self):
        left, right = self._get_patrol_bounds()
        candidates = []
        for _ in range(10):
            tx = random.uniform(left, right)
            if abs(tx - self.cat_x) >= 48.0:
                candidates.append(tx)
        if not candidates:
            tx = right if abs(self.cat_x - left) < abs(self.cat_x - right) else left
        else:
            tx = random.choice(candidates)

        self.state = "WALK"
        self.last_action = "WALK"
        self.walk_start_x = self.cat_x
        self.walk_target_x = tx
        self.walk_dist = abs(tx - self.cat_x)
        self.facing_right = tx > self.cat_x
        self.walk_speed = random.uniform(34.0, 56.0)
        self.walk_total_time = max(0.75, self.walk_dist / self.walk_speed)
        self.walk_elapsed = 0.0
        self.walk_anim_phase = 0.0
        self.cat_y = self.perch_y

    def _start_stretch(self):
        self.state = "STRETCH"
        self.last_action = "STRETCH"
        self.state_timer = 0.0
        self.state_duration = 0.28 + random.uniform(1.6, 2.5) + 0.24
        self.cat_y = self.perch_y

    def _start_groom(self):
        self.state = "GROOM"
        self.last_action = "GROOM"
        self.state_timer = 0.0
        swipes = random.randint(3, 6)
        self.state_duration = swipes * 0.72
        self.cat_y = self.perch_y

    def _start_jump_to_nap(self, from_typing=True):
        bx, by = self._get_bed_pos()
        self.state = "JUMP_DOWN"
        self.sleep_from_typing = from_typing
        self.jump_phase = "CROUCH"
        self.jump_elapsed = 0.0
        self.jump_sx = self.cat_x
        self.jump_sy = self.cat_y
        self.jump_tx = bx
        self.jump_ty = by
        self.facing_right = (bx >= self.cat_x)
        dist = math.hypot(bx - self.cat_x, by - self.cat_y)
        self.jump_air_dur = max(0.42, min(0.72, 0.36 + dist / 460.0))
        self.jump_arc_h = max(36.0, min(72.0, 32.0 + dist * 0.14))

    def _start_wake_and_jump_up(self):
        self.state = "WAKE_PEEK"
        self.state_timer = 0.0
        self.state_duration = 0.26

    def _start_jump_to_perch(self):
        left, right = self._get_patrol_bounds()
        tx = max(left + 12.0, min(right - 12.0, self.perch_x + random.uniform(-65.0, 35.0)))
        ty = self.perch_y
        self.state = "JUMP_UP"
        self.jump_phase = "CROUCH"
        self.jump_elapsed = 0.0
        self.jump_sx = self.cat_x
        self.jump_sy = self.cat_y
        self.jump_tx = tx
        self.jump_ty = ty
        self.facing_right = (tx >= self.cat_x)
        dist = math.hypot(tx - self.cat_x, ty - self.cat_y)
        self.jump_air_dur = max(0.45, min(0.75, 0.38 + dist / 440.0))
        self.jump_arc_h = max(44.0, min(80.0, 38.0 + dist * 0.16))

    def _start_free_fall_to_perch(self):
        """Real gravity drop onto the chat-box top snow ridge!"""
        left, right = self._get_patrol_bounds()
        self.stay_in_bed_locked = False
        self.typing_active = False
        self.approx_chars = 0
        self.pending_return_at = 0.0

        self.fall_target_x = max(left + 6.0, min(right - 6.0, self.cat_x))
        self.fall_height = max(0.0, self.perch_y - self.cat_y)
        if self.cat_y < self.perch_y - 8.0:
            self.state = "FREE_FALL"
            self.fall_vy = 0.0
        else:
            # Already practically touching the snow ridge -> crisp landing cushion
            self.cat_x = self.fall_target_x
            self.cat_y = self.perch_y
            self.state = "FALL_LAND"
            self.state_timer = 0.0
            self.state_duration = 0.11

    def _start_dash_to_bed(self, now):
        """Ultra-fast motion-blur zip straight into the cat bed + lock asleep!"""
        self.stay_in_bed_locked = True
        self.typing_active = False
        self.approx_chars = 0
        self.pending_return_at = 0.0
        self.sleep_from_typing = False

        bx, by = self._get_bed_pos()
        dx = bx - self.cat_x
        dy = by - self.cat_y
        dist = math.hypot(dx, dy)
        if dist < 20.0:
            self.bed_squish_until = now + 0.16
            self._enter_sleep()
            return

        self.state = "DASH_TO_BED"
        self.dash_sx = self.cat_x
        self.dash_sy = self.cat_y
        self.dash_tx = bx
        self.dash_ty = by
        self.dash_ux = dx / dist
        self.dash_uy = dy / dist
        self.facing_right = (dx >= 0.0)
        self.dash_elapsed = 0.0
        # Blazingly snappy duration (~0.14s short hop .. ~0.25s cross-screen zip!)
        self.dash_dur = max(0.14, min(0.25, 0.10 + dist / 3400.0))
        self.dash_frame_idx = 0
        self.dash_trail = [(self.cat_x, self.cat_y)]

        # Pre-render the two trailing ghost streak sprites for this dash vector
        flip = not self.facing_right
        for i in range(2):
            gimg = self.renderer.render_dash_ghost(flip, self.dash_ux, self.dash_uy, level=i + 1)
            self.ghost_imgs[i] = gimg
            self.ghost_labels[i].configure(image=gimg)

    def _hide_ghosts(self):
        if self.ghosts_visible:
            for gw in self.ghost_wins:
                gw.withdraw()
            self.ghosts_visible = False

    def _enter_sleep(self):
        self._hide_ghosts()
        self.state = "SLEEP"
        self.last_action = "SLEEP"
        self.state_timer = 0.0
        self.sleep_self_dur = random.uniform(14.0, 26.0)
        bx, by = self._get_bed_pos()
        self.cat_x, self.cat_y = bx, by
        self._apply_window_geometry(force=True)
        self._apply_bed_geometry(force=True)

    # -----------------------------------------------------------------
    # Particle Spawners
    # -----------------------------------------------------------------
    def _spawn_particle(self, kind, gx=None, gy=None):
        if kind == "Z":
            px = gx if gx is not None else (CAT_OX + 23 + random.uniform(-2, 2))
            py = gy if gy is not None else (CAT_OY + 16)
            self.particles.append(Particle("Z", px, py, random.uniform(1.8, 3.4), -6.5, 2.4))
        elif kind == "HEART":
            px = gx if gx is not None else (CAT_OX + 17 + random.uniform(-5, 5))
            py = gy if gy is not None else (CAT_OY + 1)
            self.particles.append(Particle("HEART", px, py, random.uniform(-2.5, 2.5), -9.5, 1.35))
        elif kind == "Q":
            px = gx if gx is not None else (CAT_OX + 22)
            py = gy if gy is not None else (CAT_OY + 2)
            self.particles.append(Particle("Q", px, py, 0.5, -5.0, 1.2))

    # -----------------------------------------------------------------
    # Mouse Interactions — Cat Window
    # -----------------------------------------------------------------
    def _on_left_down(self, event):
        cx, cy = get_cursor_pos_win32(event.x_root, event.y_root)
        self.mouse_down = True
        self.dragging = False
        self.drag_press_screen = (cx, cy)
        self.drag_last_x = cx
        self.drag_vel_x = 0.0
        self.drag_offset = (self.cat_x - cx, self.cat_y - cy)

    def _on_left_drag(self, event):
        if not self.mouse_down:
            return
        cx, cy = get_cursor_pos_win32(event.x_root, event.y_root)
        dist = math.hypot(
            cx - self.drag_press_screen[0],
            cy - self.drag_press_screen[1],
        )
        if not self.dragging and dist > 4:
            self.dragging = True
            self._hide_ghosts()
            self.state = "DRAGGED"
            self.drag_anim_phase = 0.0
            self.root.lift(self.bed_win)

        if self.dragging:
            vx = cx - self.drag_last_x
            self.drag_vel_x = self.drag_vel_x * 0.65 + vx * 0.35
            self.drag_last_x = cx
            self.cat_x = cx + self.drag_offset[0]
            self.cat_y = cy + self.drag_offset[1]

    def _on_left_up(self, event):
        if not self.mouse_down:
            return
        self.mouse_down = False
        now = time.perf_counter()

        if self.dragging:
            self.dragging = False

            # Explicit one-shot chat-box snow-ridge calibration mode
            if self.calibrate_perch_armed:
                self.calibrate_perch_armed = False
                self._calibrate_perch_at(self.cat_x, self.cat_y)
                self.stay_in_bed_locked = False
                self.typing_active = False
                self.approx_chars = 0
                self._start_sit(1.8, 3.8)
                self._spawn_particle("HEART")
                return

            # Normal drop rule:
            # 1) Above / on chat box -> real gravity FREE_FALL onto chat box & resume play!
            # 2) Outside chat box -> ultra-fast motion-blur DASH into cat bed & stay locked asleep!
            if self._is_above_chatbox(self.cat_x, self.cat_y):
                self._start_free_fall_to_perch()
            else:
                self._start_dash_to_bed(now)
            return

        # Single click vs Double click petting
        if now - self.last_click_time < 0.34:
            self.last_click_time = 0.0
            if self.state == "SLEEP":
                if self.stay_in_bed_locked:
                    # Locked in bed: happy purr & hearts, stays cozy inside until dragged back!
                    self.pet_happy_until = now + 1.4
                    self._spawn_particle("HEART", CAT_OX + 15, CAT_OY + 12)
                    self._spawn_particle("HEART", CAT_OX + 22, CAT_OY + 10)
                else:
                    self.typing_active = False
                    self.approx_chars = 0
                    self._start_wake_and_jump_up()
            elif self.state in ("SIT", "WALK", "GROOM"):
                self._start_stretch()
                self._spawn_particle("HEART")
        else:
            self.last_click_time = now
            self.pet_happy_until = now + 1.35
            self._spawn_particle("HEART", CAT_OX + 17, CAT_OY + (12 if self.state == "SLEEP" else 1))
            if self.state in ("SIT", "WALK"):
                self._start_sit(2.0, 4.0)

    def _calibrate_perch_at(self, px, py):
        old_bx, old_by = self._get_bed_pos()
        self.perch_x = float(px)
        self.perch_y = float(py)
        self.cfg["screen_perch_x"] = round(self.perch_x, 1)
        self.cfg["screen_perch_y"] = round(self.perch_y, 1)

        if self.cfg["follow_window"]:
            self.root.withdraw()
            self.bed_win.withdraw()
            self.root.update_idletasks()
            excludes = (self.hwnd, self.bed_hwnd, *self.ghost_hwnds)
            hwnd, title = window_under_point(self.cat_x, self.cat_y + 20, exclude_hwnds=excludes)
            if not hwnd:
                hwnd, title = window_under_point(self.cat_x, self.cat_y + 54, exclude_hwnds=excludes)
            self.bed_win.deiconify()
            self.root.deiconify()
            if hwnd:
                rect = get_window_rect(hwnd)
                if rect:
                    l, t, r, b = rect
                    exe = get_window_exe(hwnd)
                    self.anchor_hwnd = hwnd
                    self.anchor_rect = rect
                    self.anchor_monitor, _ = get_monitor_info_for_window(hwnd)
                    if exe:
                        self.cfg["anchor_exe"] = exe
                    self.cfg["anchor_title_hint"] = title
                    self.cfg["anchor_rel_cx"] = round(self.perch_x - (l + r) * 0.5, 1)
                    self.cfg["anchor_rel_bottom"] = round(b - self.perch_y, 1)
            self._apply_layer_mode()
            self._sync_z_order(time.perf_counter(), force=True)

        # Keep existing cat bed screen spot consistent after perch re-calibration
        self.cfg["nap_dx"] = round(old_bx - self.perch_x, 1)
        self.cfg["nap_dy"] = round(old_by - self.perch_y, 1)
        self._save_config()

    # -----------------------------------------------------------------
    # Mouse Interactions — Cat Bed Window (Drag bed directly!)
    # -----------------------------------------------------------------
    def _on_bed_left_down(self, event):
        cx, cy = get_cursor_pos_win32(event.x_root, event.y_root)
        self.bed_mouse_down = True
        self.bed_dragging = False
        self.bed_drag_press = (cx, cy)
        bx, by = self._get_bed_pos()
        self.bed_drag_offset = (bx - cx, by - cy)
        self._sync_z_order(time.perf_counter(), force=True)

    def _on_bed_left_drag(self, event):
        if not self.bed_mouse_down:
            return
        cx, cy = get_cursor_pos_win32(event.x_root, event.y_root)
        dist = math.hypot(
            cx - self.bed_drag_press[0],
            cy - self.bed_drag_press[1],
        )
        if not self.bed_dragging and dist > 3:
            self.bed_dragging = True
        if self.bed_dragging:
            new_bx = cx + self.bed_drag_offset[0]
            new_by = cy + self.bed_drag_offset[1]
            if self.detected_box is not None:
                _, _, sr, sb, _ = self.detected_box
                self.cfg["bed_from_box_right"] = round(new_bx - sr, 1)
                self.cfg["bed_from_box_bottom"] = round(new_by - sb, 1)
            self.cfg["nap_dx"] = round(new_bx - self.perch_x, 1)
            self.cfg["nap_dy"] = round(new_by - self.perch_y, 1)
            bx, by = self._get_bed_pos()
            if self.state in ("SLEEP", "WAKE_PEEK"):
                self.cat_x, self.cat_y = bx, by
                self._apply_window_geometry(force=True)
            self._apply_bed_geometry(force=True)

    def _on_bed_left_up(self, event):
        if not self.bed_mouse_down:
            return
        self.bed_mouse_down = False
        now = time.perf_counter()
        if self.bed_dragging:
            self.bed_dragging = False
            self.bed_squish_until = now + 0.14
            self._save_config()
            self._apply_window_geometry(force=True)
            self._apply_bed_geometry(force=True)
        else:
            # Gentle tap on the cat bed gives a cute soft squish bounce!
            self.bed_squish_until = now + 0.16
            self._apply_window_geometry(force=True)
            self._apply_bed_geometry(force=True)

    # -----------------------------------------------------------------
    # Context Menu
    # -----------------------------------------------------------------
    def _build_menu(self):
        self.menu = tk.Menu(self.root, tearoff=0)
        self.var_typing = tk.BooleanVar(value=self.cfg["typing_react"])
        self.var_follow = tk.BooleanVar(value=self.cfg["follow_window"])
        self.var_auto_detect = tk.BooleanVar(value=bool(self.cfg.get("auto_detect_chatbox", True)))
        self.var_auto_sync = tk.BooleanVar(value=is_auto_sync_enabled())
        self.var_auto_exit = tk.BooleanVar(value=bool(self.cfg.get("auto_exit_with_agy", True)))
        self.var_mode = tk.StringVar(value=self.cfg["mode"])
        self.var_scale = tk.DoubleVar(value=self.cfg["scale"])
        self.var_patrol = tk.IntVar(value=int(self.cfg.get("patrol_width", 0)))

        self.menu.add_command(label="🐾 跳回聊天框顶部", command=self._cmd_to_perch)
        self.menu.add_command(label="💤 窜进右下角猫窝打盹", command=self._cmd_to_nap)
        self.menu.add_separator()

        act_menu = tk.Menu(self.menu, tearoff=0)
        act_menu.add_command(label="🚶 漫步巡逻", command=self._cmd_act_walk)
        act_menu.add_command(label="🙆 弓背伸大懒腰", command=self._cmd_act_stretch)
        act_menu.add_command(label="🧼 抬爪洗脸", command=self._cmd_act_groom)
        self.menu.add_cascade(label="✨ 立刻做个动作", menu=act_menu)

        self.menu.add_command(label="📐 重新校准聊天框雪脊位置", command=self._cmd_arm_calibrate_perch)
        self.menu.add_separator()

        patrol_menu = tk.Menu(self.menu, tearoff=0)
        for lbl, val in [
            ("✨ 自动贴合聊天框全宽（防踩空）", 0),
            ("紧凑居中 (240px)", 240),
            ("适中居中 (380px)", 380),
            ("宽敞居中 (540px)", 540),
        ]:
            patrol_menu.add_radiobutton(
                label=lbl, variable=self.var_patrol, value=val, command=self._cmd_apply_prefs
            )
        self.menu.add_cascade(label="↔️ 聊天框巡逻范围", menu=patrol_menu)

        scale_menu = tk.Menu(self.menu, tearoff=0)
        for lbl, val in [("小巧 (1.25x)", 1.25), ("标准 (1.5x)", 1.5), ("清晰大号 (2.0x)", 2.0)]:
            scale_menu.add_radiobutton(
                label=lbl, variable=self.var_scale, value=val, command=self._cmd_apply_prefs
            )
        self.menu.add_cascade(label="🔍 猫猫与猫窝大小", menu=scale_menu)

        mode_menu = tk.Menu(self.menu, tearoff=0)
        mode_menu.add_radiobutton(
            label="☀️ 日间清雅暮紫", variable=self.var_mode, value="light", command=self._cmd_apply_prefs
        )
        mode_menu.add_radiobutton(
            label="🌙 夜间柔光暮紫", variable=self.var_mode, value="dark", command=self._cmd_apply_prefs
        )
        self.menu.add_cascade(label="🎨 毛色与猫窝配色", menu=mode_menu)

        self.menu.add_separator()
        self.menu.add_checkbutton(
            label="⌨️ 打字跳进猫窝（发送/删空跳回）",
            variable=self.var_typing,
            command=self._cmd_apply_prefs,
        )
        self.menu.add_checkbutton(
            label="🧲 跟随 AGY 窗口移动缩放",
            variable=self.var_follow,
            command=self._cmd_apply_prefs,
        )
        self.menu.add_checkbutton(
            label="👁️ 自动贴合聊天框雪脊与侧边面板",
            variable=self.var_auto_detect,
            command=self._cmd_apply_prefs,
        )
        self.menu.add_checkbutton(
            label="🚀 随 AGY 自动启停（开机静默守候）",
            variable=self.var_auto_sync,
            command=self._cmd_toggle_auto_sync,
        )
        self.menu.add_checkbutton(
            label="🚪 关闭 AGY 时自动退出桌宠",
            variable=self.var_auto_exit,
            command=self._cmd_apply_prefs,
        )
        self.menu.add_separator()
        self.menu.add_command(label="❌ 退出雪霁紫猫桌宠", command=self._cmd_quit)

    def _on_right_click(self, event):
        # Refresh registry toggle state in case external script toggled it
        self.var_auto_sync.set(is_auto_sync_enabled())
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def _cmd_to_perch(self):
        self.stay_in_bed_locked = False
        self.typing_active = False
        self.approx_chars = 0
        self.pending_return_at = 0.0
        if self.state == "SLEEP":
            self._start_wake_and_jump_up()
        elif self.state != "JUMP_UP":
            self._start_jump_to_perch()

    def _cmd_to_nap(self):
        self._start_dash_to_bed(time.perf_counter())

    def _cmd_act_walk(self):
        if self.stay_in_bed_locked or self.state == "SLEEP":
            self._cmd_to_perch()
        else:
            self._start_walk()

    def _cmd_act_stretch(self):
        if self.stay_in_bed_locked or self.state == "SLEEP":
            self._cmd_to_perch()
        else:
            self._start_stretch()

    def _cmd_act_groom(self):
        if self.stay_in_bed_locked or self.state == "SLEEP":
            self._cmd_to_perch()
        else:
            self._start_groom()

    def _cmd_arm_calibrate_perch(self):
        self.calibrate_perch_armed = True
        self.stay_in_bed_locked = False
        self._spawn_particle("Q", CAT_OX + 22, CAT_OY + 2)

    def _cmd_toggle_auto_sync(self):
        want = bool(self.var_auto_sync.get())
        set_auto_sync_enabled(want)
        if want:
            self.cfg["auto_exit_with_agy"] = True
            self.var_auto_exit.set(True)
            self._save_config()
        self.var_auto_sync.set(is_auto_sync_enabled())

    def _cmd_apply_prefs(self):
        self.cfg["typing_react"] = bool(self.var_typing.get())
        self.cfg["follow_window"] = bool(self.var_follow.get())
        self.cfg["auto_detect_chatbox"] = bool(self.var_auto_detect.get())
        self.cfg["auto_exit_with_agy"] = bool(self.var_auto_exit.get())
        self.cfg["mode"] = self.var_mode.get()
        self.cfg["scale"] = float(self.var_scale.get())
        self.cfg["patrol_width"] = int(self.var_patrol.get())
        if not self.cfg["auto_detect_chatbox"]:
            self.detected_box = None
        self.renderer.configure(mode=self.cfg["mode"], scale=self.cfg["scale"])
        self._last_bed_squished = None
        self._last_cat_geom = None
        self._last_bed_geom = None
        self._save_config()
        self._apply_layer_mode()
        self._render_bed_frame(time.perf_counter(), force=True)
        self._apply_window_geometry(force=True)
        self._apply_bed_geometry(force=True)
        self._sync_z_order(time.perf_counter(), force=True)

    def _cmd_quit(self):
        self._save_config()
        try:
            self.root.destroy()
        except Exception:
            pass

    # -----------------------------------------------------------------
    # Main 60 FPS Update & Render Loop
    # -----------------------------------------------------------------
    def _update_micro_animations(self, now):
        if self.blink_stage == "OPEN" and now >= self.next_blink_at:
            self.blink_stage = "HALF1"
            self.blink_step_at = now + 0.055
        elif self.blink_stage == "HALF1" and now >= self.blink_step_at:
            self.blink_stage = "CLOSED"
            self.blink_step_at = now + 0.11
        elif self.blink_stage == "CLOSED" and now >= self.blink_step_at:
            self.blink_stage = "HALF2"
            self.blink_step_at = now + 0.05
        elif self.blink_stage == "HALF2" and now >= self.blink_step_at:
            self.blink_stage = "OPEN"
            self.next_blink_at = now + random.uniform(2.2, 6.0)

        if not self.ear_twitched and self.ear_pulses == 0 and now >= self.next_ear_at:
            self.ear_twitched = True
            self.ear_pulses = random.choice([1, 2])
            self.ear_step_at = now + 0.12
        elif self.ear_pulses > 0 and now >= self.ear_step_at:
            if self.ear_twitched:
                self.ear_twitched = False
                self.ear_pulses -= 1
                if self.ear_pulses > 0:
                    self.ear_step_at = now + 0.10
                else:
                    self.next_ear_at = now + random.uniform(4.0, 9.5)
            else:
                self.ear_twitched = True
                self.ear_step_at = now + 0.11

        if now >= self.next_tail_at:
            self.tail_idx += self.tail_dir
            if self.tail_idx >= 2:
                self.tail_idx = 2
                self.tail_dir = -1
                self.next_tail_at = now + random.uniform(0.65, 1.4)
            elif self.tail_idx <= 0:
                self.tail_idx = 0
                self.tail_dir = 1
                self.next_tail_at = now + random.uniform(0.65, 1.4)
            else:
                self.next_tail_at = now + random.uniform(0.35, 0.7)

        if self.state == "SIT":
            if self.glance_dir != 0 and now >= self.glance_until:
                self.glance_dir = 0
                self.next_glance_at = now + random.uniform(4.5, 10.5)
            elif self.glance_dir == 0 and now >= self.next_glance_at:
                self.glance_dir = random.choice([-1, 1])
                self.glance_until = now + random.uniform(0.9, 2.0)
                if random.random() < 0.28:
                    self._spawn_particle("Q")

    def _update_state(self, dt, now):
        if self.state == "DRAGGED":
            speed_boost = min(2.5, abs(self.drag_vel_x) * 0.12)
            self.drag_anim_phase += dt * (4.2 + speed_boost)
            return

        if self.state == "FREE_FALL":
            self.fall_vy = min(1800.0, self.fall_vy + self.fall_gravity * dt)
            self.cat_y += self.fall_vy * dt
            # Gently guide X inside patrol bounds if released near left/right edge
            self.cat_x += (self.fall_target_x - self.cat_x) * min(1.0, dt * 10.0)
            if self.cat_y >= self.perch_y:
                self.cat_y = self.perch_y
                self.cat_x = self.fall_target_x
                self.state = "FALL_LAND"
                self.state_timer = 0.0
                self.state_duration = 0.13 if self.fall_height > 40.0 else 0.10
                if self.fall_height > 90.0:
                    self._spawn_particle("HEART")

        elif self.state == "FALL_LAND":
            self.state_timer += dt
            self.cat_y = self.perch_y
            if self.state_timer >= self.state_duration:
                self._start_sit(1.8, 4.2)

        elif self.state == "DASH_TO_BED":
            self.dash_elapsed += dt
            self.dash_frame_idx += 1
            # Re-read live bed coordinates in case host window moved mid-dash
            bx, by = self._get_bed_pos()
            self.dash_tx, self.dash_ty = bx, by

            u = min(1.0, self.dash_elapsed / self.dash_dur)
            # Punchy fast-launch ease-out curve -> shoots like a purple lightning blur!
            eased = 1.0 - (1.0 - u) ** 2.35
            self.cat_x = self.dash_sx + (self.dash_tx - self.dash_sx) * eased
            self.cat_y = self.dash_sy + (self.dash_ty - self.dash_sy) * eased
            self.dash_trail.append((self.cat_x, self.cat_y))
            if len(self.dash_trail) > 6:
                self.dash_trail.pop(0)

            self._update_ghost_positions()

            if u >= 1.0:
                self.cat_x, self.cat_y = bx, by
                self.bed_squish_until = now + 0.18
                self._enter_sleep()

        elif self.state == "SIT":
            self.state_timer += dt
            self.cat_y = self.perch_y
            if self.state_timer >= self.state_duration:
                self._choose_next_perch_action(now)

        elif self.state == "WALK":
            self.walk_elapsed += dt
            u = min(1.0, self.walk_elapsed / self.walk_total_time)
            smooth = u * u * (3.0 - 2.0 * u)
            blend = 0.35 * smooth + 0.65 * u
            self.cat_x = self.walk_start_x + (self.walk_target_x - self.walk_start_x) * blend
            self.cat_y = self.perch_y

            speed_factor = 1.0 - 0.45 * abs(2.0 * u - 1.0) ** 3
            self.walk_anim_phase += dt * (self.walk_speed / 6.4) * speed_factor

            if u >= 1.0:
                self.cat_x = self.walk_target_x
                if random.random() < 0.55:
                    self._start_sit(1.4, 4.2)
                else:
                    self._choose_next_perch_action(now)

        elif self.state == "STRETCH":
            self.state_timer += dt
            self.cat_y = self.perch_y
            if self.state_timer >= self.state_duration:
                self._start_sit(1.8, 4.5)

        elif self.state == "GROOM":
            self.state_timer += dt
            self.cat_y = self.perch_y
            if self.state_timer >= self.state_duration:
                self._start_sit(1.8, 4.5)

        elif self.state == "WAKE_PEEK":
            self.state_timer += dt
            if self.state_timer >= self.state_duration:
                self._start_jump_to_perch()

        elif self.state in ("JUMP_DOWN", "JUMP_UP"):
            self.jump_elapsed += dt
            if self.jump_phase == "CROUCH":
                if self.jump_elapsed >= 0.14:
                    self.jump_phase = "AIR"
                    self.jump_elapsed = 0.0
            elif self.jump_phase == "AIR":
                u = min(1.0, self.jump_elapsed / self.jump_air_dur)
                if self.state == "JUMP_DOWN":
                    self.jump_tx, self.jump_ty = self._get_bed_pos()
                self.cat_x = self.jump_sx + (self.jump_tx - self.jump_sx) * u
                linear_y = self.jump_sy + (self.jump_ty - self.jump_sy) * u
                arc_offset = 4.0 * self.jump_arc_h * u * (1.0 - u)
                self.cat_y = linear_y - arc_offset
                if u >= 1.0:
                    self.cat_x = self.jump_tx
                    self.cat_y = self.jump_ty
                    self.jump_phase = "LAND"
                    self.jump_elapsed = 0.0
                    if self.state == "JUMP_DOWN":
                        self.bed_squish_until = now + 0.18
            elif self.jump_phase == "LAND":
                if self.jump_elapsed >= 0.11:
                    if self.state == "JUMP_DOWN":
                        self._enter_sleep()
                    else:
                        self._start_sit(2.0, 4.8)

        elif self.state == "SLEEP":
            self.state_timer += dt
            bx, by = self._get_bed_pos()
            self.cat_x, self.cat_y = bx, by
            if now >= self.next_zzz_at:
                self._spawn_particle("Z")
                self.next_zzz_at = now + random.uniform(2.2, 3.8)
            # Only wake up spontaneously when NOT locked in bed and NOT waiting on typing!
            if (not self.stay_in_bed_locked) and (not self.sleep_from_typing) and self.state_timer >= self.sleep_self_dur:
                self._start_wake_and_jump_up()

    def _update_ghost_positions(self):
        if len(self.dash_trail) < 2:
            return
        # Ghost 0 sits 1 step behind cat; Ghost 1 sits 2 steps behind cat
        idx1 = max(0, len(self.dash_trail) - 2)
        idx2 = max(0, len(self.dash_trail) - 4)
        positions = [self.dash_trail[idx1], self.dash_trail[idx2]]
        # Atomic Z-order: main cat (topmost) -> ghost 0 (below cat) -> ghost 1 (below ghost 0) -> bed
        self._apply_window_geometry(force=not self.ghosts_visible)
        for i in (0, 1):
            gx, gy = positions[i]
            wx = int(round(gx - self.renderer.foot_px_x))
            wy = int(round(gy - self.renderer.foot_px_y))
            gw = self.ghost_wins[i]
            if not self.ghosts_visible:
                gw.deiconify()
            below_hwnd = self.hwnd if i == 0 else self.ghost_hwnds[0]
            move_window_win32(self.ghost_hwnds[i], wx, wy, self.renderer.win_w, self.renderer.win_h, insert_after=below_hwnd)
        set_window_z_after(self.bed_hwnd, self.ghost_hwnds[1])
        if not self.ghosts_visible:
            self.ghosts_visible = True

    def _select_sprite(self, now):
        if self.state == "DRAGGED":
            idx = int(self.drag_anim_phase) % 2
            return (f"drag_{idx}", [sp.DRAG_1 if idx == 0 else sp.DRAG_2], False)

        if self.state == "FREE_FALL":
            flip = not self.facing_right
            return ("jump_fall", [sp.JUMP_FALL_RIGHT], flip)

        if self.state == "FALL_LAND":
            flip = not self.facing_right
            return ("crouch", [sp.CROUCH_RIGHT], flip)

        if self.state == "SIT":
            tails = [sp.SIT_TAIL_LEFT, sp.SIT_TAIL_MID, sp.SIT_TAIL_RIGHT]
            ear = sp.SIT_EAR_TWITCH if self.ear_twitched else sp.SIT_EAR_NORMAL
            if now < self.pet_happy_until:
                eyes = sp.SIT_EYES_HAPPY
                ekey = "happy"
            elif self.blink_stage in ("HALF1", "HALF2"):
                eyes = sp.SIT_EYES_HALF
                ekey = "half"
            elif self.blink_stage == "CLOSED":
                eyes = sp.SIT_EYES_CLOSED
                ekey = "closed"
            elif self.glance_dir < 0:
                eyes = sp.SIT_EYES_LOOK_L
                ekey = "lookl"
            elif self.glance_dir > 0:
                eyes = sp.SIT_EYES_LOOK_R
                ekey = "lookr"
            else:
                eyes = sp.SIT_EYES_OPEN
                ekey = "open"
            key = f"sit_t{self.tail_idx}_e{int(self.ear_twitched)}_{ekey}"
            return (key, [tails[self.tail_idx], sp.SIT_BODY, ear, eyes], False)

        if self.state == "WALK":
            frames = [sp.WALK_1, sp.WALK_2, sp.WALK_3, sp.WALK_4]
            idx = int(self.walk_anim_phase) % 4
            return (f"walk_{idx}", [frames[idx]], self.facing_right)

        if self.state == "STRETCH":
            if self.state_timer < 0.28 or self.state_timer > self.state_duration - 0.24:
                return ("stretch_mid", [sp.STRETCH_MID], self.facing_right)
            return ("stretch_full", [sp.STRETCH_FULL], self.facing_right)

        if self.state == "GROOM":
            idx = int(self.state_timer / 0.36) % 2
            return (f"groom_{idx}", [sp.GROOM_1 if idx == 0 else sp.GROOM_2], False)

        if self.state == "WAKE_PEEK":
            return ("sleep_wake", [sp.SLEEP_WAKE], False)

        if self.state in ("JUMP_DOWN", "JUMP_UP"):
            flip = not self.facing_right
            if self.jump_phase in ("CROUCH", "LAND"):
                return ("crouch", [sp.CROUCH_RIGHT], flip)
            u = self.jump_elapsed / max(0.01, self.jump_air_dur)
            if u < 0.48:
                return ("jump_rise", [sp.JUMP_RISE_RIGHT], flip)
            return ("jump_fall", [sp.JUMP_FALL_RIGHT], flip)

        if self.state == "SLEEP":
            if now < self.pet_happy_until:
                return ("sleep_wake", [sp.SLEEP_WAKE], False)
            idx = int(self.state_timer / 1.55) % 2
            return (f"sleep_{idx}", [sp.SLEEP_1 if idx == 0 else sp.SLEEP_2], False)

        return ("sit_fallback", [sp.SIT_TAIL_MID, sp.SIT_BODY, sp.SIT_EAR_NORMAL, sp.SIT_EYES_OPEN], False)

    def _apply_bed_geometry(self, force=False):
        bx, by = self._get_bed_pos()
        wx = int(round(bx - self.renderer.bed_anchor_px_x))
        wy = int(round(by - self.renderer.bed_anchor_px_y))
        geom = (wx, wy, self.renderer.bed_win_w, self.renderer.bed_win_h)
        if (not force) and geom == self._last_bed_geom:
            return
        self._last_bed_geom = geom
        # Only bind directly below cat if both share the same Z-band; otherwise move without touching Z!
        same_band = (self._cat_z_state is not None and self._cat_z_state == self._bed_z_state)
        move_window_win32(self.bed_hwnd, *geom, insert_after=(self.hwnd if same_band else None))

    def _render_bed_frame(self, now, force=False):
        squished = now < self.bed_squish_until
        if force or squished != self._last_bed_squished:
            self._last_bed_squished = squished
            bimg = self.renderer.render_bed(squished=squished)
            self._current_bed_img = bimg
            self.bed_label.configure(image=bimg)

    def _apply_window_geometry(self, force=False):
        wx = int(round(self.cat_x - self.renderer.foot_px_x))
        wy = int(round(self.cat_y - self.renderer.foot_px_y))
        geom = (wx, wy, self.renderer.win_w, self.renderer.win_h)
        if (not force) and geom == self._last_cat_geom:
            return
        self._last_cat_geom = geom
        # Pure position update (SWP_NOZORDER) — _sync_z_order owns all Z-layer transitions!
        move_window_win32(self.hwnd, *geom, insert_after=None)

    def _render_current_frame(self):
        now = time.perf_counter()
        if self.state == "DASH_TO_BED":
            flip = not self.facing_right
            tk_img = self.renderer.render_dash_main(
                flip_x=flip, ux=self.dash_ux, uy=self.dash_uy, phase=self.dash_frame_idx
            )
        else:
            key, layers, flip = self._select_sprite(now)
            tk_img = self.renderer.render(key, layers, flip_x=flip, particles=self.particles)
        if tk_img is not self._current_tk_img:
            self._current_tk_img = tk_img
            self.label.configure(image=tk_img)

    def _tick(self):
        now = time.perf_counter()
        dt = min(0.05, max(0.001, now - self._last_tick))
        self._last_tick = now

        self._poll_agy_lifecycle(now)
        # Check if _poll_agy_lifecycle closed the root window
        try:
            if not self.root.winfo_exists():
                return
        except Exception:
            return

        self._poll_anchor_window(now)
        self._poll_visual_chatbox(now)
        self._poll_keyboard_activity(now)
        self._update_micro_animations(now)
        self._update_state(dt, now)

        if self.particles:
            self.particles = [p for p in self.particles if p.update(dt)]

        if not self.hidden_for_minimize:
            self._apply_window_geometry()
            self._apply_bed_geometry()
            self._sync_z_order(now)
            self._render_bed_frame(now)
            self._render_current_frame()

        self.root.after(16, self._tick)  # ~60 FPS!

    def run(self):
        self.root.mainloop()


def acquire_single_instance(replace=False):
    mutex = kernel32.CreateMutexW(None, False, PET_MUTEX_NAME)
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        if not replace:
            return None, None
        # Ask existing V2 instance to exit cleanly, then re-acquire
        ev = kernel32.OpenEventW(0x0002, False, PET_RELOAD_EVENT)
        if ev:
            kernel32.SetEvent(ev)
            kernel32.CloseHandle(ev)
        kernel32.CloseHandle(mutex)
        deadline = time.perf_counter() + 2.5
        while time.perf_counter() < deadline:
            time.sleep(0.15)
            mutex = kernel32.CreateMutexW(None, False, PET_MUTEX_NAME)
            if kernel32.GetLastError() != 183:
                break
            kernel32.CloseHandle(mutex)
            mutex = None
        if mutex is None:
            return None, None

    reload_ev = kernel32.CreateEventW(None, True, False, PET_RELOAD_EVENT)
    if reload_ev:
        kernel32.ResetEvent(reload_ev)
    return mutex, reload_ev


def show_info_box(title, text, async_popup=False):
    def _run():
        try:
            user32.MessageBoxW(0, str(text), str(title), 0x40)  # MB_ICONINFORMATION
        except Exception:
            pass
    if async_popup:
        import threading
        threading.Thread(target=_run, daemon=True).start()
    else:
        _run()


if __name__ == "__main__":
    args = set(sys.argv[1:])
    notify = "--notify" in args

    if "--disable-auto-sync" in args:
        set_auto_sync_enabled(False)
        if notify:
            show_info_box(
                "雪霁紫猫桌宠",
                "已关闭「雪霁紫猫」随 AGY 自动启停（开机静默守候已移除）。\n"
                "以后需要时仍可手动双击「启动紫猫桌宠.vbs」，或在右键菜单随时重新开启。",
            )
        sys.exit(0)

    if "--enable-auto-sync" in args and "--no-launch" in args:
        ok = set_auto_sync_enabled(True)
        if notify:
            show_info_box(
                "雪霁紫猫桌宠",
                "已开启随 AGY 自动启停！" if ok else "开启自动启停失败，请检查权限。",
            )
        sys.exit(0)

    follow_agy = "--follow-agy" in args
    replace_existing = "--replace" in args
    mtx, reload_ev = acquire_single_instance(replace=replace_existing)
    if mtx is None:
        if "--enable-auto-sync" in args:
            set_auto_sync_enabled(True)
            if notify:
                show_info_box(
                    "雪霁紫猫桌宠",
                    "已开启「雪霁紫猫」随 AGY 自动启停！\n\n"
                    "检测到桌面上还有旧版紫猫正在运行：\n"
                    "请先在旧版紫猫上右键点「退出」，再双击一次「启动紫猫桌宠.vbs」即可切换新版猫窝与飞窜特效！",
                )
        sys.exit(0)

    # Lock acquired first -> watcher sees pet is already active for this AGY session (zero race!)
    if "--enable-auto-sync" in args:
        set_auto_sync_enabled(True)
        if notify:
            show_info_box(
                "雪霁紫猫桌宠",
                "已开启「雪霁紫猫」随 AGY 自动启停！\n\n"
                "· 以后每次打开 AGY，紫猫和右下角猫窝会自动出现\n"
                "· 关闭 AGY 时，紫猫会自动保存位置并优雅退场\n"
                "· 随时可在紫猫或猫窝右键菜单取消勾选，或双击「关闭随AGY自动启停.vbs」关闭。",
                async_popup=True,
            )

    app = VioletCatPet(follow_agy_launch=follow_agy, reload_event_handle=reload_ev)
    app.run()
