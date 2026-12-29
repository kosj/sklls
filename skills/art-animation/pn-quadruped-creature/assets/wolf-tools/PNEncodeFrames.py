# Encodes numbered PNG frames as H.264 with Blender's own encoder (no ffmpeg on this computer).
#   blender --factory-startup -b -P PNEncodeFrames.py -- <frames dir> <out.mp4> [fps]
import bpy, sys
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; d, out = Path(a[0]).resolve(), Path(a[1]).resolve(); fr = sorted(d.glob('*.png')); im = bpy.data.images.load(str(fr[0])); w, h = im.size
sc = bpy.context.scene; r = sc.render; se = sc.sequence_editor_create(); st = se.strips if hasattr(se, 'strips') else se.sequences; s = st.new_image('v', str(fr[0]), 1, 1); [s.elements.append(p.name) for p in fr[1:]]
s.frame_final_duration = len(fr); sc.frame_start, sc.frame_end = 1, len(fr); r.resolution_x, r.resolution_y, r.resolution_percentage = w // 2 * 2, h // 2 * 2, 100; r.fps = int(a[2]) if len(a) > 2 else 30; sc.view_settings.view_transform = 'Standard'; r.use_sequencer = True
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; f = r.ffmpeg; f.format, f.codec, f.constant_rate_factor, f.audio_codec = 'MPEG4', 'H264', 'HIGH', 'NONE'; r.filepath = str(out); r.use_file_extension = False; bpy.ops.render.render(animation=True); print('wrote', out, out.stat().st_size // 1024, 'KB', len(fr), 'frames')
