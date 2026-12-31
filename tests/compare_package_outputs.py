"""Compare the same deterministic LAS2-H and IGEV++ scenes from both ZIPs."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from PIL import Image


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def frames(path, ffmpeg):
    if path.suffix==".mp4":
        run = subprocess.run([ffmpeg,"-hide_banner","-nostdin","-i",path,
            "-vf","showinfo","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-"],
            capture_output=True,timeout=60,check=True)
        stamps = re.findall(rb"\bpts_time:\s*([0-9.e+-]+)",run.stderr)
        size = 320*160*3
        assert len(stamps)>1 and len(run.stdout)==len(stamps)*size
        return [(float(t),hashlib.sha256(run.stdout[i*size:(i+1)*size]).hexdigest())
                for i,t in enumerate(stamps)]
    with Image.open(path) as image:
        result = []
        for i in range(getattr(image,"n_frames",1)):
            image.seek(i)
            image.load()
            # A palette change can affect every colour while leaving the indices untouched.
            pixels = image.convert("RGBA") if path.suffix in (".gif", ".avif") else image
            result.append((image.size,image.mode,image.info.get("duration"),image.info.get("timestamp"),
                           hashlib.sha256(pixels.tobytes()).hexdigest()))
        if path.suffix in (".gif",".avif"):
            assert len(result)>1 and all(row[2] for row in result)
        return result


def collect(label,desktop,root):
    spec = desktop["spec"][label]
    (archive,checksum), = spec["files"]
    assert digest(Path(archive))==checksum
    binary = root/"Wigglinde"/"Wigglinde.exe"
    with zipfile.ZipFile(archive) as package:
        package.extractall(root)
    measured, = [item for item in desktop["measurements"] if item["label"]==label]
    assert digest(binary)==measured["exe"]
    if label=="candidate":
        assert measured["exe"]==desktop["build"]["exe_sha256"]
    ffmpeg, = binary.parent.rglob("ffmpeg*.exe")
    report = root/"test"/"report.json"
    report.parent.mkdir()
    subprocess.run([binary,"--self-test",report],cwd=binary.parent,timeout=470,check=True)
    assert digest(binary)==measured["exe"]
    data = json.loads(report.read_text(encoding="utf8"))
    assert data["status"]=="passed" and data["source_unchanged"] and data["model_session_reused"]
    assert data["gui_worker"]["actual_start_button_and_export"] and data["bilingual_gui"]
    cases = data["formats"]
    assert len(cases)==4 and {case["options"]["format"] for case in cases}=={"mp4","gif","png","avif"}
    work = Path(cases[0]["output"]).parents[1]
    assert work.is_relative_to(report.parent)
    files = {}
    for path in sorted(work.rglob("*")):
        if not path.is_file():
            continue
        key = path.relative_to(work).as_posix()
        if path.suffix in (".mp4",".avif",".gif",".png"):
            files[key] = frames(path,ffmpeg)
        elif path.suffix==".json":
            files[key] = json.loads(path.read_text(encoding="utf8"))
        else:
            raise AssertionError(key)
    maps = [row for key,row in files.items() if key.endswith(".json")]
    assert {m["model"] for m in maps}=={"LAS2-H","IGEV++ Middlebury"} and len(maps)==2
    assert len([k for k in files if k.startswith("depth_maps/") and k.endswith(".png")])==4
    assert len([k for k in files if k.startswith("wiggle/") and k.endswith(".png")])==45
    counts = {Path(k).suffix:len(v) for k,v in files.items() if k.endswith((".mp4",".avif",".gif"))}
    assert counts == {".mp4": 75, ".avif": 15, ".gif": 12}, counts
    for suffix in (".png", ".gif", ".avif", ".mp4"):
        pixels = [frame[-1] for key, rows in sorted(files.items()) if key.endswith(suffix)
                  for frame in rows]
        print("DECODED", label, suffix, len(pixels),
              hashlib.sha256("".join(pixels).encode("ascii")).hexdigest(), flush=True)
    print("PACKAGE OUTPUTS",label,measured["exe"],counts,len(files),flush=True)
    return {"files":files,"input":digest(work.parent/"Bild_Größe.png"),
            "options":[c["options"] for c in cases],"models":data["model_metadata"],
            "ffmpeg":digest(ffmpeg)}


if __name__=="__main__":
    assert __debug__ and not os.getenv("GH_TOKEN") and not os.getenv("GITHUB_TOKEN")
    desktop = json.loads(Path("desktop-costs.json").read_text(encoding="utf8"))
    assert desktop["spec"]["app"]=="Wigglinde" and desktop["build"]["mode"]=="regular"
    with tempfile.TemporaryDirectory() as directory:
        before, after = [collect(label,desktop,Path(directory).resolve()/label)
                         for label in ("previous","candidate")]
        left,right = before["files"],after["files"]
        print("OUTPUT DIFFERENCES",sorted(k for k in left.keys()|right.keys() if left.get(k)!=right.get(k)))
        assert before==after, [key for key in before if before[key]!=after[key]]
        print("WIGGLINDE PARITY OK",len(right))
