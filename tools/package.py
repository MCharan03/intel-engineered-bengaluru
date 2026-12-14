from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[1]
destination=root/'release'/'B1-B2'/'Bengaluru-B1-B2-Windows.zip'
destination.parent.mkdir(parents=True,exist_ok=True)
with ZipFile(destination,'w',ZIP_DEFLATED,compresslevel=2) as z:
    def add(path):
        rel=path.relative_to(root)
        if (not path.is_file() or '__pycache__' in rel.parts or 'record-frames' in rel.parts
                or 'package-smoke' in rel.parts):
            return
        if 'scratch' in rel.parts or 'staging' in rel.parts:return
        z.write(path,'Engineered Bengaluru/'+rel.as_posix())
    for pattern in ('*.py','*.cmd','*.exe','*.ps1','README.md'):
        for path in root.glob(pattern):add(path)
    for folder in ['runtime','scientific','assets','docs','tools','evidence/renaissance','evidence/bengaluru/b1_b2']:
        for path in (root/folder).rglob('*'):add(path)
with ZipFile(destination) as z:
    assert z.testzip() is None
    print(len(z.namelist()),destination.stat().st_size)

