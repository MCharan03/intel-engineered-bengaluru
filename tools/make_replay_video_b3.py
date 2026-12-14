"""Encode a continuous B3 visible replay with Blender's bundled FFmpeg support."""
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
FRAMES=ROOT/'evidence/renaissance/replay/record-frames'
OUT=ROOT/'evidence/bengaluru/b3/gameplay-b3.mp4'
sequence=[FRAMES/f'frame{i:05d}.jpg' for i in range(675)]
if not sequence[0].exists() or not sequence[-1].exists():raise RuntimeError('Fresh visible replay frames are incomplete')
image=bpy.data.images.load(str(sequence[0]),check_existing=False)
width,height=image.size[:];bpy.data.images.remove(image)
scene=bpy.context.scene;scene.render.resolution_x=width;scene.render.resolution_y=height
scene.render.resolution_percentage=100;scene.render.fps=15;scene.frame_end=len(sequence)
editor=scene.sequence_editor_create()
strip=editor.strips.new_image('B3 continuous visible gameplay',str(sequence[0]),channel=1,frame_start=1)
for path in sequence[1:]:strip.elements.append(path.name)
scene.render.image_settings.media_type='VIDEO'
scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4'
scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='MEDIUM'
scene.render.filepath=str(OUT);scene.render.use_file_extension=True
scene.frame_set(1);bpy.ops.render.render(animation=True)
if not OUT.exists() or OUT.stat().st_size<100000:raise RuntimeError(f'Video encode failed: {OUT}')
print({'output':str(OUT),'frames':len(sequence),'duration_seconds':len(sequence)/15,
       'resolution':[width,height],'bytes':OUT.stat().st_size})
