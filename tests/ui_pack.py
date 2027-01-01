from pathlib import Path
import sys,shutil,zipfile,json,os
from ui_evidence import identity, filename, describe
app,version,source=sys.argv[1:4]
mode, = sys.argv[4:] or ['probe']
build=identity(app,version,mode)
dest=Path("ui-package")
dest.mkdir(exist_ok=True)
zipname=dest/filename(build)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from portable_layout import install, verify
if source=='portable':
    base=Path('portable')/app
    for name in ['BUILD_INFO.json','build-info.json']:
        p=base/name
        if p.is_file():
            obj=json.loads(p.read_text(encoding='utf-8-sig'))
            obj.update(version=version,source_commit=os.environ['GITHUB_SHA'],test_build=True)
            p.write_text(json.dumps(obj,indent=2),encoding='utf-8')
    # Include only tracked files from the tested revision in the source snapshot.
    import subprocess
    snapshot = base / "source"
    if snapshot.is_dir():
        shutil.rmtree(snapshot)
    snapshot.mkdir()
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode("utf-8")
    for item in tracked.strip(chr(0)).split(chr(0)):
        path = Path(item)
        if path.parts[0] not in {"src", "tests", "docs", "scripts", "assets", "tools", "licenses"} and (
                len(path.parts) > 1 or path.name.startswith(".")):
            continue
        if path.is_file():
            destination = snapshot / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, destination)
    install(base)
    with zipfile.ZipFile(zipname,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        for file in base.rglob('*'):
            if file.is_file():z.write(file,file.relative_to(base.parent))
    shutil.rmtree(base)
else:
    original,=Path().glob(source)
    shutil.copyfile(original,zipname)
verify(zipname)
manifest=describe(zipname,build)
(dest/'build.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
sha=manifest['archive_sha256']
print('BUILD_IDENTITY',json.dumps(manifest))
print('PACKAGE',zipname,zipname.stat().st_size,sha)
(dest/'SHA256SUMS.txt').write_text(f'{sha}  {zipname.name}\n',encoding='ascii')
