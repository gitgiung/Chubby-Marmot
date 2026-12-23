import bpy, math, os, numpy as np
from mathutils import Vector,Quaternion
from math import sin,cos,pi,sqrt
os.chdir(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('../Rancher-04/Rancher04.blend'))
o=bpy.data.objects['Rancher04']
s=bpy.context.scene
s.render.fps=24
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='DESELECT')
a=bpy.data.armatures.new('Rancher')
rig=bpy.data.objects.new('RancherRig',a)
s.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,start,end,parent=None):
 b=a.edit_bones.new(name)
 b.head=Vector(start)*.001;b.tail=Vector(end)*.001
 if parent:b.parent=a.edit_bones[parent]
bone('Root',(0,0,0),(0,0,95))
bone('Hips',(0,0,318),(0,0,430),'Root')
bone('Spine',(0,0,430),(0,0,540),'Hips')
bone('Chest',(0,0,540),(0,20,661),'Spine')
bone('Neck',(0,20,661),(0,26,718),'Chest')
bone('Head',(0,26,718),(0,26,980),'Neck')
for d,k in [(1,'.L'),(-1,'.R')]:
 def chain(names,points,parent):
  for n,p,q in zip(names,points,points[1:]):
   bone(n+k,(d*p[0],*p[1:]),(d*q[0],*q[1:]),parent)
   parent=n+k
 chain(['Shoulder','UpperArm','Forearm','Hand'],[(38,16,626),(170,20,638),(295,21,548),(390,24,451),(474,22,361)],'Chest')
 chain(['Thigh','Shin','Foot','Toe'],[(111,0,342),(127,12,192),(127,22,65),(127,-80,30),(127,-135,26)],'Hips')
bpy.ops.object.mode_set(mode='OBJECT')
a.display_type='OCTAHEDRAL'
def smooth(v):
 t=max(0,min(1,v));return t*t*(3-2*t)
def weights(x,y,z):
 k='.L' if x>0 else '.R';x=abs(x)
 if 700>z>320 and x>144 and x>176+(584-z)*.78:
  t=x*.57+(780-z)*.43
  mix=smooth((x-144)/87)
  f=smooth((t-230)/78);h=smooth((t-338)/48)
  return {'Chest':1-mix,'UpperArm'+k:mix*(1-f),'Forearm'+k:mix*(f-h),'Hand'+k:mix*h}
 if z<375:
  leg=smooth((350-z)/165)*smooth((x+8)/95)
  # Limit robe distortion on strides and blend toward the uncovered legs.
  hem=smooth((z-151)/39)*smooth((math.hypot(x*.75,y)-102)/59)
  leg=(1-(1-leg)*smooth((z-149)/43))*(1-.93*hem)
  shin=smooth((215-z)/64)
  foot=smooth((94-z)/48)
  toe=smooth((-y-67)/46)*foot
  return {'Hips':1-leg,'Thigh'+k:leg*(1-shin),'Shin'+k:leg*(shin-foot),'Foot'+k:leg*foot-toe,'Toe'+k:toe}
 t=smooth((z-422)/92);c=smooth((z-490)/95)
 n=smooth((z-637)/52);h=smooth((z-671)/38)
 return {'Hips':1-t,'Spine':t-c,'Chest':c-n,'Neck':n-h,'Head':h}
def bind(obj,face=False):
 g={b.name:obj.vertex_groups.new(name=b.name) for b in a.bones}
 for v in obj.data.vertices:
  for key,w in ({'Head':1} if face else weights(*(v.co*1000))).items():
   if w>0:g[key].add([v.index],w,'REPLACE')
 obj.parent=rig
 obj.modifiers.new('Skin','ARMATURE').object=rig
bind(o)
# Feather the sleeve boundary along the surface without bridging the armpit.
def soften_sleeves():
 verts=o.data.vertices
 edges=np.array([e.vertices[:] for e in o.data.edges])
 i,j=np.concatenate([edges,edges[:,::-1]]).T
 count=np.bincount(i,minlength=len(verts)).clip(min=1)
 w=np.zeros((len(verts),len(o.vertex_groups)))
 amount=np.zeros(len(verts))
 for v in verts:
  x,y,z=v.co*1000
  amount[v.index]=smooth((abs(x)-105)/65)*smooth((340-abs(x))/90)*smooth((z-455)/65)*smooth((715-z)/47)
  for g in v.groups:w[v.index,g.group]=g.weight
 for _ in range(9):
  avg=np.zeros_like(w)
  np.add.at(avg,i,w[j])
  w+=(avg/count[:,None]-w)*(.72*amount[:,None])
 for ix in np.flatnonzero(amount):
  v=verts[int(ix)]
  for g in list(v.groups):o.vertex_groups[g.group].remove([v.index])
  keep=w[ix].argsort()[-4:]
  for group in keep:
   val=w[ix,group]/w[ix,keep].sum()
   if val>1e-6:o.vertex_groups[int(group)].add([v.index],val,'REPLACE')
soften_sleeves()
# Recess the old pupils under the moving eye surfaces
for v in o.data.vertices:
 x,y,z=v.co*1000
 if y<-37:
  r=math.hypot(abs(x+2)-56,z-865)
  v.co.y+=.018*smooth((43-r)/10)
 if abs(x)<38 and y<-85 and 751<z<790:
  t=smooth((38-abs(x))/18)*smooth((790-z)/9)*smooth((z-751)/12)
  v.co.y=(y*(1-t)+(-116+.012*x*x+.002*(z-776)**2)*t)*.001
