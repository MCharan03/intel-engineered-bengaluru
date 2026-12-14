from pathlib import Path
from hashlib import sha256
import json
root=Path(__file__).resolve().parents[1]
assets=root/'assets'/'district'
rows=[]
for path in sorted(assets.glob('*')):
    if not path.is_file():continue
    if path.suffix=='.bam':
        license_name="CC0 1.0; original Poly Haven asset"
        source="https://polyhaven.com/models/"+path.stem
        use="Converted Panda3D prop, not present in the active street scene; model-level visual verification remains open."
    else:
        license_name="CC0 1.0; Poly Haven material or sky derivative"
        source="Poly Haven, CC0.1.0"
        use="Static game material or sky texture."
    rows.append(dict(file=path.name,source=source,license=license_name,
                     sha256=sha256(path.read_bytes()).hexdigest(),game_use=use))
out=root/'assets'/'renaissance'/'MANIFEST.json'
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(rows,indent=2),encoding='utf8')
