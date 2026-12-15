"""Create the isolated Operation Monsoon working copy under campaign/."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "campaign"

SKIP_DIRS = {".git", "release", "evidence", "archive", "runtime", "__pycache__",
             ".venv", "submission", "website", "record-frames", "package-smoke",
             "scratch", "staging", "campaign"}
SKIP_SUFFIX = {".zip", ".pyc"}


def skip(source):
    rel = source.relative_to(ROOT)
    if any(part in SKIP_DIRS for part in rel.parts):
        return True
    if source.name in {"Renaissance-Windows.zip"}:
        return True
    if "npc_source" in rel.parts:
        return True
    if source.suffix.lower() in SKIP_SUFFIX:
        return True
    return False


copied = 0
for source in sorted(ROOT.rglob("*")):
    if skip(source) or not source.is_file():
        continue
    target = DEST / source.relative_to(ROOT)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    copied += 1
print(f"copied {copied} files to {DEST}")