o.data.update()
# Curl the joined fingers around the palm in the local sleeve frame.
o.shape_key_add(name='Basis')
for title,amount in [('HalfGrip',.5),('Fist',1.)]:
 grip=o.shape_key_add(name=title,from_mix=False)
 for vert in grip.data:
  x,y,z=vert.co*1000
  d=1 if x>0 else -1
  u=(abs(x)-390-z+451)/sqrt(2)
  v=(abs(x)-390+z-451)/sqrt(2)
  if u<0 or abs(v)>75 or abs(x)<300:continue
  thumb=smooth((-v-19)/18)*smooth((24-y)/20)
  flex=smooth(u/55)*amount
  start=48-8*smooth((y-55)/40)
  arc=max(0,u-start)
  radius=20.5/amount
  angle=min(3.95,arc/radius)
  width=v+4
  nu=min(u,start)+(radius+width)*sin(angle)
  nv=-4-radius+(radius+width)*cos(angle)
  nu+=thumb*flex*(u+6-nu)
  nv+=thumb*flex*(-55-nv)
  y+=thumb*flex*46+(1-thumb)*flex*(43-y)*.075
  vert.co=(d*(390+(nu+nv)/sqrt(2))*.001,y*.001,(451+(nv-nu)/sqrt(2))*.001)
M=[]
def mat(n,col,rough=.62):
 m=bpy.data.materials.new(n);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*col,1)
 bs.inputs['Roughness'].default_value=rough
 m.diffuse_color=(*col,1);M.append(m);return len(M)-1
white=mat('Sclera',(.96,.85,.74),.38)
black=mat('Pupil',(.009,.005,.004),.26)
lid=mat('Eyelid',(.86,.315,.105))
rim=mat('Contour',(.205,.048,.018))
mouth=mat('Mouth',(.051,.006,.004))
teeth=mat('Ivory',(.95,.77,.57))
tongue=mat('Tongue',(.57,.073,.063))
water=mat('Tear',(.27,.71,.94),.16)
# Parameterized surfaces in millimeters
names=['Neutral','Suspicious','Surprised','Angry','Shout','Resigned']
def build(i,blink=False):
 V=[];F=[];I=[]
 def grid(m,n,j,fn):
  p=len(V)
  for b in range(j+1):
   for u in range(n+1):
    V.append(fn(2*u/n-1,b/j))
    if b and u:
     q=len(V)-1;F.append((q-n-2,q-n-1,q,q-1));I.append(m)
 def orb(m,x,y,z,w,d,h,tip=0):
  def point(u,t):
   r=sin(pi*t)*(1+tip*(.5-t))
   return x+w*r*sin(pi*u),y-d*r*cos(pi*u),z-h*cos(pi*t)
  grid(m,20,12,point)
 for sign in (-1,1):
  cx=-2+sign*56
  def eye(u,z,extra=0):
   return cx+39*u,-73+17*sign*u-27*sqrt(max(0,1-u*u-(z/40)**2))-extra,865+z
  def edge(u):
   b=40*sqrt(max(0,1-u*u))
   top=[45,-3 if sign<0 else 45,45,6+18*sign*u,6+18*sign*u,1-5*sign*u][i]
   return -b,(-.2*b if blink else min(b,max(-b,top))),b
  def segment(u,v,k):
   low,mid,up=edge(u)
   r=min(1.6,(up-mid)*.45)
   z=[low,mid if blink else low,mid,mid+r,up]
   return eye(u,z[k]*(1-v)+z[k+1]*v)
  # All bands share their boundary positions. Wrap the outer rim
  # back behind the recessed socket, including the temporal side.
  for k,m in enumerate([lid,white,rim,lid]):grid(m,48,18 if k in (1,3) else 6,lambda u,v:segment(sin(u*pi/2),v,k))
  def socket(u,v,k):
   # Continue each lid around the globe so the side view does not
   # expose a white crescent when the eyelid is lowered.
   u=-sin(u*pi/2)
   x,y,z=segment(u,v,k)
   r=sqrt(max(0,1-u*u-((z-865)/40)**2))
   return x,y+74*r,z
  for k,m in enumerate([lid,white,rim,lid]):grid(m,48,18 if k in (1,3) else 6,lambda u,v:socket(u,v,k))
  u=[-.15*sign,-.40,-.19*sign,-.25*sign,-.25*sign,-.1*sign][i]
  z=[-2,-11 if sign<0 else -3,-29,-5,-5,-6][i]
  x,y,z=eye(u,z)
  orb(black,x,y+10*blink,z,7.7,3.8,7.7)
 # Mouth follows convex chin
 def pos(x,z,d=0):return x,-119.7+.013*x*x+.001*(z-775)**2-d,z
 def bounds(u):
  r=sqrt(max(0,1-u*u))
  mid=[776,776,771,770-10*u*u,756-4*u*u,773-7*u*u-2*cos(2*pi*u)][i]
  h=[2.8,2.8,10,10,28,3.3][i]*r
  return [14,14,10,38,42,33][i]*u,mid-h,mid+h
 def opening(u,t):
  x,l,h=bounds(u)
  return pos(x,l+(h-l)*t,-.8)
 grid(mouth,44,16,opening)
 for row in [0,1]:
  for j in range(6):
   def tooth(u,v):
    q=((j+.5+u*.485)/3-1)*.92
    x,l,h=bounds(q)
    a1=1 if i==3 or (row==1 and i==4) else 0
    if not a1:return pos(x,l+.1 if not row else h-.1,-5)
    b=(h+l)*.5
    low,high=(b+.45,h-1) if row else (l+1,b-.45)
    if i==4:low=h-10;high=h-1
    return pos(x,low+(high-low)*v,1.35+.55*(1-u*u)*sin(pi*v))
   grid(teeth,6,5,tooth)
 def lip(u,v):
  if i!=4:return pos(u*9,bounds(u*.71)[1]+1,-2)
  x,l,h=bounds(u*.71)
  return pos(x,l+.4+16*v*sqrt(1-u*u),1.9)
 grid(tongue,24,8,lip)
 orb(water,81,-86 if i==5 else -30,814 if i==5 else 830,8,8,19,.95)
 return np.array(V)*.001,F,I

