"""Refreeze only the application changes against this version's shipped modules."""
import importlib.util
import json
import os
from pathlib import Path
import sys
from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.config import CONF

target = Path(os.environ["DIALOG_EXECUTABLE"])
root = Path(os.environ["GITHUB_WORKSPACE"])
plan = json.loads((root / ".github/dialog-maintenance/plan.json").read_text())
app = plan["program"]
original = CArchiveReader(str(target))
archive = original.open_embedded_archive("PYZ.pyz")
entries, code = [], {}
for name, (kind, offset, length) in archive.toc.items():
    if name in plan["modules"]:
        continue
    source = "-" if kind == 3 else "__init__.py" if kind == 1 else "module.py"
    entries.append((name, source, "PYMODULE"))
    if kind != 3:
        code[name] = archive.extract(name)
for name, path in plan["modules"].items():
    source = root / path
    entries.append((name, str(source), "PYMODULE"))
    code[name] = compile(source.read_bytes(), name.replace(".", "/") + ".py", "exec")
for name in ("tkinter.simpledialog", "tkinter.dialog"):
    if name not in code:
        source = Path(importlib.util.find_spec(name).origin)
        entries.append((name, str(source), "PYMODULE"))
        code[name] = compile(source.read_bytes(), name.replace(".", "/") + ".py", "exec")
CONF.setdefault("code_cache", {})[id(entries)] = code
pyz = PYZ(entries)
hooks = []
cache = root / "build/dialog-hooks"
cache.mkdir(parents=True, exist_ok=True)
for name, item in original.toc.items():
    if item[-1] == "s" and name != "pyiboot01_bootstrap":
        path = cache / (name + ".pyc")
        path.write_bytes(importlib.util.MAGIC_NUMBER + b"\0" * 12 + original.extract(name))
        hooks.append((name, str(path), "PYSOURCE"))
options = {}
if sys.platform == "win32":
    options["icon"] = str(next(p for p in (root / "assets").glob("*.ico") if p.stem.lower() == app.lower()))
    from PyInstaller.utils.win32.versioninfo import read_version_info_from_executable
    import pefile
    with pefile.PE(str(target)) as pe:
        if hasattr(pe, "VS_FIXEDFILEINFO"):
            options["version"] = read_version_info_from_executable(str(target))
contents = next((p.split(" ", 1)[1] for p in original.options if p.startswith("pyi-contents-directory ")), ".")
remaining = [(p, "", "OPTION") for p in original.options if not p.startswith("pyi-contents-directory ")]
exe = EXE(pyz, hooks, remaining, exclude_binaries=True, name=app, console=False,
          debug=False, strip=False, upx=False, contents_directory=contents, **options)
coll = COLLECT(exe, [], name=app, strip=False, upx=False)
