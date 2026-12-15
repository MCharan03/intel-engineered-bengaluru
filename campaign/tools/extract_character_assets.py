from pathlib import Path
from zipfile import ZipFile

src=Path("assets/people/npc_source/quaternius-animated-human.zip")
out=Path("assets/people/npc_source/quaternius-source")
out.mkdir(parents=True,exist_ok=True)
with ZipFile(src) as archive:
    if archive.testzip():
        raise RuntimeError("Character source archive failed its CRC check")
    for name in archive.namelist():
        if name.endswith("/FBX/Animated Human.fbx") or name.endswith("/License.txt") or name.endswith("/Blend/Animated Human.blend") or "/Blend/Textures/" in name:
            target=(out/"Textures"/Path(name).name) if "/Blend/Textures/" in name else out/Path(name).name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(archive.read(name))
print([(p.name,p.stat().st_size) for p in out.iterdir()])