verts,faces,ids=build(0)
m=bpy.data.meshes.new('ExpressionMesh')
m.from_pydata(verts.tolist(),[],faces);m.update()
face=bpy.data.objects.new('Expressions',m);s.collection.objects.link(face)
for material in M:m.materials.append(material)
for p,j in zip(m.polygons,ids):p.material_index=j;p.use_smooth=True
bind(face,True)
face.shape_key_add(name='Basis')
for i in range(1,6):
 key=face.shape_key_add(name=names[i],from_mix=False)
 key.data.foreach_set('co',build(i)[0].astype('f').ravel())
key=face.shape_key_add(name='Blink',from_mix=False)
key.data.foreach_set('co',build(0,True)[0].astype('f').ravel())
from runpy import run_path
profile=run_path('../eye_profile.py')
profile['fit_eyes'](face.data, 0)
profile['seat_eyes'](face.data, 0)
# Skin overlay with vertex gradient
mesh=o.data
# Clear the static mouth in the rig copy, using surrounding skin texels.
img=bpy.data.images['model_basecolor']
w=img.size[0]
pix=np.empty((w,w,4),dtype='f')
img.pixels.foreach_get(pix.ravel())
uv=mesh.uv_layers.active.data
sample={}
for p in mesh.polygons:
 xyz=np.array([mesh.vertices[j].co[:] for j in p.vertices])*1000
 x,y,z=xyz.mean(0)
 if z>850:
  for j,k in zip(p.vertices,p.loop_indices):
   u,v=uv[k].uv;sample[j]=pix[int(v*w)%w,int(u*w)%w,:3].copy()
 eye_region=y<-12 and abs(z-865)<65 and abs(x)<120
 if not eye_region and (abs(x)>43 or y>-88 or abs(z-776)>36):continue
 tri=np.array([uv[k].uv[:] for k in p.loop_indices])*w-.5
 low=np.maximum(0,np.floor(tri.min(0)).astype(int))
 high=np.minimum(w,np.ceil(tri.max(0)).astype(int)+1)
 Y,X=np.mgrid[low[1]:high[1],low[0]:high[0]]
 bc=(np.stack([X,Y],-1)-tri[0])@np.linalg.pinv(tri[1:]-tri[0])
 pos=xyz[0]+bc@(xyz[1:]-xyz[0])
 r=np.hypot((pos[:,:,0]+1)/22,(pos[:,:,2]-776)/9)
 if eye_region:
  r=np.hypot((np.abs(pos[:,:,0]+2)-56)/37,(pos[:,:,2]-865)/38)
 mask=(bc.min(2)>=-.03)&(bc.sum(2)<=1.03)&(r<1.25)
 f=np.clip((1.25-r[mask])*3,0,1)[:,None]
 dest=pix[Y[mask],X[mask],:3]
 pix[Y[mask],X[mask],:3]=dest*(1-f)+f*np.array([.92,.57,.32])
img.pixels.foreach_set(pix.ravel());img.update();img.pack()

idx={};polys=[];coords=[];colors=[];delta=[]
for p in mesh.polygons:
 if min(mesh.vertices[j].co.z for j in p.vertices)<.874:continue
 poly=[]
 for j in p.vertices:
  if j not in idx:
   v=mesh.vertices[j];x,y,z=v.co*1000
   # Follow the bare scalp around the crown. Keep the grey hair out
   # of the flush using the original texture's skin chroma.
   red,green,blue=sample[j]
   skin=smooth((float(red-blue)-.19)/.19)
   t=smooth((z-883)/58)*skin
   idx[j]=len(coords)
   coords.append(v.co-v.normal*.00042)
   delta.append(v.co+v.normal*(.0015*t-.00016))
   colors.append((t,0,0,1))
  poly.append(idx[j])
 polys.append(poly)
mm=bpy.data.meshes.new('Scalp')
mm.from_pydata(coords,[],polys);mm.update()
flush=bpy.data.objects.new('Flush',mm);s.collection.objects.link(flush)
for p in mm.polygons:p.use_smooth=True
uvmap=mm.uv_layers.new(name='HeatUV')
for loop in mm.loops:uvmap.data[loop.index].uv=(.01+.98*colors[loop.vertex_index][0],.5)
heat=bpy.data.images.new('HeatRamp',width=256,height=8,alpha=False)
ramp=np.ones((8,256,4),dtype='f')
for j in range(256):
 t=max(0,min(1,(j/255-.01)/.98))
 ramp[:,j,:3]=(1-t)*np.array([.93,.573,.316])+t*np.array([.95,.216,.145])
