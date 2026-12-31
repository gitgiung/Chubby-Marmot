import bpy,math,random,numpy as np
from math import sin,cos,pi,exp
from mathutils import Vector as V, Quaternion as Qu, Matrix
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(root/'GluttonyTrainer.blend'))
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.timeline_markers.clear()
rig=bpy.data.objects['Rig.Transform'];body=bpy.data.objects['Gluttony.Transform']
keys=body.data.shape_keys;keys.animation_data_clear()
gain=keys.key_blocks['Obese']
s.frame_end=216;s.frame_start=1;s.render.fps=24
random.seed(15)
def material(name,rgb,emit=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs[0].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=.59
 if emit:bs.inputs['Emission Color'].default_value=(*rgb,1);bs.inputs['Emission Strength'].default_value=emit
 return m
wood=material('Honey pear',(.39,.135,.045));oak=material('Caramel',(.58,.254,.081));dark=material('Walnut',(.14,.043,.022))
gold=material('Brass',(.98,.49,.084));cream=material('Vanilla glaze',(.95,.78,.5))
teal=material('Turquoise',(.029,.25,.25));wall=material('Duck egg',(.088,.247,.236))
red=material('Paprika',(.65,.068,.027));ink=material('Cocoa',(.052,.009,.006))
pink=material('Tongue',(.91,.137,.1));sky=material('Daylight',(.42,.78,1),1.7)
leaf=material('Sage',(.21,.45,.123));skin=material('Lids',(.83,.29,.087))
def finish(o,name,m,parent=None):
 o.name=name;o.data.materials.append(m);o.parent=parent;return o
def box(n,loc,dims,m,b=.004,parent=None):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object
 for v in o.data.vertices:v.co=V([a*b for a,b in zip(v.co,dims)])
 if b:
  mod=o.modifiers.new('Rounded edges','BEVEL');mod.width=b;mod.segments=3;mod.harden_normals=True
 return finish(o,n,m,parent)
def orb(n,loc,scale,m,parent=None):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=14,location=loc)
 o=bpy.context.object;o.scale=scale
 for p in o.data.polygons:p.use_smooth=True
 return finish(o,n,m,parent)
def cyl(n,loc,r,h,m,parent=None):
 bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=h,location=loc)
 o=bpy.context.object;mod=o.modifiers.new('Soft rim','BEVEL');mod.width=min(.005,h*.22);mod.segments=3
 return finish(o,n,m,parent)
def ring(loc,r,t,m):
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,location=loc)
 return finish(bpy.context.object,'Pinstripe',m)
def empty(n):
 o=bpy.data.objects.new(n,None);s.collection.objects.link(o);o.empty_display_size=.035;return o
chair=empty('Sliding chair')
box('Seat',(0,.011,.186),(.524,.354,.058),wood,.023,chair)
box('Cushion',(0,.007,.22),(.5,.338,.045),red,.021,chair)
for d in [-1,1]:
 for j in [-1,1]:box('Chair foot',(d*.218,j*.116,.099),(.051,.054,.22),dark,.009,chair)
 box('Stile',(d*.228,.212,.46),(.048,.058,.59),wood,.014,chair)
 orb('Finial',(d*.228,.212,.764),(.034,)*3,gold,chair)
for i in range(3):box('Chair rail',(0,.225,.367+i*.152),(.45,.042,.113),oak,.015,chair)
for i in range(5):box('Breadboard',(0,-.208-.097*i,.476),(1.42,.096,.042),[oak,wood,oak,oak,wood][i],.006)
for d in [-1,1]:
 for y in [-.22,-.55]:box('Trestle',(d*.56,y,.21),(.082,.082,.49),dark,.012)
box('Runner',(0,-.4,.498),(.56,.478,.004),red)
for d in [-1,1]:
 for x0 in [.234,.249,.26]:box('Embroidery',(d*x0,-.4,.5004),(.004,.477,.001),gold,0)
 for i in range(13):box('Stitch',(d*.216,-.187-.036*i,.5004),(.013,.013,.001),cream,0).rotation_euler.z=.785
 cx=d*.145
 cyl('Plate',(cx,-.297,.505),.135,.009,cream)
 ring((cx,-.297,.510),.132,.0035,teal);ring((cx,-.297,.51),.122,.0013,gold)
