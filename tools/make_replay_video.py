"""Encode a short continuous segment of the live B1/B2 replay evidence."""
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
frames=ROOT/"evidence"/"renaissance"/"replay"/"record-frames"
out=ROOT/"evidence"/"bengaluru"/"b1_b2"/"gameplay-b1-b2.mp4"
count=675  # 45 seconds at the replay capture rate of 15 fps.
first=cv2.imread(str(frames/"frame00000.jpg"))
if first is None:raise RuntimeError("Fresh replay frames are missing")
h,w=first.shape[:2]
writer=cv2.VideoWriter(str(out),cv2.VideoWriter_fourcc(*"mp4v"),15,(w,h))
if not writer.isOpened():raise RuntimeError("OpenCV MP4 encoder unavailable")
written=0
try:
    for i in range(count):
        frame=cv2.imread(str(frames/f"frame{i:05d}.jpg"))
        if frame is None:break
        writer.write(frame);written+=1
finally:writer.release()
if written<450 or not out.exists() or out.stat().st_size<100_000:
    raise RuntimeError(f"Encoded segment is incomplete ({written} frames)")
print({"output":str(out),"frames":written,"seconds":written/15,
       "size_bytes":out.stat().st_size,"resolution":[w,h]})