heat.pixels.foreach_set(ramp.ravel());heat.update()
heat.filepath_raw=os.path.abspath('HeatRamp.png')
heat.file_format='PNG';heat.save();heat.pack()
mt=M[mat('Blush',(.95,.08,.05))]
nt=mt.node_tree
vc=nt.nodes.new('ShaderNodeTexImage');vc.image=heat
nt.links.new(vc.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
mm.materials.append(mt)
bind(flush,True)
flush.shape_key_add(name='Basis')
for n in names[3:5]:
 key=flush.shape_key_add(name=n,from_mix=False)
 for v,p in zip(key.data,delta):v.co=p
def show(i):
 for obj in [face,flush]:
  for k in obj.data.shape_keys.key_blocks[1:]:k.value=float(k.name==names[i])
objs=[o]
s.render.engine='CYCLES'
s.cycles.samples=5
s.cycles.use_denoising=True
s.render.resolution_x=s.render.resolution_y=320
s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
s.world.node_tree.nodes.get("Background").inputs[0].default_value=(.74,.74,.74,1)
s.view_settings.view_transform='Standard'
pts=[o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
lo=Vector(tuple(map(min,zip(*pts))))
hi=Vector(tuple(map(max,zip(*pts))))
print(lo,hi)
center=(lo+hi)/2
h=max(hi-lo)
def place(o,v):
 o.location=center+Vector(v)*h
 o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=h*1.13
cam.data.clip_end=h*20
cam.data.clip_start=h*.001
for v,p in [((-2,-3,4),240),((2,1,2),120)]:
 bpy.ops.object.light_add(type='AREA')
 l=bpy.context.object
 place(l,v)
 l.data.energy=p*h*h
 l.data.size=h*3

def test():
 place(cam,(0,-3,0));cam.location.z=.85;cam.data.ortho_scale=.38
 for i in range(6):
  show(i)
  s.render.filepath=os.path.abspath(names[i]+'.png')
  bpy.ops.render.render(write_still=True)


s.frame_start=1;s.frame_end=144
def rot(name,axis,degrees):
 b=rig.pose.bones[name]
 b.rotation_mode='QUATERNION'
 b.rotation_quaternion=Quaternion(b.bone.matrix_local.to_3x3().inverted()@Vector(axis),math.radians(degrees))
 b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
X=(1,0,0);Y=(0,1,0);Z=(0,0,1)
poses=[(0,0,0,0,0,0),(1,-2,0,0,1,0),(2,7,-12,0,3,0),(3,12,0,-6,8,0),(4,5,0,6,10,0),(5,17,4,-8,2,0)]
for i,n in enumerate(names):
 s.timeline_markers.new(n,frame=1+i*24)
for i,(idx,nod,turn,lean,arms,_) in enumerate(poses):
 for offset,factor in [(0,.93),(6,1),(15,1),(18,.95)]:
  frame=i*24+1+offset
  show(idx)
  for ob in (face,flush):
   for key in ob.data.shape_keys.key_blocks[1:]:
    key.keyframe_insert(data_path='value',frame=frame)
  rot('Neck',Z,turn*factor)
  rot('Head',X,nod*factor+(1 if offset==6 else 0))
  rot('Spine',X,lean*factor)
  rot('Chest',X,1.5*sin(frame*pi/24))
  for d,k in [(1,'.L'),(-1,'.R')]:
   rot('UpperArm'+k,Y,d*(17-arms*factor))
   rot('Forearm'+k,Z,-d*(9+arms*factor))
   rot('Hand'+k,Y,-d*3)
# In-place loops, with explicit repeated endpoint for each cycle.
s.frame_end=488
s.timeline_markers.new('GiveUp',frame=405)
s.timeline_markers.new('Shout',frame=357)
s.timeline_markers.new('Angry',frame=309)
s.timeline_markers.new('Detect',frame=260)
s.timeline_markers.new('Run',frame=243)
s.timeline_markers.new('Idle',frame=145)
s.timeline_markers.new('Walk',frame=218)
bones=rig.pose.bones
def Q(axis,angle):
 return Quaternion(axis,math.radians(angle))
def pose(n,q):
 b=bones[n]
 r=b.bone.matrix_local.to_quaternion()
 b.rotation_mode='QUATERNION'
 b.rotation_quaternion=r.inverted()@q@r
 b.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=n)
def translate(n,vec):
 b=bones[n]
 b.location=b.bone.matrix_local.to_quaternion().inverted()@vec
 b.keyframe_insert(data_path='location',frame=frame,group=n)
soles={}
for d in [-1,1]:
 soles[d]=min(v.co.z for v in o.data.vertices if v.co.x*d>0 and v.co.z<.04)
def leg(d,k,move,step,lift,pitch=0):
 # Analytic two-link solve in armature space, knee pointing forward.
 u,l=bones['Thigh'+k].bone,bones['Shin'+k].bone
 p=u.head_local+move
 ankle=l.tail_local+Vector((0,step,lift-soles[d]))
 delta=ankle-p
 length=delta.length
 assert length<u.length+l.length,(frame,length)
 line=delta.normalized()
 pole=Vector((d*.10,-1,0))
 pole=(pole-line*pole.dot(line)).normalized()
 dist=(length**2+u.length**2-l.length**2)/(2*length)
 knee=p+line*dist+pole*sqrt(max(0,u.length**2-dist**2))
 thigh=(u.tail_local-u.head_local).rotation_difference(knee-p)
 shin=(l.tail_local-l.head_local).rotation_difference(ankle-knee)
 pose('Thigh'+k,thigh)
 pose('Shin'+k,thigh.inverted()@shin)
 pose('Foot'+k,shin.inverted()@Q(X,pitch))
# Keep the expression sequence intact before the new curves start.
frame=144
translate('Hips',Vector((0,0,0)))
for k in ['.L','.R']:
 for n in ['Thigh','Shin','Foot']:pose(n+k,Quaternion())
for frame in range(145,243):
 walk=frame>=218
 j=frame-(218 if walk else 145)
 t=2*pi*j/(24 if walk else 72)
 sway=sin(t-.24) if walk else sin(t)
 breath=sin(t) if not walk else -cos(2*t)
 shift=Vector((sway*(.028 if walk else .005),0,(-.022-.011*cos(2*t-.48)) if walk else -.005+.0018*breath))
 translate('Hips',shift)
 glance=0 if walk else 10*smooth((j-11)/10)*(1-smooth((j-30)/12))-5*smooth((j-44)/8)*(1-smooth((j-57)/12))
 pose('Spine',Q(Y,sway*(2.8 if walk else .7))@Q(X,-4 if walk else -.7*breath))
 pose('Chest',Q(Z,4*cos(t) if walk else .9*breath)@Q(X,1.3*breath))
 pose('Neck',Q(Z,glance-(3*cos(t) if walk else 0)))
 pose('Head',Q(Y,-1.8*sway if walk else -.5*sway)@Q(X,(6+1.8*sin(2*t-.7)) if walk else 1.8+1.4*sin(t-.6)))
 for d,k in [(1,'.L'),(-1,'.R')]:
  swing=d*cos(t-.16) if walk else .08*sin(t-.5)
  pose('UpperArm'+k,Q(X,21*swing)@Q(Y,d*(23-1.4*breath)))
  pose('Forearm'+k,Q(Z,-d*(13+4*swing))@Q(X,-9+5*swing))
  pose('Hand'+k,Q(Y,-d*3)@Q(X,4*swing))
  step=lift=0
  if walk:
   phase=(j+(12 if d<0 else 0))%24
   if phase<=14:
    step=(phase-7)*.011
   else:
    v=(phase-14)/10
    step=.077*(1-2*smooth(v))+.11*v*(1-v)*(1-2*v)
    lift=.046*sin(pi*v)**2
  leg(d,k,shift,step,lift)
 show(0)
 face.data.shape_keys.key_blocks['Blink'].value=max(0,1-abs(j-17)/2) if not walk else 0
 for ob in (face,flush):
  for key in ob.data.shape_keys.key_blocks[1:]:
   key.keyframe_insert(data_path='value',frame=frame)
# Fast chase. Each boot plants for five intervals, then kicks back
# before the knee leads it past the supporting leg. Distances in mm.
stride=[-75,-45,-15,15,45,75,105,132,149,142,108,53,-9,-68,-106,-102]
clearance=[0,0,0,0,0,0,56,88,99,95,88,85,82,74,61,39]
pitch=[0,0,0,0,0,0,12,25,34,35,29,17,3,-9,-12,-6]
for frame in range(243,260):
 j=(frame-243)%16
 t=2*pi*j/16
 sway=sin(t+.46)
 pump=cos(t+.38)
 bounce=[-19,-36,-48,-46,-35,-23,4,9][j%8]
 shift=Vector((.023*sway,0,bounce*.001))
 translate('Hips',shift)
 pose('Spine',Q(Y,5*sway)@Q(X,15+2.5*sin(2*t)))
 pose('Chest',Q(Z,10*pump)@Q(X,3+3*sin(2*t-.6)))
 pose('Neck',Q(Z,-8*pump))
 pose('Head',Q(Y,-3*sin(t+.04))@Q(X,-9-4*sin(2*t-.85)))
 for d,k in [(1,'.L'),(-1,'.R')]:
  phase=(j+(8 if d<0 else 0))%16
  leg(d,k,shift,.001*stride[phase],.001*clearance[phase],pitch[phase])
  swing=d*pump
  pose('UpperArm'+k,Q(X,55*swing-7)@Q(Y,d*(16-7*swing)))
  pose('Forearm'+k,Q(Z,-d*(24-10*swing))@Q(X,-31+21*swing))
  pose('Hand'+k,Q(Y,-d*(10+9*cos(2*t)))@Q(X,14*sin(t)*d))
 show(3)
 for ob in (face,flush):
  for key in ob.data.shape_keys.key_blocks[1:]:
   key.keyframe_insert(data_path='value',frame=frame)
run_end={b.name:b.rotation_quaternion.copy() for b in bones}
run_shift=shift.copy()
# Detect is a one-shot. The feet return to their starting marks so
# gameplay can blend to either a chase or a stationary reaction.
for frame in range(260,309):
 j=frame-260
 def curve(*keys):
  for (start,x),(end,y) in zip(keys,keys[1:]):
   if j<=end:return x+(y-x)*smooth((j-start)/(end-start))
  return keys[-1][1]
 def key(*vals):return curve(*zip((0,5,10,14,16,20,24,27,32,38,48),vals))
 flight=max(0,1-((j-20)/4)**2)
 jump=.136*flight
 shift=Vector((key(0,3,-6,-8,0,5,0,-6,4,0,0),
               key(0,0,-8,14,3,42,8,23,0,3,0),
               key(-5,-4,-12,-54,-3,-23,-5,-62,-6,-16,-8)))*.001
 shift.z+=jump
 translate('Hips',shift)
 lean=key(0,1,9,15,-3,-16,-9,13,2,7,4)
 pose('Spine',Q(X,.72*lean)@Q(Y,key(0,1,-3,-4,0,3,1,-3,1,0,0)))
 pose('Chest',Q(X,.28*lean))
 pose('Neck',Q(Z,key(0,-12,2,1,0,0,-2,0,1,0,0)))
 pose('Head',Q(X,key(1,2,16,13,10,22,19,9,6,13,9))@Q(Y,key(0,2,-5,-6,0,2,1,-2,1,0,0)))
 for d,k in [(1,'.L'),(-1,'.R')]:
  leg(d,k,shift,d*.042*flight,jump+.038*flight,flight*(4+d*10))
  spread=key(23,22,17,24,-7,-64,-48,-11,0,13,17)
  elbow=key(-13,-13,-19,-12,-23,-24,-27,-26,-20,-19,-17)
  pose('UpperArm'+k,Q(X,key(0,1,-3,16,-2,-17,-9,7,0,1,0))@Q(Y,d*spread+flight*7))
  pose('Forearm'+k,Q(Z,d*elbow)@Q(X,key(-9,-9,-12,-6,-22,-19,-21,-26,-16,-14,-12)))
  pose('Hand'+k,Q(Y,d*key(-3,-4,-9,6,13,-16,-22,12,-12,-5,-4)))
 show(0)
 keys=face.data.shape_keys.key_blocks
 keys['Suspicious'].value=curve((0,0),(5,0),(9,.9),(11,.9),(13,0))
 keys['Blink'].value=curve((0,0),(11,0),(13,1),(14,.5),(15,0))
 keys['Surprised'].value=curve((0,0),(13,0),(15,1),(31,1),(38,.87),(48,1))
 for ob in (face,flush):
  for sk in ob.data.shape_keys.key_blocks[1:]:
   sk.keyframe_insert(data_path='value',frame=frame)
# Hold the last Detect pose, then wind up and shake in two bursts.
for frame in range(309,357):
 j=frame-309
 def ramp(a,b):return smooth((j-a)/(b-a))
 hold=ramp(6,16)-.28*ramp(38,47)
 squeeze=ramp(3,12)
 burst=ramp(12,16)-ramp(22,26)+ramp(26,29)-ramp(38,44)
 tremor=burst*sin(j*2*pi/3.7)
 counter=burst*sin(j*2*pi/3.7-1.2)
 wind=ramp(0,6)-ramp(6,14)
 shift=Vector((.005*tremor,.004*wind,-.008-.022*hold+.003*counter))
 translate('Hips',shift)
 pose('Spine',Q(Y,1.3*tremor)@Q(X,2.88+7*wind-4*hold+counter))
 pose('Chest',Q(Z,3*tremor)@Q(X,1.12-5*hold+2*counter))
 pose('Neck',Q(Z,-2*tremor))
 pose('Head',Q(X,9+7*hold+2*counter)@Q(Y,-2*tremor))
 for d,k in [(1,'.L'),(-1,'.R')]:
  leg(d,k,shift,0,0)
  shrug=hold+.06*counter
  pose('Shoulder'+k,Q(Y,-d*9*shrug))
  upper=Q(Y,d*(17+4*wind-12*hold+2*tremor))
  pose('UpperArm'+k,upper)
  base=Q(Z,-d*17)@Q(X,-12)
  forearm=bones['Forearm'+k].bone
  axis=(forearm.tail_local-forearm.head_local).normalized()
  target=Vector((-d*40,-112,86+16*counter+12*d*tremor+6*d)).normalized()
  parent=Q(Y,-d*9*shrug)@upper
  bent=axis.rotation_difference(parent.inverted()@target)
  pose('Forearm'+k,base.slerp(bent,hold)@Q(axis,-d*85*hold))
  pose('Hand'+k,Q(Y,-d*(4+6*hold))@Q(X,5*tremor))
 show(0)
 keys=face.data.shape_keys.key_blocks
 keys['Surprised'].value=1-ramp(0,6)
 keys['Angry'].value=ramp(4,10)
 flush.data.shape_keys.key_blocks['Angry'].value=ramp(5,16)
 for ob in (face,flush):
  for sk in ob.data.shape_keys.key_blocks[1:]:
   sk.keyframe_insert(data_path='value',frame=frame)
 for sk,val in zip(o.data.shape_keys.key_blocks[1:],(1-abs(2*squeeze-1),max(0,2*squeeze-1))):
  sk.value=val
  sk.keyframe_insert(data_path='value',frame=frame)
# Shout begins at the end of Angry. Keep the feet and fists planted
# in their respective contact and grip poses while the torso recoils.
def held(n):
 b=bones[n]
 r=b.bone.matrix_local.to_quaternion()
 return r@b.rotation_quaternion@r.inverted()
arms={n+k:held(n+k) for k in ['.L','.R'] for n in ['UpperArm','Forearm','Hand']}
for frame in range(357,405):
 j=frame-357
 def beat(*values):return curve(*zip((0,7,10,15,20,25,30,35,40,47),values))
 force=ramp(10,15)-ramp(29,36)
 vibrato=force*sin(2*pi*(j-14)/4.7)
 lean=beat(-2.48,-14,-10,40,32,38,34,21,4,11)
 shift=Vector((.003*vibrato,beat(0,-6,-4,42,34,39,36,23,4,10),beat(-23.84,-6,-12,-52,-38,-47,-40,-31,-12,-19)))*.001
 translate('Hips',shift)
 pose('Spine',Q(X,.65*(lean+2.48)))
 pose('Chest',Q(X,.35*(lean+2.48)-2.48+1.2*vibrato))
 pose('Neck',Q(Z,force*2*sin(j*.32)))
 pose('Head',Q(X,beat(14.04,6,4,1,5,2,4,8,12,10)+1.7*vibrato))
 for d,k in [(1,'.L'),(-1,'.R')]:
  leg(d,k,shift,0,0)
  shrug=beat(.72,1.32,1.1,.28,.44,.32,.38,.56,.45,.48)
  pose('Shoulder'+k,Q(Y,-d*9*shrug))
  sweep=curve((0,0),(8,0),(16,1),(30,.94),(41,.56),(47,.62))
  pull=beat(0,-12,-10,9,2,7,3,1,-3,0)
  upper=Q(X,pull)@arms['UpperArm'+k].slerp(Q(Y,d*(9+2*vibrato)),sweep)
  pose('UpperArm'+k,upper)
  pose('Forearm'+k,arms['Forearm'+k].slerp(Q(Z,-d*9)@Q(X,-9),sweep))
  pose('Hand'+k,arms['Hand'+k].slerp(Q(Y,-d*4),sweep))
 opening=beat(0,.18,.08,1,.82,1,.94,.49,0,0)
 show(3)
 for ob in (face,flush):
  keys=ob.data.shape_keys.key_blocks
  keys['Angry'].value=1-opening
  keys['Shout'].value=opening
  for sk in keys[1:]:sk.keyframe_insert(data_path='value',frame=frame)
 for sk in o.data.shape_keys.key_blocks[1:]:sk.keyframe_insert(data_path='value',frame=frame)
# Brake out of Run, catch two breaths and watch the marmot get away.
for frame in range(405,489):
 j=frame-405
 def settle(name,target,weight):
  r=bones[name].bone.matrix_local.to_quaternion()
  pose(name,(r@run_end[name]@r.inverted()).slerp(target,weight))
 brake=ramp(0,9)
 fold=ramp(8,17)-ramp(41,57)
 pant=curve((0,0),(15,0),(21,1),(28,0),(34,.92),(42,0))
 slump=ramp(57,65)
 after=ramp(65,76)
 sag=slump-.46*after
 lean=-9+39*fold-10*pant+14*ramp(42,56)+10*sag
 shift=run_shift.lerp(Vector((0,.014+.019*fold,-.024-.026*fold+.014*pant-.01*sag)),brake)
 translate('Hips',shift)
 settle('Spine',Q(X,.66*lean)@Q(Y,2*sag),brake)
 settle('Chest',Q(X,.34*lean-2*pant),brake)
 settle('Neck',Q(Z,curve((0,0),(40,0),(56,-9),(70,-4),(83,-6))),brake)
 settle('Head',Q(X,curve((0,5),(8,14),(18,4),(42,6),(56,-6),(65,20),(76,1),(83,4))-6*pant)@Q(Y,-6*sag),brake)
 for d,k in [(1,'.L'),(-1,'.R')]:
  if d==1:
   step=-.075*max(0,1-j/5)**2
   lift=angle=0
  else:
   step=curve((0,.149),(6,-.028),(9,0))
   lift=curve((0,.099),(4,.078),(9,0))
   angle=curve((0,34),(6,-5),(9,0))
  leg(d,k,shift,step,lift,angle)
  pose('Shoulder'+k,Q(Y,d*(5*fold-8*pant+9*sag)))
  swing=curve((0,0),(8,-35),(16,-20),(42,-24),(55,-3),(65,-22),(71,1),(83,-8))
  settle('UpperArm'+k,Q(X,swing)@Q(Y,d*(8+7*fold+10*ramp(42,56)-4*sag)),brake)
  settle('Forearm'+k,Q(Z,-d*(12+8*fold))@Q(X,-9+4*pant),ramp(0,11))
  settle('Hand'+k,Q(X,10*fold+14*sag)@Q(Y,d*(6*fold+9*sag)),ramp(0,13))
 show(0)
 keys=face.data.shape_keys.key_blocks
 angry=1-ramp(6,18)
 blink=curve((0,0),(10,0),(14,.65),(19,0),(54,0),(57,1),(60,0))
 sad=ramp(58,73)
 keys['Blink'].value=blink
 keys['Angry'].value=angry*(1-blink)
 keys['Surprised'].value=(1-angry)*(1-blink)*(.35+.58*pant)*(1-ramp(40,51))
 keys['Resigned'].value=sad*(1-blink)
 flush.data.shape_keys.key_blocks['Angry'].value=1-ramp(8,42)
 for ob in (face,flush,o):
  for sk in ob.data.shape_keys.key_blocks[1:]:
   if ob==o:sk.value=0
   sk.keyframe_insert(data_path='value',frame=frame)
for ob in (rig,face.data.shape_keys,flush.data.shape_keys,o.data.shape_keys):
 act=ob.animation_data.action
 act.name='Rancher_'+ob.name
 for fc in act.fcurves if hasattr(act,'fcurves') else act.layers[0].strips[0].channelbags[0].fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1)