box('Plaster',(0,1,.94),(8,.12,4),wall)
box('Floor',(0,0,-.042),(8,8,.06),dark)
for i in range(-10,11):box('Wainscot',(i*.187,.91,.26),(.184,.048,.68),wood,.006)
box('Dado',(0,.87,.584),(6,.066,.052),dark)
for x0 in [-1.55,-.85,.81,1.56]:
 box('Window',(x0,.89,1),(.53,.04,.87),sky)
 for i in [-1,0,1]:
  box('Frame',(x0+.264*i,.841,1),(.036,.074,.914),oak)
  box('Frame',(x0,.841,1+.433*i),(.552,.074,.037),oak)
for h in [.69,1.22]:
 box('Shelf',(0,.792,h),(1.09,.17,.038),dark)
 for i in range(7):
  x0=(i-3)*.153
  m=[cream,teal,red,oak][i%4]
  ht=random.uniform(.085,.18)
  cyl('Preserves',(x0,.774,h+.019+ht/2),.055,ht,m)
  cyl('Lid',(x0,.774,h+.029+ht),.059,.021,wood)
  cyl('Band',(x0,.774,h+.034+ht*.56),.056,.015,gold)
for i in range(23):
 x0=(i-11)*.126
 o=box('Prayer flag',(x0,.59,1.19+.146*(x0*x0)),(.106,.006,.131),[gold,red,cream,teal][i%4])
 o.rotation_euler.y=-.24*x0
for d in [-1,1]:
 x0=d*.584
 cyl('Jug',(x0,-.357,.57),.061,.147,teal);ring((x0,-.357,.646),.059,.005,gold)
 for j in range(7):
  a=j*2.4
  o=orb('Herb',(x0+.046*cos(a),-.357+.046*sin(a),.684+random.random()*.052),(.029,.016,.096),leaf)
  o.rotation_euler=(0,.74,a)
foods=[]
for i in range(8):
 kind=['Baguette','Cookie'][i%2]
 if i<2:
  with bpy.data.libraries.load(str(root.parent/'Food'/(kind+'.blend'))) as (src,dst):dst.objects=['SM_'+kind]
  obj=dst.objects[0];obj.parent=None;obj.data.transform(obj.matrix_world);obj.matrix_world=Matrix.Identity(4)
  co=np.array([v.co[:] for v in obj.data.vertices]);co-=(co.min(0)+co.max(0))/2;co*=([.154,.102][i]/np.ptp(co[:,0]))
  obj.data.vertices.foreach_set('co',co.astype('f').ravel());obj.data.update()
 else:obj=foods[i%2].copy()
 s.collection.objects.link(obj);foods.append(obj)
def key(o,n,f):o.keyframe_insert(data_path=n,frame=f)
def tr(o,p,f,scale=None,rot=None):
 o.location=p;key(o,'location',f)
 if scale is not None:o.scale=scale;key(o,'scale',f)
 if rot is not None:o.rotation_euler=rot;key(o,'rotation_euler',f)

def sat(t):return max(0,min(1,t))
def ease(t):
 t=sat(t);return t*t*(3-2*t)
def curve(f,pts):
 for (a,x),(b,y) in zip(pts,pts[1:]):
  if f<=b:return x+(y-x)*ease((f-a)/(b-a))
 return pts[-1][1]
def pulse(f,t,w):return exp(-((f-t)/w)**2)
def rx(a):return Qu((1,0,0),a)
def rz(a):return Qu((0,0,1),a)
def ry(a):return Qu((0,1,0),a)
face=empty('Expression')
mouth=orb('Open mouth',(0,0,0),(1,1,1),ink,face)
tongue=orb('Tongue',(0,0,0),(1,1,1),pink,face)
smile=[orb('Contented grin',(0,0,0),(.004,.002,.002),ink,face) for _ in range(15)]
lids=[]
for d in [-1,1]:
 lid=orb('Sleepy eyelid',(0,0,0),(1,1,1),skin,face)
 slash=[]
 for i in range(-3,4):
  o=orb('Smile crease',(0,0,0),(.005,.002,.002),ink,face);slash.append(o)
 lids.append((lid,slash))
