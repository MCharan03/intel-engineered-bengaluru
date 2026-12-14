"""Build and checksum a standalone B5 Windows release candidate."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"release"/"B5"/"Bengaluru-B5-Windows-Release-Candidate.zip"
SIDECAR=DEST.with_suffix(".zip.sha256")
DEST.parent.mkdir(parents=True,exist_ok=True)

def include(path):
    rel=path.relative_to(ROOT)
    if not path.is_file():return False
    if "__pycache__" in rel.parts or "record-frames" in rel.parts or "package-smoke" in rel.parts:return False
    if "scratch" in rel.parts or "staging" in rel.parts:return False
    if path.name=="bravos_game_br_part_3.zip":return False
    return True

with ZipFile(DEST,"w",ZIP_DEFLATED,compresslevel=2) as archive:
    def add(path):
        if include(path):archive.write(path,"Engineered Bengaluru/"+path.relative_to(ROOT).as_posix())
    for pattern in ("*.py","*.cmd","*.exe","*.ps1","README.md"):
        for path in ROOT.glob(pattern):add(path)
    folders=("runtime","scientific","assets","docs","tools",
             "evidence/bengaluru/b3","evidence/bengaluru/b4",
             "evidence/bengaluru/b45","evidence/bengaluru/b45_vehicles",
             "evidence/bengaluru/b5")
    for folder in folders:
        for path in (ROOT/folder).rglob("*"):add(path)

with ZipFile(DEST) as archive:
    bad=archive.testzip()
    if bad:raise RuntimeError(f"CRC error in {bad}")
    names=archive.namelist()
    if len(names)!=len(set(names)):raise RuntimeError("Duplicate archive paths")
checksum=sha256()
with DEST.open("rb") as stream:
    for chunk in iter(lambda:stream.read(1024*1024),b""):checksum.update(chunk)
digest=checksum.hexdigest()
SIDECAR.write_text(f"{digest}  {DEST.name}\n",encoding="ascii")
print({"candidate":str(DEST),"entries":len(names),"bytes":DEST.stat().st_size,
       "sha256":digest,"crc":"passed","sidecar":str(SIDECAR)})
