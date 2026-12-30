import bpy as b
from pathlib import Path
d=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.fps=24
s.render.resolution_x=768;s.render.resolution_y=432;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard'
s.sequencer_colorspace_settings.name='sRGB'
ed=s.sequence_editor_create()
for name,start,count in [('FirstTry',1,137),('Shatter',138,144),('Mastery',282,144)]:
 strip=ed.strips.new_movie(name,str(d/(name+'.mp4')),1,start)
 print(name,strip.frame_duration)
 assert strip.frame_duration==count
s.frame_start=1;s.frame_end=425
s.render.image_settings.media_type='VIDEO'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath=str(d/'HeadbuttLesson.mp4')
b.ops.render.render(animation=True)
for name in ['HeadbuttLesson','Mastery']:
 c=b.data.movieclips.load(str(d/(name+'.mp4')))
 print(name,c.frame_duration,c.fps,c.size[:])
