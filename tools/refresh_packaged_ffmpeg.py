"""Refresh the encoder used by the frozen Wigglinde release."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

label, binary = sys.argv[1:]
root = Path.cwd().resolve()
original, portable, publish = (root / name for name in ("original", "portable", "publish"))
windows = label == "Windows_x64"
linux = label == "Linux_x64"
name = f"Wigglinde_1.1_{label}." + ("tar.gz" if linux else "zip")
original_archive = original / name
plan = json.loads((root / ".github/ffmpeg-refresh-release.json").read_text(encoding="utf-8"))

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def unpack(src, dest):
    if linux:
        with tarfile.open(src) as archive:
            archive.extractall(dest, filter="data")
        return
    with zipfile.ZipFile(src) as archive:
        for member in archive.infolist():
            p = PurePosixPath(member.filename.replace("\\", "/"))
            if not p.parts or p.parts[0] not in {"Wigglinde", "__MACOSX"} or ".." in p.parts or ":" in member.filename:
                raise RuntimeError(f"Unexpected archive path: {member.filename}")
        if windows:
            archive.extractall(dest)
    if not windows:
        subprocess.run(["ditto", "-x", "-k", src, dest], check=True)

def inventory(folder):
    result = {}
    for item in folder.rglob("*"):
        if item.is_symlink():
            result[item.relative_to(folder)] = ("link", item.readlink().as_posix())
        elif item.is_file():
            result[item.relative_to(folder)] = ("file", digest(item))
    return result

assert "sha256:" + digest(original_archive) == plan["assets"][name]
portable.mkdir()
publish.mkdir()
unpack(original_archive, portable)
app = portable / "Wigglinde"
bundle = app / "Wigglinde.app"
if not (linux or windows):
    subprocess.run(["codesign", "--verify", "--deep", "--strict", bundle], check=True)
before = inventory(app)
matches = {candidate.resolve() for candidate in app.glob("**/imageio_ffmpeg/binaries/ffmpeg-*")
           if candidate.is_file() and (not windows or candidate.suffix == ".exe")}
assert len(matches) == 1, matches
target = matches.pop()
assert target.is_relative_to(app)
old = subprocess.check_output([target, "-version"], text=True).splitlines()[0]
assert re.search(r"\bn?7\.[01](?:\.|\s|-)", old), old
shutil.copyfile(Path(binary).resolve(), target)
version = subprocess.check_output([target, "-version"], text=True)
assert re.search(r"\bn?9\.1(?:\s|-|$)", version.splitlines()[0]), version.splitlines()[0]
assert " zscale " in subprocess.check_output([target, "-filters"], text=True)
assert " libx264 " in subprocess.check_output([target, "-encoders"], text=True)
notices = app / "licenses"
notices.mkdir(exist_ok=True)
(notices / "FFmpeg-build.txt").write_text(version, encoding="utf-8", newline="\n")
source = (
    "FFmpeg 9.1, source revision 74e4393595cf2b5857f0da925c4e0dd74ea306e5.\n"
    "Source: https://github.com/FFmpeg/FFmpeg/commit/74e4393595cf2b5857f0da925c4e0dd74ea306e5\n"
    "The executable path from the previous package is retained for its existing loader.\n"
)
if windows:
    source += "Windows build and distribution notices: https://github.com/GyanD/codexffmpeg/releases/tag/9.1\n"
else:
    source += ("Built from pinned FFmpeg, x264 and zimg sources. "
               "The corresponding sources are included in FFmpeg-9.1-sources.tar.gz.\n")
    shutil.copyfile(root / "build" / "native-media" / "sources.tar.gz", notices / "FFmpeg-9.1-sources.tar.gz")
(notices / "FFmpeg-source.txt").write_text(source, encoding="utf-8", newline="\n")
if not (linux or windows):
    subprocess.run(["codesign", "--force", "--sign", "-", target], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", bundle], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", bundle], check=True)
after = inventory(app)
permitted = {target.relative_to(app), *(item.relative_to(app) for item in notices.glob("FFmpeg-*"))}
if not (linux or windows):
    permitted |= {Path("Wigglinde.app/Contents/MacOS/Wigglinde"),
                  Path("Wigglinde.app/Contents/_CodeSignature/CodeResources")}
assert before.keys() <= after.keys(), "Some package files were lost"
unexpected = {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)} - permitted
assert not unexpected, sorted(unexpected)

result = publish / name
if linux:
    subprocess.run(["tar", "-czf", result, "-C", portable, "Wigglinde"], check=True)
elif windows:
    shutil.make_archive(str(result.with_suffix("")), "zip", portable, "Wigglinde")
else:
    subprocess.run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", app, result], check=True)

report = root / "report" / "self-test.json"
report.parent.mkdir()
with tempfile.TemporaryDirectory(prefix="Wigglinde-refresh-") as directory:
    clean = Path(directory)
    unpack(result, clean)
    actual = clean / "Wigglinde"
    assert inventory(actual) == after, "Repack changed the checked files"
    if not (linux or windows):
        subprocess.run(["codesign", "--verify", "--deep", "--strict", actual / "Wigglinde.app"], check=True)
    executable = actual / ("Wigglinde" if linux else "Wigglinde.exe" if windows
                           else "Wigglinde.app/Contents/MacOS/Wigglinde")
    prefix = ["xvfb-run", "-a"] if linux else []
    subprocess.run([*prefix, executable, "--self-test", report], check=True, timeout=600)
checked = json.loads(report.read_text(encoding="utf-8"))
assert checked["status"] == "passed"
assert all(item["status"] == "passed" for item in checked["formats"])
assert any(item["output"].endswith(".mp4") for item in checked["formats"])
print(f"{name}: {old} -> {version.splitlines()[0]}; SHA-256 {digest(result)}")