P=np.array([v.co[:] for v in body.data.vertices]);x,y,z=P.T
def shapename(n,offset):
 k=body.shape_key_add(name=n,from_mix=False);k.data.foreach_set('co',(P+offset).astype('f').ravel());return k
jaw=shapename('Bite',np.clip((.762-z)/.026,0,1)[:,None]*np.clip((z-.677)/.03,0,1)[:,None]*np.clip((-y-.015)/.048,0,1)[:,None]*[0,.005,-.029])
cheeks=shapename('Chew',np.exp(-((z-.766)/.028)**2-((abs(x)-.054)/.026)**2-((y+.059)/.048)**2)[:,None]*np.column_stack([np.sign(x)*.018,x*0-.009,x*0]))
throat=shapename('Gulp',np.exp(-((z-.691)/.021)**2-((y+.022)/.014)**2)[:,None]*[0,-.031,0])
jig=shapename('Belly bounce',np.where((np.arange(len(P))>=51009)[:,None],np.column_stack([x*.085,(y+.01)*.27,(z-.45)*-.19]),0))
jig.slider_min=-1
times=[31,47,62,76,89,101,112,123]
pats=[172,184,196]
for lab,f in [('Ready',1),('Bread',31),('Cookies',47),('Last bite',123),('Swallow',140),('Pop',146),('Pat',172),('Bliss',201)]:s.timeline_markers.new(lab,frame=f)
# Articulated limb solve in rig space; the shape drivers move the joint pivots.
pb=rig.pose.bones
rest={b.name:b.head_local.copy() for b in rig.data.bones}
prev={}
def qkey(o,q,f):
 if o.name in prev and prev[o.name].dot(q)<0:q=-q
 prev[o.name]=q.copy();o.rotation_mode='QUATERNION';o.rotation_quaternion=q;key(o,'rotation_quaternion',f)
def joint(n,world,parent):
 q=pb[n].bone.matrix_local.to_quaternion()
 qkey(pb[n],q.inverted()@parent.inverted()@world@q,f)
def target(p,d):return V((p[0]*d,p[1],p[2]))
def interp(A,B,t):return A.lerp(B,t)
# Scattered placement; angles and pickup depths are shared with the arm solve.
layout=[(-.118,-.219,-.19),(-.084,-.316,.72),(-.257,-.25,1.08),(.272,-.238,-.4),(.046,-.218,.14),(.111,-.363,1.07),(-.204,-.367,-.61),(.171,-.271,-.36)]
def menu(i):
 x,y,r=layout[i]
 return V((x,y,.51+(.021 if i%2==0 else .015)+(.002 if i in (0,4) else 0)))
def rotvec(a,b):return a.normalized().rotation_difference(b.normalized())
def kvalue(k,t):
 k.value=t;key(k,'value',f)
