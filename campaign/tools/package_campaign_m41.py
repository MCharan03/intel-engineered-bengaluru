"""Build, check and checksum the M4.1 campaign release candidate (RC5).

Writes ``release/CAMPAIGN/M4.1/INTEL-Engineered-BENGALURU-Campaign-RC5.zip``
plus a sidecar hash. RC4 and every earlier archive are never touched.
Development probes, patch scripts and tuning tools are excluded.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT.parent / "release" / "CAMPAIGN" / "M4.1"
DEST = RELEASE / "INTEL-Engineered-BENGALURU-Campaign-RC5.zip"
SIDECAR = DEST.with_suffix(".zip.sha256")
DEST.parent.mkdir(parents=True, exist_ok=True)
PREFIX = "Engineered Bengaluru/"

SKIP_PARTS = {"__pycache__", "record-frames", "package-smoke", "scratch",
              "staging", ".venv", "archive", "release", "evidence",
              "website", ".git", ".pytest_cache", "blender"}
SKIP_SUFFIX = {".pyc", ".zip", ".tmp"}
SKIP_NAMES = {"probe_m41_districts.py", "probe_m41_capture.py",
              "probe_m4_char.py", "probe_m4_play.py", "probe_m4_scene.py",
              "tune_rake.py", "tune_pickup.py", "bench_m3.py", "benchmark.py",
              "profile_cprof.py", "profile_live.py", "profile_m3.py",
              "audit.py", "bench_m41.py"}


def include(path):
    if not path.is_file():
        return False
    rel = path.relative_to(ROOT)
    if any(part in SKIP_PARTS for part in rel.parts):
        return False
    if path.suffix.lower() in SKIP_SUFFIX:
        return False
    if path.name in SKIP_NAMES or path.name.startswith(("patch_", "probe_")):
        return False
    return True


with ZipFile(DEST, "w", ZIP_DEFLATED, compresslevel=6) as archive:
    def add(path):
        if include(path):
            archive.write(path, PREFIX + path.relative_to(ROOT).as_posix())

    for pattern in ("*.py", "*.cmd", "*.exe", "*.ps1", "*.md", "*.txt"):
        for path in sorted(ROOT.glob(pattern)):
            add(path)
    for folder in ("scientific", "assets", "docs", "tools"):
        for path in sorted((ROOT / folder).rglob("*")):
            add(path)
    # The Python runtime lives beside the campaign folder, not inside it.
    runtime = ROOT.parent / "runtime"
    if runtime.is_dir():
        for path in sorted(runtime.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix.lower() == ".pyc":
                continue
            if path.name in SKIP_NAMES:
                continue
            archive.write(path, PREFIX + "runtime/" + path.relative_to(runtime).as_posix())

with ZipFile(DEST) as archive:
    bad = archive.testzip()
    if bad:
        raise RuntimeError(f"CRC error in {bad}")
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise RuntimeError("Duplicate archive paths")
    required = (PREFIX + "main.py",
                PREFIX + "districts.py",
                PREFIX + "world.py",
                PREFIX + "campaign_game.py",
                PREFIX + "campaign_core.py",
                PREFIX + "campaign_cinema.py",
                PREFIX + "protagonist.py",
                PREFIX + "Launch.cmd",
                PREFIX + "runtime/python.exe",
                PREFIX + "scientific/models/expanded_fp32.xml",
                PREFIX + "scientific/models/expanded_fp32.bin")
    missing = [name for name in required if name not in names]
    if missing:
        raise RuntimeError(f"Missing required entries: {missing}")
    leaked = [name for name in names
              if (name.startswith(PREFIX + "probe_") or name.startswith(PREFIX + "patch_"))]
    if leaked:
        raise RuntimeError(f"Development files inside the archive: {leaked[:5]}")

checksum = sha256()
with DEST.open("rb") as stream:
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        checksum.update(chunk)
digest = checksum.hexdigest()
SIDECAR.write_text(f"{digest}  {DEST.name}\n", encoding="ascii", newline="\n")
print({"release": str(DEST), "entries": len(names), "bytes": DEST.stat().st_size,
       "sha256": digest, "crc": "passed"})
