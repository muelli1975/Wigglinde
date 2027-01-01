"""Only prepare the pinned runtime in a fresh CI workspace."""
import json
import shutil
import os
from pathlib import Path
import sys

APP = "Wigglinde"
TAG = "v1.1"
if sys.argv[1:] != [APP] or os.environ["GITHUB_REPOSITORY"].lower() != "muelli1975/wigglinde":
    raise ValueError("Unexpected application")

sys.path.insert(0, "tools")
from prepare_title_bar_release import download, PLAN

plan = json.loads(PLAN.read_text(encoding="utf-8"))
if plan['tag'] != TAG or plan['repository'] != "muelli1975/" + APP:
    raise ValueError("Unexpected runtime")
download(plan, "Wigglinde_1.1_Windows_x64.zip", False)
shutil.copy2("assets/wigglinde.ico", "portable/Wigglinde/assets/wigglinde.ico")