for f in range(1,217):
 w=curve(f,[(1,0),(140,0),(142,.11),(146,1.059),(149,.955),(153,1.018),(158,1)])
 pop=pulse(f,146,3)
 pat=sum(pulse(f,t,1.85) for t in pats)
 ripple=sum(-.94*pulse(f,t,1.55)+.72*pulse(f,t+2.6,1.9)-.32*pulse(f,t+5,2) for t in pats)
 chomp=sum(pulse(f,t,2.15) for t in times)
 opening=sum(pulse(f,t-1,2.5) for t in times)
 chew=sum(pulse(f,t+3,1.65)+.67*pulse(f,t+6.6,1.65) for t in times)
 stuffed=curve(f,[(1,0),(119,0),(126,1),(136,1),(140,0)])
 swallow=pulse(f,140,2)
 kvalue(gain,w);kvalue(jaw,opening+.22*chew);kvalue(cheeks,min(1,.59*chew+stuffed));kvalue(throat,swallow)
 kvalue(jig,ripple+pop*.7)
 slide=curve(f,[(1,0),(141,0),(149,.231),(155,.211),(162,.216)])
 root=V((0,slide,.016*w+.022*pop))
 tr(chair,(0,slide,0),f);tr(rig,root,f)
 reachlean=sum((.32 if i in [4,5,6] else .21 if i in [2,3] else .085)*pulse(f,t-10,3.9) for i,t in enumerate(times))
 lean=reachlean+.035+.025*sin(f*.21)+.076*chomp+.079*stuffed-.112*w-.1*pop+.03*pat
 spine=rx(lean);head=rx(lean-.5*reachlean+.126*chomp+.064*chew-.29*pulse(f,136,4)+.175*swallow+.11*w+.046*sin(f*.46))@rz(.117*sin((f-22)*.205)*(1-w))@ry(.055*sin(f*.19))
 joint('Spine',spine,Qu());joint('Head',head,spine)
 base=V((0,0,.408-.018*w))
 def upper(pt):return base+spine@(pt-base)
 hp=upper(V((0,.014+.013*w,.726+.002*w)))
 tr(face,root+hp,f);qkey(face,head,f)
 mouthpt=V((0,-.109-.018*w,.028-.012*opening-.004*w))
 tr(mouth,mouthpt,f,(.023+.008*opening,.005,.002+.017*opening+.003*chew))
 tr(tongue,mouthpt+V((0,-.004,-.009*opening)),f,(.016*opening,.002,.005*opening))
 blink=max([pulse(f,t,1.16) for t in [13,52,84,115,137,147,160]]+[ease((f-161)/5)])
 for d,(lid,sl) in zip([-1,1],lids):
  c=V((d*(.028+.002*w),-.106-.007*w,.104+.001*w))
  tr(lid,c,f,(.03*blink,.03*blink,.034*blink))
  for j,o in enumerate(sl):
   h=j-3
   tr(o,c+V((h*.005,-.030+.00055*h*h,-.003+.004*cos(h*.66))),f,(.004*blink,.0018*blink,.0015*blink))
 for j,o in enumerate(smile):
  h=(j-7)/7;grin=ease((f-153)/9)
  tr(o,(.032*h,-.163+.012*h*h,.016+.01*h*h),f,(.004*grin,.002*grin,.002*grin))
 bite=hp+head@mouthpt
 for d,k in [(-1,'.R'),(1,'.L')]:
  def point(n,v):return rest[n+k].lerp(target(v,d),w)
  thigh=point('Thigh',(.117,0,.255));knee=point('Shin',(.120,-.008,.148));foot=point('Foot',(.121,.005,.061))
  thighq=rotvec(knee-thigh,V((.13*d,-1,-.16-.17*w)))
  shinQ=rx(.05+.13*sin(f*.28+d)*(.5+.5*chomp))
  joint('Thigh'+k,thighq,Qu());joint('Shin'+k,shinQ,thighq);joint('Foot'+k,Qu(),shinQ)
  a=point('UpperArm',(.19,.028,.63));e=point('Forearm',(.31,.028,.53));b=point('Hand',(.402,.016,.44))
  shoulder=upper(a)
  palm=target((.183,-.147,.601+.012*sin(f*.26)),d)
  handdir=target((-.53,-.84,-.14),d)
  for i,t in enumerate(times):
   if d!=(1 if i%2 else -1):continue
   u=f-t;pickup=menu(i)
   to=curve(u,[(-21,0),(-11,1),(-9,1),(-2,0)])
   reach=curve(u,[(-10,0),(-1,1),(1,1),(9,0)])
   if -21<=u<=10:
    start=pickup+target((-.006,.04,.023),d)
    end=bite+target((.048,-.056,-.01),d)
    palm=palm.lerp(start,to).lerp(end,reach)
    palm.z+=.036*pulse(u,-6,2)
    handdir=handdir.lerp(target((-.48,-.85,-.16),d),to).lerp(target((-.7,.32,.42),d),reach)
    if -10<=u<=3:
     amt=curve(u,[(-10,0),(-2,.77),(1,1)])
     pos=palm.lerp(bite,amt*.81)+target((.006,-.04,-.023),d)*(1-amt)
     sc=curve(u,[(-10,1),(-3,1),(0,.57),(2,0)])
     tr(foods[i],root+pos,f,(sc,)*3,(amt*1.21,d*amt*.32,layout[i][2]*(1-amt)+d*amt*.52))
   if u==-11 or f==1:tr(foods[i],pickup,f,(1,)*3,(0,0,layout[i][2]))
  flare=curve(f,[(1,0),(137,0),(145,1),(151,.89),(164,0)])
  palm=palm.lerp(target((.424,-.091,.731),d),flare)
  handdir=handdir.lerp(target((.72,-.05,.62),d),flare)
  settle=ease((f-151)/13)
  tap=curve(f,[(1,0),(165,0),(172,1),(178,0),(184,1),(190,0),(196,1),(204,.84)]) if d==1 else .93
  palm=palm.lerp(upper(target((.137+.061*(1-tap),-.223-.099*(1-tap),.473+.073*(1-tap) if d==1 else .432),d)),settle)
  handdir=handdir.lerp(target((-.88,-.47,-.27),d),settle).normalized()
  wrist=palm-handdir*(.052+.01*w)
  vec=wrist-shoulder
  l1=(e-a).length;l2=(b-e).length
  dist=min(vec.length,l1+l2-.0001);axis=vec.normalized()
  pole=target((1,.22,-1),d);pole=(pole-axis*axis.dot(pole)).normalized()
  along=(l1*l1-l2*l2+dist*dist)/(2*dist)
  elbow=shoulder+axis*along+pole*math.sqrt(max(0,l1*l1-along**2))
  upperq=rotvec(e-a,elbow-shoulder)
  lowerq=rotvec(b-e,shoulder+axis*dist-elbow)
  handq=rotvec(target((.05,-.002,-.087),d),handdir)
  joint('UpperArm'+k,upperq,spine);joint('Forearm'+k,lowerq,upperq);joint('Hand'+k,handq,lowerq)

