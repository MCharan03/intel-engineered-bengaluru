"""Build the independent B3 Windows release candidate without touching B1/B2."""
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"release"/"B3"/"Bengaluru-B3-Windows-Release-Candidate.zip"
DEST.parent.mkdir(parents=True,exist_ok=True)
with ZipFile(DEST,"w",ZIP_DEFLATED,compresslevel=2) as archive:
    def add(path):
        relative=path.relative_to(ROOT)
        if not path.is_file() or "__pycache__" in relative.parts:return
        if "record-frames" in relative.parts or "package-smoke" in relative.parts:return
        if "scratch" in relative.parts or "staging" in relative.parts:return
        archive.write(path,"Engineered Bengaluru/"+relative.as_posix())
    for pattern in ("*.py","*.cmd","*.exe","*.ps1","README.md"):
        for path in ROOT.glob(pattern):add(path)
    for folder in ("runtime","scientific","assets","docs","tools","evidence/bengaluru/b3"):
        for path in (ROOT/folder).rglob("*"):add(path)
with ZipFile(DEST) as archive:
    assert archive.testzip() is None
    print({"output":str(DEST),"files":len(archive.namelist()),"bytes":DEST.stat().st_size})
