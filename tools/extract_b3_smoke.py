from pathlib import Path
from zipfile import ZipFile
archive=Path(__file__).resolve().parents[1]/'release'/'B3'/'Bengaluru-B3-Windows-Release-Candidate.zip'
destination=Path(r'C:\Users\malle\AppData\Local\Temp\Bengaluru-B3-Release-Smoke-SelfContained-20261213')
if destination.exists():raise FileExistsError(destination)
with ZipFile(archive) as z:
    names=z.namelist()
    if len(names)!=len(set(names)):raise RuntimeError('Duplicate archive paths')
    corrupt=z.testzip()
    if corrupt:raise RuntimeError(f'CRC failure at {corrupt}')
    z.extractall(destination)
print({'archive':str(archive),'files':len(names),'destination':str(destination),'bytes':archive.stat().st_size})


