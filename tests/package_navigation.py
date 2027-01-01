"""Check the packaged Wigglinde controls without dispatching an inference job."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
import traceback

sys.path.insert(0, os.environ["NAVIGATION_SUPPORT"])
from wheel_timing import build, load_shipped
from ui_display import info, scale, u
from keyboard_navigation import cycle, key, settle, visible


def check_devices(root, dpi, lang):
    """Measure every adapter as drawn, also when the panel hides the menu edge."""
    from tkinter import font
    menu, = [item for item in root.controls
             if hasattr(item, "_dropdown_menu") and item.cget("variable") is root.device]
    label = menu._text_label
    choices = tuple(root.adapters)
    assert tuple(menu.cget("values")) == choices and "CPU" in choices
    original = menu.get()
    bounds = (menu.winfo_x(), menu.winfo_y(), menu.winfo_width(), menu.winfo_height())
    face = font.Font(root=root, font=label.cget("font"))
    measurements = []
    try:
        for value in choices:
            root.device.set(value)
            settle(root, .12)
            visible(menu)
            assert menu.get() == label.cget("text") == value
            assert bounds == (menu.winfo_x(), menu.winfo_y(), menu.winfo_width(), menu.winfo_height())
            width = label.winfo_width() - 6
            needed = face.measure(value)
            wrap = label.winfo_pixels(label.cget("wraplength"))
            lines = int(label.cget("height")) or 1
            print("DEVICE LABEL", dpi, lang, value, bounds, width, needed, lines, flush=True)
            assert width > 0 and label.winfo_height() >= face.metrics("linespace") * lines
            assert label.winfo_reqwidth() <= label.winfo_width()
            if needed > width:
                assert lines > 1 and 0 < wrap <= width
                # Ask the same Tk renderer for the unconstrained wrapped height.
                test = label.__class__(root, text=value, font=label.cget("font"),
                                       wraplength=wrap, padx=0, pady=0, bd=0, highlightthickness=0)
                try:
                    assert test.winfo_reqheight() <= label.winfo_height()
                finally:
                    test.destroy()
            measurements.append([needed, width])
    finally:
        root.device.set(original)
        settle(root, .12)
    assert menu.get() == original
    print("DEVICE FIT", dpi, lang, *bounds[2:], json.dumps(measurements, separators=(",", ":")), flush=True)


def check(folder, dpi, lang):
    load_shipped()
    import tkinter as tk
    from wigglinde.app import WigglindeApp
    from wigglinde.app_dialogs import ActionDialog
    from wigglinde.i18n import tr
    (folder/"settings.json").write_text(json.dumps({"language":lang}),encoding="utf8")
    root = WigglindeApp(folder)
    errors = []
    root.report_callback_exception = lambda *e: errors.append("".join(traceback.format_exception(*e)))
    try:
        settle(root,.6)
        prefix = f"{dpi}-{lang}"
        assert u.GetDpiForWindow(ctypes.c_void_p(root.winfo_id()))==dpi and root.locale==lang
        assert root.focus_displayof() is not None
        check_devices(root, dpi, lang)
        from control_states import check_states
        # Exercise the five inputs of the shipped application. Change only
        # the disposable session, then restore it before testing traversal.
        assert root.standard.get() and root._kind()=="MP4"
        fields = (root.file_entry, root.folder_entry, root.own_entry,
                  root.duration_entry, root.cycles_entry)
        initial = tuple(field.get() for field in fields)
        root.standard.set(False)
        root._dependencies()
        settle(root,.2)
        try:
            for i, field in enumerate(fields):
                check_states(field, field._entry, f"Wigglinde-{prefix}-field{i}", 0)
        finally:
            root.standard.set(True)
            root._dependencies()
            settle(root,.2)
        assert initial == tuple(field.get() for field in fields)
        assert root.own_entry.cget("state") == "disabled" and not errors
        def walk(label, first):
            path = cycle(root, first, prefix+"-"+label)
            expected = {getattr(w, "_entry", w) for w in root.controls+[root.stop]
                        if w.winfo_viewable() and str(w.cget("state"))!="disabled"}
            assert set(path)==expected, (label,expected-set(path),set(path)-expected)
            return path
        empty = walk("empty",root.file_entry._entry)
        assert all(w not in empty for w in (root.start,root.stop,root.diagnose_button,root.own_entry._entry))
        picker, = root.file_entry.master.grid_slaves(row=0,column=2)
        visible(picker)
        assert picker.cget("text")==root.tr("choose")
        rect = [picker.winfo_rootx()-root.winfo_rootx(),picker.winfo_rooty()-root.winfo_rooty(),
                picker.winfo_width(),picker.winfo_height()]
        Path("picker-"+prefix+".json").write_text(json.dumps(dict(
            digest=build["exe_sha256"], client=[root.winfo_width(),root.winfo_height()],
            label=picker.cget("text"), rect=rect)),encoding="utf8")
        root.input_file.set(str(folder/"missing.png"))
        settle(root,.12)
        first = root.start
        normal = walk("single",root.file_entry._entry)
        assert root.diagnose_button in normal and first in normal
        mapped = []
        def record(event):
            if isinstance(event.widget,ActionDialog):
                mapped.append(str(event.widget))
        root.bind_all("<Map>",record,add="+")
        returned = []
        for index,symbol in enumerate(("Return","KP_Enter","space"),1):
            # CTkButton.focus_set redirects to its label. Traverse to the
            # frame bound to the real keyboard actions instead.
            root.file_entry._entry.focus_set()
            for _ in range(normal.index(first)):
                key(root,"Tab")
            settle(root,.12)
            assert root.focus_get() is first
            closed, elapsed = [], []
            def on_focus(event):
                if closed and not elapsed:
                    elapsed.append(round(1000*(monotonic()-closed[0]),1))
            def dismiss():
                dialogs = [w for w in root.winfo_children() if isinstance(w,ActionDialog)]
                try:
                    dialog, = dialogs
                    assert dialog.winfo_viewable() and root.focus_get().winfo_toplevel() is dialog
                    assert dialog.title()=="Wigglinde" and dialog.message==tr(lang,"bad_file"), dialog.message
                    closed.append(monotonic())
                    root.focus_get().event_generate("<KeyPress-Escape>")
                    assert not dialog.winfo_exists()
                finally:
                    for dialog in dialogs:
                        if dialog.winfo_exists():
                            dialog.destroy()
            root.after(450,dismiss)
            binding = tk.Misc.bind(first,"<FocusIn>",on_focus,add="+")
            try:
                key(root,symbol)
                settle(root,.55)
            finally:
                tk.Misc.unbind(first,"<FocusIn>",binding)
            assert len(elapsed)==1, (symbol, closed, elapsed)
            print("FOCUS RETURN MS",prefix,symbol,elapsed[0],flush=True)
            assert not errors, errors
            assert len(mapped)==index and len(closed)==1 and not root.running
            print("RETURN TARGET",prefix,symbol,root.focus_get(),first,flush=True)
            returned.append(root.focus_get() is first)
        root.running = True
        root._set_busy(True)
        key(root,"Tab")
        settle(root,.12)
        for shift in (False,True):
            key(root,"Tab",shift)
            assert root.focus_get() is root.stop, root.focus_get()
            visible(root.stop)
        assert all(str(w.cget("state"))=="disabled" for w in root.controls)
        key(root,"space")
        assert root.cancel_event.is_set() and root.stop.cget("state")=="disabled"
        root.running = False
        root._set_busy(False)
        assert walk("restored",root.file_entry._entry)==normal
        assert not errors, errors
        assert all(returned), returned
    finally:
        root.destroy()


if __name__=="__main__":
    assert __debug__ and not os.getenv("GH_TOKEN")
    assert build["app"]=="Wigglinde" and build["mode"]=="regular"
    if len(sys.argv)==3:
        with TemporaryDirectory() as folder:
            check(Path(folder),int(sys.argv[1]),sys.argv[2])
        print("NAVIGATION OK",*sys.argv[1:],build["exe_sha256"],flush=True)
    else:
        failures = []
        try:
            for dpi in (96,120,144):
                scale(dpi)
                assert info()[:2]==(1920,1080)
                for lang in ("de","en"):
                    result=subprocess.run([sys.executable,"-B",__file__,str(dpi),lang],timeout=70)
                    if result.returncode:
                        failures.append((dpi,lang))
        finally:
            scale(96)
        assert not failures, failures
