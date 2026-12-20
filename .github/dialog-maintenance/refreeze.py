"""Rebuild the GUI in a digest-verified portable release, then smoke-test its archive."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.loader.pyimod01_archive import ArchiveReadError
from PyInstaller.archive.readers import NotAnArchiveError

ROOT = Path.cwd()
MAINT = ROOT / ".github/dialog-maintenance"
plan = json.loads((MAINT / "plan.json").read_text())
app, name = plan["program"], sys.argv[1]
mac = sys.platform == "darwin"
windows = sys.platform == "win32"

def run(*args, **kwargs):
    subprocess.run([str(x) for x in args], check=True, **kwargs)

def unpack(path, directory):
    directory.mkdir()
    if name.endswith(".tar.gz"):
        with tarfile.open(path) as tf:
            tf.extractall(directory, filter="data")
    elif mac:
        run("ditto", "-x", "-k", path, directory)
    else:
        with zipfile.ZipFile(path) as z:
            z.extractall(directory)

def smoke(path, report):
    prefix = ["xvfb-run", "-a"] if sys.platform.startswith("linux") else []
    if app == "AnaChroma":
        run(*prefix, path, "--smoke-test", cwd=path.parent, timeout=160)
    elif app in {"Wigglinde", "TransCora"}:
        run(*prefix, path, "--self-test", report, cwd=path.parent, timeout=600)
        result = json.loads(report.read_bytes())
        assert result.get("ok") or result.get("status") == "passed", result
    else:
        with subprocess.Popen([*prefix, str(path)], cwd=path.parent) as proc:
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.terminate()
            else:
                raise RuntimeError(f"Native GUI exited during startup: {proc.returncode}")

def sources(package):
    source = next((p for p in package.iterdir() if p.name.lower()=="source" and p.is_dir()), None)
    if source is not None:
        if app == "StereoFine" and (ROOT/"scripts/package_source.py").exists():
            run(sys.executable, ROOT/"scripts/package_source.py", source)
        else:
            for rel in plan["source_updates"]:
                dest = source / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(subprocess.check_output(["git", "show", "HEAD:"+rel]))
    for p in [package/"build-info.json",package/"BUILD_INFO.json"]:
        if p.exists():
            data=json.loads(p.read_bytes())
            if "commit" in data:
                data["commit"] = os.environ["GITHUB_SHA"]
                p.write_text(json.dumps(data,indent=2)+"\n")
            break

def executables(package):
    candidates = [package/(app+".exe" if windows else app), package/(app+".app")/"Contents/MacOS"/app]
    return [p for p in candidates if p.is_file()]

def verify_binary(path):
    archive = CArchiveReader(str(path)).open_embedded_archive("PYZ.pyz")
    for module, rel in plan["modules"].items():
        fresh = compile((ROOT/rel).read_bytes(), module+".py", "exec")
        def fingerprint(code):
            import types
            return code.co_code, code.co_names, code.co_varnames, tuple(fingerprint(v) if isinstance(v,types.CodeType) else v for v in code.co_consts)
        assert fingerprint(archive.extract(module)) == fingerprint(fresh), module

def main():
    archive = ROOT/name
    run("gh","release","download",plan["tag"],"--pattern",name,"--dir",ROOT)
    with archive.open("rb") as f:
        assert "sha256:"+hashlib.file_digest(f,"sha256").hexdigest() == plan["assets"][name]
    stage=ROOT/"stage"
    unpack(archive,stage)
    archive.unlink()
    package=stage/app
    paths=executables(package)
    assert paths, list(stage.iterdir())
    frozen=[]
    for p in paths:
        try:
            CArchiveReader(str(p)).open_embedded_archive("PYZ.pyz")
        except (ArchiveReadError,NotAnArchiveError):
            continue
        if p.resolve() not in frozen:
            frozen.append(p.resolve())
    assert frozen, paths
    os.environ["DIALOG_EXECUTABLE"]=str(frozen[0])
    run(sys.executable,"-m","PyInstaller","--clean","--noconfirm","--distpath",ROOT/"frozen",MAINT/"dialog_release.spec")
    built = ROOT/"frozen"/app/(app+".exe" if windows else app)
    verify_binary(built)
    for path in frozen:
        shutil.copy2(built,path)
    sources(package)
    bundle=package/(app+".app")
    if mac and bundle.is_dir():
        run("codesign","--force","--sign","-",bundle)
        run("codesign","--verify","--deep","--strict",bundle)
    release=ROOT/"dialog-release"
    release.mkdir()
    out=release/name
    if name.endswith(".tar.gz"):
        run("tar","-czf",out,"-C",stage,app)
    elif mac:
        run("ditto","-c","-k","--sequesterRsrc","--keepParent",package,out)
    else:
        with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for p in sorted(package.rglob("*")):
                z.write(p,p.relative_to(stage))
    relative=[p.relative_to(package) for p in frozen]
    shutil.rmtree(stage)
    check=ROOT/"extracted package"
    unpack(out,check)
    for rel in relative:
        verify_binary(check/app/rel)
    if mac and (check/app/bundle.name).is_dir():
        run("codesign","--verify","--deep","--strict",check/app/bundle.name)
    smoke(executables(check/app)[-1],ROOT/"dialog-smoke.json")

if __name__ == "__main__":
    main()
