"""Build, check and checksum the B9.1 v1.0.1-RC2 release candidate.

The Gold Master in ``release/FINAL`` and the B9 candidate are never touched.
The candidate is written to
``release/B9.1/INTEL-Engineered-BENGALURU-v1.0.1-RC2.zip`` with a sidecar hash.
"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "release" / "B9.1" / "INTEL-Engineered-BENGALURU-v1.0.1-RC2.zip"
SIDECAR = DEST.with_suffix(".zip.sha256")
DEST.parent.mkdir(parents=True, exist_ok=True)
PREFIX = "Engineered Bengaluru/"

SKIP_PARTS = {"__pycache__", "record-frames", "package-smoke", "scratch",
              "staging", ".venv", "archive", "release", "evidence",
              "website", ".git", ".pytest_cache"}
SKIP_SUFFIX = {".pyc", ".zip", ".tmp"}


def include(path):
    if not path.is_file():
        return False
    rel = path.relative_to(ROOT)
    if any(part in SKIP_PARTS for part in rel.parts):
        return False
    if path.suffix.lower() in SKIP_SUFFIX:
        return False
    return True


with ZipFile(DEST, "w", ZIP_DEFLATED, compresslevel=6) as archive:
    def add(path):
        if include(path):
            archive.write(path, PREFIX + path.relative_to(ROOT).as_posix())

    for pattern in ("*.py", "*.cmd", "*.exe", "*.ps1", "*.md"):
        for path in sorted(ROOT.glob(pattern)):
            add(path)
    for folder in ("runtime", "scientific", "assets", "docs", "tools"):
        for path in sorted((ROOT / folder).rglob("*")):
            add(path)

with ZipFile(DEST) as archive:
    bad = archive.testzip()
    if bad:
        raise RuntimeError(f"CRC error in {bad}")
    names = archive.namelist()
    if len(names) != len(set(names)):
        raise RuntimeError("Duplicate archive paths")
    required = (PREFIX + "main.py",
                PREFIX + "cinema.py",
                PREFIX + "interface.py",
                PREFIX + "minimap.py",
                PREFIX + "test_b9_interface.py",
                PREFIX + "test_b91_gameplay.py",
                PREFIX + "runtime/python.exe",
                PREFIX + "scientific/models/expanded_fp32.xml",
                PREFIX + "scientific/models/expanded_fp32.bin")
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