def preview(frames):
 place(cam,(0,-3,0));cam.location.z=.5;cam.data.ortho_scale=1.09
 for f in frames:
  s.frame_set(f)
  s.render.filepath=os.path.abspath('Body'+str(f)+'.png')
  bpy.ops.render.render(write_still=True)
place(cam,(0,-3,0));cam.location.z=.67;cam.data.ortho_scale=.88
s.render.resolution_x=640;s.render.resolution_y=480
s.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for ob in [rig,o,face,flush]:ob.select_set(True)
bpy.context.view_layer.objects.active=rig
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  area.spaces.active.overlay.show_overlays=False
  area.spaces.active.shading.type='MATERIAL'
  area.spaces.active.region_3d.view_distance=1.59
for obj in (face,flush):obj.data.shape_keys.name=obj.name+'Keys'
s.name='Rancher All'
for label,first,last in [('Idle',145,216),('Walk',218,241),('Run',243,258),('Detect',260,308),('Angry',309,356),('Shout',357,404),('GiveUp',405,488)]:
 loop=s.copy()
 loop.use_fake_user=True
 loop.name=label
 loop.frame_end=last
 loop.frame_start=first
 loop.frame_set(first)
s.frame_set(405)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('Rancher04-Rig.blend'))
s.frame_set(1)
bpy.ops.export_scene.fbx(filepath=os.path.abspath('Rancher04-Rig.fbx'),use_selection=True,add_leaf_bones=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,path_mode='COPY',embed_textures=True,use_mesh_modifiers=False)
bpy.ops.export_scene.gltf(filepath=os.path.abspath('Rancher04-Rig.glb'),use_active_scene=True,use_selection=True,export_animation_mode='SCENE',export_morph=True,export_skins=True,export_frame_range=True)
import struct,json,copy
path='Rancher04-Rig.glb'
with open(path,'rb') as f:
 f.seek(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n))
 length,tag=struct.unpack('<II',f.read(8));data=bytearray(f.read(length))
