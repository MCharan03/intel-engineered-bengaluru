"""Encode the M4.1 tour frames to MP4. Run with the system Python that has OpenCV:
    py -3 tools/encode_m41_video.py
"""
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
frames = ROOT / "evidence" / "campaign_m41" / "video_frames"
out = ROOT / "evidence" / "campaign_m41" / "CAMPAIGN_M41_GAMEPLAY_5.mp4"
out = ROOT / "evidence" / "campaign_m41" / "CAMPAIGN_M41_GAMEPLAY.mp4"

files = sorted(frames.glob("frame*.jpg"))
if not files:
    raise SystemExit("no frames")
first = cv2.imread(str(files[0]))
h, w = first.shape[:2]
writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), 12.0, (w, h))
if not writer.isOpened():
    raise SystemExit("OpenCV MP4 encoder unavailable")
written = 0
try:
    for path in files:
        frame = cv2.imread(str(path))
        if frame is None:
            break
        writer.write(frame)
        written += 1
finally:
    writer.release()
print({"output": str(out), "frames": written, "seconds": round(written / 12.0, 1),
       "size_bytes": out.stat().st_size, "resolution": [w, h]})
