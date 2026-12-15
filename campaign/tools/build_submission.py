"""Assemble the submission-ready folder from verified artifacts."""
import json
import shutil
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIN = ROOT / "evidence" / "bengaluru" / "final"
OUT = ROOT / "submission"


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return target


def digest(path):
    checksum = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    copied = []

    release = ROOT / "release" / "FINAL" / "INTEL-Engineered-BENGALURU-Windows.zip"
    copied.append(copy(release, OUT / release.name))
    copied.append(copy(release.with_suffix(".zip.sha256"), OUT / release.with_suffix(".zip.sha256").name))
    fingerprint = release.with_name("RELEASE_FINGERPRINT.md")
    if fingerprint.exists():
        copied.append(copy(fingerprint, OUT / fingerprint.name))

    for name in ("FINAL_GAMEPLAY.mp4", "INTEL_TECH_DEMO.mp4", "audio-report.json",
                 "science-validation.json"):
        source = FIN / name
        if source.exists():
            copied.append(copy(source, OUT / name))

    shots = FIN / "submission_screenshots"
    for shot in sorted(shots.glob("*.png")):
        copied.append(copy(shot, OUT / "presentation_screenshots" / shot.name))

    docs = ROOT / "docs" / "final"
    for doc in sorted(docs.glob("*.md")):
        copied.append(copy(doc, OUT / "docs" / doc.name))
    copied.append(copy(ROOT / "docs" / "FINAL_ASCENSION_PROGRESS.md",
                       OUT / "docs" / "FINAL_ASCENSION_PROGRESS.md"))
    copied.append(copy(docs / "QUICK_START.md", OUT / "START_HERE.md"))

    index = """# INTEL Engineered BENGALURU - submission folder

| Item | File |
| --- | --- |
| Read this first | START_HERE.md |
| Verified release | INTEL-Engineered-BENGALURU-Windows.zip |
| Release checksum | INTEL-Engineered-BENGALURU-Windows.zip.sha256 |
| Release fingerprint and clean-extraction result | RELEASE_FINGERPRINT.md |
| Gameplay demonstration | FINAL_GAMEPLAY.mp4 |
| Intel technology demonstration | INTEL_TECH_DEMO.mp4 |
| Presentation screenshots | presentation_screenshots/ |
| Final documentation | docs/ |

The release archive is unchanged from the verified candidate. Verify it with:

    sha256sum -c INTEL-Engineered-BENGALURU-Windows.zip.sha256

The official hackathon submission guide was not available in the workspace, so
compliance with guide-specific requirements has not been verified.
"""
    (OUT / "README.md").write_text(index, encoding="utf8")
    copied.append(OUT / "README.md")

    manifest = {str(path.relative_to(OUT)).replace("\\", "/"): digest(path)
                for path in sorted(OUT.rglob("*")) if path.is_file()}
    (OUT / "MANIFEST.sha256.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps({"folder": str(OUT), "files": len(manifest),
                      "release_sha256": digest(release)}, indent=2))


if __name__ == "__main__":
    main()