seq=dict(name='00_All',channels=[],samplers=[])
for anim in d['animations']:
 for ch in anim['channels']:ch['sampler']+=len(seq['samplers'])
 seq['channels']+=anim['channels'];seq['samplers']+=anim['samplers']
d['animations']=[seq]
def add(arr,kind,time=False):
 arr=np.array(arr,dtype='<f4')
 chunk=arr.tobytes()
 v=dict(buffer=0,byteOffset=len(data),byteLength=len(chunk))
 a=dict(bufferView=len(d['bufferViews']),componentType=5126,count=len(arr),type=kind)
 if time:a.update(min=[float(arr[0])],max=[float(arr[-1])])
 data.extend(chunk);d['bufferViews'].append(v);d['accessors'].append(a)
 return len(d['accessors'])-1
for i,name in enumerate(names):
 clip=copy.deepcopy(seq);clip['name']=str(i+1).zfill(2)+'_'+name
 ts=add([0,.25,.5,.75,1],'SCALAR',True)
 for sampler in clip['samplers']:
  a=d['accessors'][sampler['output']]
  count=d['accessors'][sampler['input']]['count']
  v=d['bufferViews'][a['bufferView']]
  offset=v.get('byteOffset',0)+a.get('byteOffset',0)
  dim={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
  values=np.frombuffer(bytes(data[offset:offset+4*dim*a['count']]),dtype='<f4').reshape(count,-1)
  base=i*24
  sub=values[[0,base+6,base+12,base+17,base+17] if count==s.frame_end else [0,0,0,1,1]]
  sampler['output']=add(sub.reshape(-1,dim),a['type']);sampler['input']=ts
 d['animations'].append(clip)
for label,first,last in [('Idle',145,217),('Walk',218,242),('Run',243,259),('Detect',260,308),('Angry',309,356),('Shout',357,404),('GiveUp',405,488)]:
 clip=copy.deepcopy(seq);clip['name']=label
 ts=add(np.arange(last-first+1)/24,'SCALAR',True)
 for sampler in clip['samplers']:
  a=d['accessors'][sampler['output']]
  count=d['accessors'][sampler['input']]['count']
  v=d['bufferViews'][a['bufferView']]
  offset=v.get('byteOffset',0)+a.get('byteOffset',0)
  dim={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
  values=np.frombuffer(bytes(data[offset:offset+4*dim*a['count']]),dtype='<f4').reshape(count,-1)
  assert count in (2,s.frame_end)
  sub=values[first-1:last] if count==s.frame_end else np.repeat(values[:1],last-first+1,axis=0)
  sampler['output']=add(sub.reshape(-1,dim),a['type'])
  sampler['input']=ts
 d['animations'].append(clip)
d['buffers'][0]['byteLength']=len(data)
js=json.dumps(d,separators=(',',':')).encode()
js+=b' '*(-len(js)%4)
with open(path,'wb') as f:
 f.write(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(data),len(js),t));f.write(js)
 f.write(struct.pack('<II',len(data),tag));f.write(data)

bpy.ops.wm.open_mainfile(filepath=os.path.abspath('Rancher04-Rig.blend'))
s=bpy.context.scene
rig=bpy.data.objects['RancherRig']
s.frame_set(1)
rig.animation_data_clear()
from mathutils import Quaternion
for name,ax,deg in [('Thigh.L',(1,0,0),-19),('Shin.L',(1,0,0),28),('Thigh.R',(1,0,0),13),('Forearm.R',(0,0,1),64),('UpperArm.R',(0,1,0),-22),('UpperArm.L',(0,1,0),24)]:
 b=rig.pose.bones[name]
 b.rotation_quaternion=Quaternion(b.bone.matrix_local.to_3x3().inverted()@Vector(ax),math.radians(deg))
s.render.resolution_x=s.render.resolution_y=440
s.camera.location.z=.5;s.camera.data.ortho_scale=1.1
for n in [0,1]:
 if n:
  s.camera.location=(2,-3,.54)
  s.camera.rotation_euler=(Vector((0,0,.5))-s.camera.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=os.path.abspath('Bend'+str(n)+'.png')
 bpy.ops.render.render(write_still=True)