for i,t in enumerate(times):
 for j in range(7):
  o=orb('Crumb',(0,0,0),(.003,)*3,random.choice([gold,oak,cream]))
  start=V((.016*random.uniform(-1,1),-.156,.745))
  vel=V((random.uniform(-.024,.024),random.uniform(-.024,-.007),random.uniform(.004,.029)))
  size=random.uniform(.002,.005)
  for h in range(14):
   p=start+vel*h;p.z=max(.522,p.z-.0034*h*h)
   tr(o,p,t+h-1,(size if 0<h<13 else 0,)*3)
for i,t in enumerate(times):
 p=menu(i)
 for j in range(5):
  o=orb('Crust',p+V((random.uniform(-.054,.054),random.uniform(-.03,.03),.511-p.z)),(.003,)*3,random.choice([oak,gold,ink]))
  o.scale=(0,)*3;key(o,'scale',t-10);o.scale=(.004,.003,.002);key(o,'scale',t-8)
cam=s.camera;cam.data.type='PERSP';cam.data.lens=53
camera_moves=[(1,24,2.18,1.34,.654),(48,9,1.82,1.19,.697),(98,-12,1.74,1.08,.713),(124,-6,1.48,.88,.759),(139,0,1.33,.84,.782),(147,0,2.24,1.14,.66),(160,5,2.08,1.28,.69),(216,19,1.9,1.28,.721)]
for f in range(1,217):
 az,dist,height,look=[curve(f,[(r[0],r[i]) for r in camera_moves]) for i in range(1,5)]
 az*=pi/180
 p=V((dist*sin(az),-dist*cos(az),height));aim=V((0,0,look))
 tr(cam,p,f,rot=(aim-p).to_track_quat('-Z','Y').to_euler())
cam.data.dof.use_dof=True;cam.data.dof.focus_object=face;cam.data.dof.aperture_fstop=2.9
for l in list(s.objects):
 if l.type=='LIGHT':l.data.energy=92;l.data.color=(1,.85,.69)
bpy.ops.object.light_add(type='AREA',location=(.79,.49,1.65));l=bpy.context.object
l.rotation_euler=(V((0,0,.59))-l.location).to_track_quat('-Z','Y').to_euler()
l.data.energy=49;l.data.size=.88;l.data.color=(1,.73,.39)
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.58,.67,.8,1)
s.render.resolution_x=768;s.render.resolution_y=432
s.render.use_persistent_data=True;s.cycles.samples=6;s.cycles.max_bounces=2
s.cycles.use_denoising=True
s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath='//Feast.mp4'
s.frame_set(1)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.overlay.show_overlays=False;sp.shading.color_type='TEXTURE'
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).resolve().parent/'Feast.blend'))

