"""Encode the fresh continuous B4 visible replay frames through Blender/FFmpeg."""
from pathlib import Path
import re
import bpy

ROOT=Path(__file__).resolve().parents[1]
FRAMES=ROOT/'evidence/renaissance/replay/record-frames'
TIMING=FRAMES/'timing.txt'
OUT=ROOT/'evidence/bengaluru/b4/gameplay-b4.mp4'
text=TIMING.read_text(encoding='utf8')
durations=[float(value) for value in re.findall(r'^duration ([0-9.eE+-]+)$',text,re.M)]
count=len(durations)+1
sequence=[FRAMES/f'frame{i:05d}.jpg' for i in range(count)]
if not sequence[0].exists() or not sequence[-1].exists():
    raise RuntimeError('Fresh visible replay frames are incomplete')
for path in sequence:
    if not path.is_file():raise RuntimeError(f'Missing replay frame: {path.name}')
image=bpy.data.images.load(str(sequence[0]),check_existing=False)
width,height=image.size[:];bpy.data.images.remove(image)
elapsed=sum(durations)
if elapsed<=0:raise RuntimeError('Replay timing data is empty')
scene=bpy.context.scene
scene.render.resolution_x=width;scene.render.resolution_y=height
scene.render.resolution_percentage=100
scene.render.fps=30;scene.render.fps_base=30/(count/elapsed)
scene.frame_end=count
editor=scene.sequence_editor_create()
strip=editor.strips.new_image('B4 continuous visible gameplay',str(sequence[0]),channel=1,frame_start=1)
for path in sequence[1:]:strip.elements.append(path.name)
scene.render.image_settings.media_type='VIDEO'
scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4'
scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='MEDIUM'
scene.render.filepath=str(OUT);scene.render.use_file_extension=True
scene.frame_set(1);bpy.ops.render.render(animation=True)
if not OUT.exists() or OUT.stat().st_size<100000:
    raise RuntimeError(f'Video encode failed: {OUT}')
print({'output':str(OUT),'frames':count,'capture_seconds':elapsed,
       'capture_fps':count/elapsed,'resolution':[width,height],
       'audio':'none (screenshot capture)','bytes':OUT.stat().st_size})
