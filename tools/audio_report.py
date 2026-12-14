"""Measure the bundled audio files: duration, peak, RMS and clipping headroom."""
import json
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("assets/radio", "assets/street_audio", "assets")
OUT = ROOT / "evidence/bengaluru/final/audio-report.json"


def measure(path):
    with wave.open(str(path), "rb") as handle:
        channels = handle.getnchannels()
        width = handle.getsampwidth()
        rate = handle.getframerate()
        frames = handle.getnframes()
        raw = handle.readframes(frames)
    if width != 2:
        return None
    data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    if data.size == 0:
        return None
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data * data)))
    clipped = int(np.sum(np.abs(data) >= 0.999))
    return dict(name=str(path.relative_to(ROOT)).replace("\\", "/"),
                seconds=round(frames / float(rate), 3), rate=rate, channels=channels,
                peak=round(peak, 4), rms=round(rms, 4),
                clipping_samples=clipped,
                silent=bool(peak < 1e-4))


def main():
    files = []
    for folder in FOLDERS:
        for path in sorted((ROOT / folder).glob("*.wav")):
            row = measure(path)
            if row and row["name"] not in {f["name"] for f in files}:
                files.append(row)
    report = dict(files=len(files), rows=files,
                  silent_files=[f["name"] for f in files if f["silent"]],
                  clipping_files=[f["name"] for f in files if f["clipping_samples"]])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf8")
    for row in files:
        print(f"{row['name']:<44} {row['seconds']:>6.2f}s {row['rate']:>6} Hz "
              f"{row['channels']}ch peak {row['peak']:.3f} rms {row['rms']:.4f}")
    print({"files": len(files), "silent": report["silent_files"],
           "clipping": report["clipping_files"], "out": str(OUT)})


if __name__ == "__main__":
    main()
