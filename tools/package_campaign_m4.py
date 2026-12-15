"""Build, check and checksum the Operation Monsoon campaign RC.

Source is the isolated campaign copy at ``campaign/``. Nothing in the
Gold Master, B9 or B9.1 releases is touched. Output:
``release/CAMPAIGN/M3/INTEL-Engineered-BENGALURU-Campaign-RC2.zip`` plus a
``.zip.sha256`` sidecar.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "campaign"
DEST = ROOT / "release" / "CAMPAIGN" / "M4" / "INTEL-Engineered-BENGALURU-Campaign-RC4.zip"
SIDECAR = DEST.with_suffix(".zip.sha256")
DEST.parent.mkdir(parents=True, exist_ok=True)
PREFIX = "Engineered Bengaluru/"

SKIP_PARTS = {"__pycache__", "record-frames", "package-smoke", "scratch",
              "staging", ".venv", "archive", "release", "evidence",
              "website", ".git", ".pytest_cache", "submission"}
SKIP_SUFFIX = {".pyc", ".zip", ".tmp"}
# Development-only scripts must never ship in the release.
SKIP_NAMES = {"probe_m4_char.py", "probe_m4_play.py", "probe_m4_scene.py",
              "tune_rake.py", "tune_pickup.py", "patch_m4_gameplay.py",
              "patch_m4_campaign.py", "patch_m4_campaign2.py",
              "patch_m4_poses.py", "patch_m4_hud.py",
              "author_clips.py"}


def include(path):
    if not path.is_file():
        return False
    rel = path.relative_to(SRC)
    if any(part in SKIP_PARTS for part in rel.parts):
        return False
    if path.suffix.lower() in SKIP_SUFFIX:
        return False
    if path.name in SKIP_NAMES:
        return False
    if path.name.startswith("probe_") or path.name.startswith("tune_") or path.name.startswith("patch_"):
        return False
    return True


with ZipFile(DEST, "w", ZIP_DEFLATED, compresslevel=6) as archive:
    def add(path):
        if include(path):
            archive.write(path, PREFIX + path.relative_to(SRC).as_posix())

    for pattern in ("*.py", "*.cmd", "*.exe", "*.ps1", "*.md", "*.txt"):
        for path in sorted(SRC.glob(pattern)):
            add(path)
    for folder in ("assets", "scientific", "docs"):
        base = SRC / folder
        if base.is_dir():
            for path in sorted(base.rglob("*")):
                add(path)
    # Bundled Windows runtime lives beside the campaign copy in the dev tree.
    runtime = ROOT / "runtime"
    for path in sorted(runtime.rglob("*")):
        if path.is_file() and path.suffix.lower() not in SKIP_SUFFIX:
            archive.write(path, PREFIX + "runtime/" + path.relative_to(runtime).as_posix())

with ZipFile(DEST) as archive:
    bad = archive.testzip()
    if bad:
        raise RuntimeError(f"CRC error in {bad}")
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise RuntimeError("Duplicate archive paths")
    required = (PREFIX + "main.py",
                PREFIX + "campaign_core.py",
                PREFIX + "campaign_game.py",
                PREFIX + "interaction_anim.py",
                PREFIX + "campaign_world.py",
                PREFIX + "campaign_cinema.py",
                PREFIX + "gameplay_water.py",
                PREFIX + "protagonist.py",
                PREFIX + "weather_fx.py",
                PREFIX + "cinema.py",
                PREFIX + "interface.py",
                PREFIX + "minimap.py",
                PREFIX + "Launch.cmd",
                PREFIX + "README_CAMPAIGN.md",
                PREFIX + "CONTROLS.txt",
                PREFIX + "runtime/python.exe",
                PREFIX + "scientific/models/expanded_fp32.xml",
                PREFIX + "scientific/models/expanded_fp32.bin",
                PREFIX + "assets/district/sky.jpg")
    missing = [name for name in required if name not in names]
    if missing:
        raise RuntimeError(f"Missing required entries: {missing}")

checksum = sha256()
with DEST.open("rb") as stream:
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        checksum.update(chunk)
digest = checksum.hexdigest()
SIDECAR.write_text(f"{digest}  {DEST.name}\n", encoding="ascii", newline="\n")
print({"release": str(DEST), "entries": len(names), "bytes": DEST.stat().st_size,
       "sha256": digest, "crc": "passed"})
