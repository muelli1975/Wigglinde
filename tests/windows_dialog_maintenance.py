"""Exercise the application dialogs and compare native Windows title icons."""
import sys
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
from wigglinde import app_dialogs as dialogs
ICON = ROOT / 'assets' / 'wigglinde.ico'

def assert_dark_caption(window):
    """Sample the visible native caption after Windows finishes painting it."""
    import ctypes
    from ctypes import wintypes
    import time
    window.lift()
    window.update()
    user = ctypes.WinDLL('user32')
    hwnd = wintypes.HWND(int(window.tk.call('wm', 'frame', window._w), 0))
    user.SetForegroundWindow(hwnd)
    for _ in range(12):
        window.update()
        time.sleep(.04)
    rect = wintypes.RECT()
    assert user.GetWindowRect(hwnd, ctypes.byref(rect))
    y = (rect.top + window.winfo_rooty()) // 2
    user.GetDC.restype = wintypes.HDC
    dc = user.GetDC(None)
    assert dc
    try:
        gdi = ctypes.WinDLL('gdi32')
        gdi.GetPixel.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
        gdi.GetPixel.restype = wintypes.DWORD
        colors = [gdi.GetPixel(dc, rect.left + (rect.right-rect.left)*pct//100, y)
                  for pct in range(45, 70)]
        assert all(rgb != 0xffffffff for rgb in colors)
        assert sum(max(rgb & 255, (rgb >> 8) & 255, (rgb >> 16) & 255) <= 64
                   for rgb in colors) > len(colors)//2, colors
    finally:
        user.ReleaseDC(None, wintypes.HDC(dc))

def check_opening(window, icon_path):
    """Check the opening frame and repeat after CTk's delayed icon timer."""
    import sys
    if sys.platform != 'win32':
        return
    import ctypes
    from ctypes import wintypes
    import tkinter as tk

    user = ctypes.windll.user32
    gdi = ctypes.windll.gdi32
    class IconInfo(ctypes.Structure):
        _fields_ = [('icon', wintypes.BOOL), ('x', wintypes.DWORD), ('y', wintypes.DWORD),
                    ('mask', wintypes.HBITMAP), ('color', wintypes.HBITMAP)]
    user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.SendMessageW.restype = ctypes.c_ssize_t
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(IconInfo)]
    gdi.GetBitmapBits.argtypes = [wintypes.HBITMAP, wintypes.LONG, ctypes.c_void_p]
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]

    def pixels(widget, size):
        frame = int(str(widget.tk.call('wm', 'frame', widget)), 0)
        handle = user.SendMessageW(frame, 0x7f, size, 0)  # WM_GETICON
        info = IconInfo()
        assert handle and user.GetIconInfo(handle, ctypes.byref(info)), 'Missing window icon'
        try:
            count = gdi.GetBitmapBits(info.color, 0, None)
            assert count > 0
            bits = ctypes.create_string_buffer(count)
            assert gdi.GetBitmapBits(info.color, count, bits) == count
            return bits.raw
        finally:
            gdi.DeleteObject(info.color)
            gdi.DeleteObject(info.mask)

    window.update_idletasks()
    first_geometry = window.geometry()
    first_icons = [pixels(window, i) for i in (0, 1)]
    reference = tk.Toplevel(window.master)
    reference.withdraw()
    try:
        reference.iconbitmap(str(icon_path))
        assert first_icons == [pixels(reference, i) for i in (0, 1)], 'Wrong opening icon'
    finally:
        reference.destroy()
    elapsed = tk.BooleanVar(window, False)
    window.after(350, lambda: elapsed.set(True))
    window.wait_variable(elapsed)
    assert window.geometry() == first_geometry, (window.geometry(), first_geometry)
    assert [pixels(window, i) for i in (0, 1)] == first_icons, 'Icon changed after opening'




def press_key(widget, key):
    """Send an actual Windows Enter, keypad Enter or Escape to the focused control."""
    import time
    root = widget._root()
    widget.focus_force()
    root.update()
    if sys.platform != 'win32':
        widget.event_generate(key)
        root.update()
        return
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL('user32')
    user.GetFocus.restype = wintypes.HWND
    hwnd = user.GetFocus()
    assert hwnd, (key, root.focus_get())
    vk = 27 if key == '<Escape>' else 13
    scan = user.MapVirtualKeyW(vk, 0)
    bits = 1 | (scan << 16) | ((key == '<KP_Enter>') << 24)
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    assert user.PostMessageW(hwnd, 0x0100, vk, bits)
    assert user.PostMessageW(hwnd, 0x0101, vk, bits | 0xc0000000)
    for _ in range(10):
        root.update()
        time.sleep(.01)


def check_actions(dialog, cancel, accept):
    dialog.update_idletasks()
    left, right = cancel.winfo_rootx(), accept.winfo_rootx()
    assert left + cancel.winfo_width() <= right
    assert cancel.winfo_rooty() == accept.winfo_rooty()
    assert left >= dialog.winfo_rootx()
    assert right + accept.winfo_width() <= dialog.winfo_rootx() + dialog.winfo_width()
    assert cancel.winfo_height() > 0 and accept.winfo_height() > 0

def test_messages():
    root = tk.Tk()
    root.app_dir = ROOT
    root.update()
    try:
        for scaling in (1, 1.25, 1.5):
            root.tk.call('tk', 'scaling', scaling * 96 / 72)
            for lang in ('de', 'en'):
                for key, approve in [('<Return>',False), ('<KP_Enter>',True), ('<Escape>',False)]:
                    def drive(dialog, window):
                        dialog.update()
                        check_opening(dialog, ICON)
                        if sys.platform == 'win32':
                            assert_dark_caption(dialog)
                        cancel = dialog.initial_focus
                        accept = cancel.master.children['accept']
                        check_actions(dialog, cancel, accept)
                        assert cancel['text'] == ('Cancel' if lang == 'en' else 'Abbrechen')
                        assert accept['text'] == ('Save' if lang == 'en' else 'Speichern')
                        button = accept if approve or key == '<Escape>' else cancel
                        press_key(button, key)
                        assert not dialog.winfo_exists(), (lang, scaling, key, root.focus_get())
                    with patch.object(dialogs.ActionDialog, 'wait_window', drive):
                        result = dialogs.askyesno('Test', 'Model component ' * 14, parent=root,
                                                  language=lang, action=('Speichern','Save'))
                        assert result == approve, (lang, scaling, key, result)
    finally:
        root.destroy()


def test_application_window():
    pass

if __name__ == '__main__':
    test_messages()
    test_application_window()
