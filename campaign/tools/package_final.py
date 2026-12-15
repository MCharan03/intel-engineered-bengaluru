"""Build, check and checksum the FINAL Windows release."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "release" / "FINAL" / "INTEL-Engineered-BENGALURU-Windows.zip"
SIDECAR = DEST.with_suffix(".zip.sha256")
DEST.parent.mkdir(parents=True, exist_ok=True)

SKIP_PARTS = {"__pycache__", "record-frames", "package-smoke", "scratch",
              "staging", ".venv", "archive", "release", "evidence"}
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
            archive.write(path, "Engineered Bengaluru/" + path.relative_to(ROOT).as_posix())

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
    required = ("Engineered Bengaluru/main.py",
                "Engineered Bengaluru/runtime/python.exe",
                "Engineered Bengaluru/technology.py",
                "Engineered Bengaluru/scientific/models/expanded_fp32.xml",
                "Engineered Bengaluru/scientific/models/expanded_fp32.bin")
    missing = [name for name in required if name not in names]

checksum = sha256()
with DEST.open("rb") as stream:
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        checksum.update(chunk)
digest = checksum.hexdigest()
# Line feed only, so ``sha256sum -c`` works on every platform.
SIDECAR.write_text(f"{digest}  {DEST.name}\n", encoding="ascii", newline="\n")
print({"release": str(DEST), "entries": len(names), "missing": missing,
       "bytes": DEST.stat().st_size, "sha256": digest, "crc": "passed"})
