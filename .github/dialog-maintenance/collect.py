"""Collect the newly tested archives and only the release's existing checksum artifacts."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile

plan = json.loads(Path(sys.argv[1]).read_text())
folder = Path("packages")
folder.mkdir()
archives = sorted(name for name in plan["assets"] if name.endswith((".zip", ".tar.gz")))
rows = []
for name in archives:
    candidates = list(Path("checked").rglob(name))
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one checked copy of {name}, found {len(candidates)}")
    archive = folder / name
    shutil.move(candidates[0], archive)
    if name.endswith(".zip"):
        with zipfile.ZipFile(archive) as source:
            names = source.namelist()
    else:
        with tarfile.open(archive, "r:gz") as source:
            names = source.getnames()
    app = name.split("_")[0]
    paths = [path.removeprefix("./") for path in names if not path.startswith("__MACOSX/")]
    if not any(path in (f"{app}/{app}", f"{app}/{app}.exe", f"{app}/{app}.app/Contents/MacOS/{app}") for path in paths):
        raise RuntimeError(f"Missing portable application entry in {name}")
    with archive.open("rb") as stream:
        row = f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {name}\n"
    rows.append(row)
    if name + ".sha256" in plan["assets"] or "BUILD_CHECKS.json" in plan["assets"]:
        (folder / (name + ".sha256")).write_text(row, encoding="ascii")
if "SHA256SUMS.txt" in plan["assets"]:
    (folder / "SHA256SUMS.txt").write_text("".join(rows), encoding="ascii")
if "BUILD_CHECKS.json" in plan["assets"]:
    output = subprocess.check_output([sys.executable, "scripts/verify_release_packages.py", folder], text=True)
    records = {str(p): json.loads(p.read_bytes()) for p in Path("checked").rglob("*.json")}
    records["archives"] = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
    if len(records["archives"]) != len(archives):
        raise RuntimeError("Archive verification report is incomplete")
    records["source_commit"] = os.environ["GITHUB_SHA"]
    records["build_url"] = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    (folder / "BUILD_CHECKS.json").write_text(json.dumps(records, indent=2) + "\n")
    for p in folder.glob("*.sha256"):
        if p.name not in plan["assets"]:
            p.unlink()
