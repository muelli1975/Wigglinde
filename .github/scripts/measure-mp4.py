"""Time the current app's MP4 export with one deterministic input."""
import hashlib
import importlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time

import numpy as np

app, decoder = sys.argv[1:]
exporter = importlib.import_module(app.lower() + ".wiggle_export")
from imageio_ffmpeg import get_ffmpeg_version

width, height = 640, 360
rng = np.random.default_rng(42)
y, x = np.indices((height, width))
rgb = np.stack([(85 + x // 4), (32 + y // 2), (192 - (x + y) // 10)], axis=2)
rgb = np.clip(rgb + rng.integers(-12, 13, size=rgb.shape), 0, 255).astype(np.uint8)
rgb[75:260, 100:280] = (85, 145, 190)
rgb[95:205, 310:490] = (189, 74, 46)

def render_view(weight):
    return np.roll(rgb, int(round(14 * weight)), axis=1)

times, sizes, hashes = [], [], []
options = exporter.WiggleOptions(format="mp4", cycle_seconds=1.0)
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    for index in range(3):
        target = root / f"result-{index}.mp4"
        start = time.perf_counter()
        exporter.export_wiggle(render_view, (width, height), options, target, root / "temp")
        times.append(time.perf_counter() - start)
        sizes.append(target.stat().st_size)
        decoded = subprocess.check_output([
            decoder, "-v", "error", "-i", str(target), "-map", "0:v:0",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ], timeout=120)
        assert len(decoded) == width * height * 3 * options.frame_count * options.video_cycles
        hashes.append(hashlib.sha256(decoded).hexdigest())
print("MP4 comparison: " + json.dumps({
    "app": app, "ffmpeg": get_ffmpeg_version(),
    "seconds": [round(value, 3) for value in times],
    "median_seconds": round(statistics.median(times), 3),
    "bytes": sizes, "decoded_rgb_sha256": hashes,
}))
