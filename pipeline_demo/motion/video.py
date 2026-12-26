"""Encode the rendered frames in Blender, first at game speed then at half speed."""
import bpy
from pathlib import Path

out = Path(__file__).resolve().parent
folder = out/'.frames'/'final'
assert bpy.app.background
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
r = s.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 720,600,100
r.fps, r.fps_base = 60,1
s.view_settings.view_transform = 'Standard'
s.view_settings.look = 'None'
editor = s.sequence_editor_create()
keys = [1,8,10,12,14,*range(16,27),*range(30,41),*range(42,59,2)]
frame=1
for scale in (1,2):
    for k,n in zip(keys,keys[1:]+[61]):
        strip = editor.strips.new_image(name=f'Pose {k}',filepath=str(folder/f'{k:03}.png'),channel=1,frame_start=frame)
        strip.frame_final_duration=(n-k)*scale
        frame += (n-k)*scale
s.frame_start,s.frame_end=1,frame-1
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4'
r.ffmpeg.codec='H264'
r.ffmpeg.constant_rate_factor='HIGH'
r.ffmpeg.audio_codec='NONE'
path=out/'Relay_Straight_R.mp4'
r.filepath=str(path)
bpy.ops.render.render(animation=True)
movie=bpy.data.movieclips.load(str(path))
assert movie.frame_duration == 180 and tuple(movie.size)==(720,600)
print('Validated',movie.frame_duration,tuple(movie.size),path.stat().st_size)
