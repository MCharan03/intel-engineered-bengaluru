"""Read bone names straight from the glTF JSON chunk."""
import json
import struct
from pathlib import Path

here = Path(__file__).resolve().parent / "assets" / "people"
for name in ("kavya/kavya-engineer-character.glb", "quaternius/animated-human-character.glb"):
    data = (here / name).read_bytes()
    assert data[:4] == b"glTF"
    clen = struct.unpack("<I", data[12:16])[0]
    assert data[16:20] == b"JSON"
    gltf = json.loads(data[20:20 + clen])
    nodes = gltf.get("nodes", [])
    named = [n.get("name", "?") for n in nodes if "name" in n]
    bones = [n.get("name", "?") for n in nodes if "mesh" not in n and "name" in n]
    print(f"=== {name}: {len(nodes)} nodes, {len(bones)} bone-like ===")
    print(bones[:60])
    anims = [a.get("name", "?") for a in gltf.get("animations", [])]
    print("animations:", anims)
