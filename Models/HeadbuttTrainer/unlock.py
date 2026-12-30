"""Create the Korean ability reveal and both edits in Blender 5.3."""
from pathlib import Path
import bpy as b,random,math,sys
D=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.fps=24;s.render.resolution_x=768;s.render.resolution_y=432;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard'
s.sequencer_colorspace_settings.name='sRGB'
ed=s.sequence_editor_create()
for name,start,count in [('FirstTry',1,137),('Shatter',138,144),('Mastery',282,144),('Hold',426,84)]:
 strip=ed.strips.new_movie(name,str(D/(name+'.mp4')),1,start)
 assert strip.frame_duration==count
s.frame_start=1;s.frame_end=509
for frame,text in [(410,'답례'),(426,'새로운 능력 습득'),(437,'마멋 박치기')]:
 s.timeline_markers.new(text,frame=frame)
def layer(name,ch,x,y,keys,add=False):
 strip=ed.strips.new_image(name,str(D/'Award'/(name+'.png')),ch,426,fit_method='ORIGINAL')
 strip.frame_final_duration=84
 strip.blend_type='ADD' if add else 'ALPHA_OVER'
 for t,scale,alpha,dy,angle in keys:
  factor={'Title':.855,'Ribbon':.88,'Badge':.91,'Rays':.69,'Glow':.83}.get(name,1)
  strip.transform.scale_x=strip.transform.scale_y=scale*factor/3
  strip.transform.offset_x=x-384-(23 if name!="Shade" else 0)
  strip.transform.offset_y=216-y+dy+(0 if name=="Shade" else (31 if name=="Title" else 32 if name=="Ribbon" else 24))
  strip.transform.rotation=math.radians(angle)
  strip.blend_alpha=alpha*(.82 if name=='Rays' else 1)
  for p in ['scale_x','scale_y','offset_y','rotation']:strip.transform.keyframe_insert(p,frame=426+t)
  strip.keyframe_insert('blend_alpha',frame=426+t)
 return strip
layer('Shade',2,384,216,[(0,1,0,0,0),(8,1,1,0,0),(69,1,1,0,0),(82,1,0,0,0)])
layer('Rays',3,399,128,[(0,.15,0,0,0),(8,.78,1,0,7),(16,.82,.65,0,12),(64,.91,.42,0,43),(80,.94,0,0,54)],True)
layer('Glow',4,399,128,[(0,.15,0,0,0),(6,1.6,.86,0,0),(19,1,.43,0,0),(68,1.16,.4,0,0),(80,1,0,0,0)],True)
layer('Badge',5,399,123,[(0,.08,0,-32,-22),(6,1.14,1,5,6),(10,.94,1,0,-2),(15,1,1,0,0),(35,1,1,4,0),(53,1,1,0,0),(70,1,1,3,0),(74,1.04,1,5,0),(81,.52,0,25,0)])
layer('Ribbon',6,399,198,[(0,.1,0,-8,0),(4,.1,0,-8,0),(10,1.06,1,0,0),(14,1,1,0,0),(70,1,1,0,0),(79,.83,0,13,0)])
layer('Title',7,399,257,[(0,.1,0,-10,0),(8,.35,0,-10,0),(13,1.06,1,3,0),(17,.97,1,-1,0),(21,1,1,0,0),(69,1,1,0,0),(78,.95,0,15,0)])
random.seed(25)
for i in range(24):
 side=(-1)**i
 x=399+side*random.uniform(76,120)
 y=random.uniform(58,191)
 if i<4:x=399+side*(157 if i<2 else 143);y=255 if i<2 else 213
 start=5+i%6 if i<10 else random.randint(15,56)
 size=random.uniform(.24,.57)
 layer('Star',8+i,x,y,[(0,.01,0,-15,-28),(start,.01,0,-15,-28),(start+5,size,1,0,0),(start+11,size*.43,.8,8,15),(start+17,.01,0,17,27)],True)
snd=ed.strips.new_sound('습득 효과음',str(next(D.glob('music-2.5s-*.wav'))),33,426)
snd.volume=.77
s.frame_set(455)
b.context.preferences.filepaths.save_version=0
for area in b.context.screen.areas:
 if area.type=='VIEW_3D':
  area.type='SEQUENCE_EDITOR'
  area.spaces.active.view_type='SEQUENCER_PREVIEW'
s.render.image_settings.media_type='VIDEO'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.audio_codec='AAC'
s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath=str(D/'UnlockLesson.mp4')
b.ops.wm.save_as_mainfile(filepath=str(D/'Unlock.blend'),relative_remap=True)
if 'movie' in sys.argv:
 b.ops.render.render(animation=True)
 s.frame_start=282
 s.render.filepath=str(D/'Unlock.mp4')
 b.ops.render.render(animation=True)
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG'
for t in [432,439,455,480]:
 s.frame_set(t);s.render.filepath=str(D/('Award/Frame%d.png'%t))
 b.ops.render.render(write_still=True)

