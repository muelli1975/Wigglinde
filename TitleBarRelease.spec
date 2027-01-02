# Rebuild the frozen application code against the released native runtime.
from pathlib import Path
import importlib.util
import sys

from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.config import CONF

root = Path(SPECPATH).resolve()
target = root / 'portable/Wigglinde'
base = target / ('Wigglinde.exe' if sys.platform == 'win32' else 'Wigglinde.app/Contents/MacOS/Wigglinde' if sys.platform == 'darwin' else 'Wigglinde')
original = CArchiveReader(str(base))
previous = original.open_embedded_archive('PYZ.pyz')
entries, code = [], {}
for name, item in previous.toc.items():
    if name == 'wigglinde' or name.startswith('wigglinde.'):
        continue
    kind = item[0]
    source = '-' if kind == 3 else ('__init__.py' if kind == 1 else 'module.py')
    entries.append((name, source, 'PYMODULE'))
    if kind != 3:
        code[name] = previous.extract(name)

for path in sorted((root / 'src/wigglinde').rglob('*.py')):
    relative = path.relative_to(root / 'src').with_suffix('')
    parts = relative.parts[:-1] if relative.name == '__init__' else relative.parts
    name = '.'.join(parts)
    entries.append((name, str(path), 'PYMODULE'))
    code[name] = compile(path.read_bytes(), relative.as_posix() + '.py', 'exec', optimize=0)

# The common controls draw bitmap indicators with the bundled Pillow runtime.
modules = ['tkinter.simpledialog', 'tkinter.dialog']
if 'PIL.ImageDraw' not in code:
    import PIL
    if PIL.__version__ not in code['PIL._version'].co_consts:
        raise ValueError('Pillow must match the packaged runtime')
    modules.extend(['PIL.ImageDraw', 'PIL.ImageColor', 'PIL.ImageFont'])
    if importlib.util.find_spec('PIL.ImageText'):
        modules.append('PIL.ImageText')
for module in modules:
    if module not in code:
        source = Path(importlib.util.find_spec(module).origin)
        entries.append((module, str(source), 'PYMODULE'))
        code[module] = compile(source.read_bytes(), module.replace('.', '/') + '.py', 'exec')

CONF.setdefault('code_cache', {})[id(entries)] = code
pyz = PYZ(entries)
hook_dir = root / 'build/title-bar-hooks'
hook_dir.mkdir(parents=True, exist_ok=True)
hooks = []
for name, item in original.toc.items():
    if item[-1] == 's' and name not in {'pyiboot01_bootstrap', 'launch'}:
        path = hook_dir / (name + '.pyc')
        path.write_bytes(importlib.util.MAGIC_NUMBER + b'\0' * 12 + original.extract(name))
        hooks.append((name, str(path), 'PYSOURCE'))
exe = EXE(pyz, hooks, [('launch', str(root / 'launch.py'), 'PYSOURCE')], [],
          exclude_binaries=True, name='Wigglinde', console=False, debug=False,
          strip=False, upx=False, bootloader_ignore_signals=False,
          icon=str(root / 'assets/wigglinde.ico') if sys.platform == 'win32' else None,
          contents_directory='_internal')
coll = COLLECT(exe, [], name='Wigglinde', strip=False, upx=False)
