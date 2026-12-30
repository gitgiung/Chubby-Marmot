"""Build the trainer from the local Tripo edit. Adapted from Rancher-04-Rig/build.py."""
import bpy, math, os, numpy as np, bmesh
from mathutils import Vector
from math import sin,cos,pi,sqrt
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
bpy.ops.wm.open_mainfile(filepath=str(root/'HeadbuttTrainer.blend'))
s=bpy.context.scene
o=next(obj for obj in s.objects if obj.type=='MESH')
o.name='Villager11-HeadbuttTrainer'
o.data.transform(o.matrix_world)
o.parent=None
o.matrix_world.identity()
for obj in list(s.objects):
 if obj!=o:bpy.data.objects.remove(obj,do_unlink=True)
bm=bmesh.new()
bm.from_mesh(o.data)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
bm.to_mesh(o.data)
bm.free()
o.data.update()
for poly in o.data.polygons:poly.use_smooth=True
s.render.fps=24
bpy.context.preferences.filepaths.save_version=0
bpy.ops.object.select_all(action='DESELECT')
a=bpy.data.armatures.new('Villager')
rig=bpy.data.objects.new('VillagerRig',a)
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
 chain(['Shoulder','UpperArm','Forearm','Hand'],[(38,16,626),(190,35,637),(297,35,536),(394,20,427),(471,10,333)],'Chest')
 chain(['Thigh','Shin','Foot','Toe'],[(111,0,342),(127,12,192),(127,22,65),(127,-80,30),(127,-135,26)],'Hips')
bpy.ops.object.mode_set(mode='OBJECT')
a.display_type='OCTAHEDRAL'
def smooth(v):
 t=max(0,min(1,v));return t*t*(3-2*t)
def weights(x,y,z):
 k='.L' if x>0 else '.R';x=abs(x)
 if 712>z>293 and x>144 and x>178+(584-z)*.71:
  t=x*.57+(778-z)*.43
  mix=smooth((x-144)/87)
  f=smooth((t-238)/78);h=smooth((t-351)/48)
  return {'Chest':1-mix,'UpperArm'+k:mix*(1-f),'Forearm'+k:mix*(f-h),'Hand'+k:mix*h}
 if z<375:
  # Let the front hem lift with the thigh, easing across the center seam.
  leg=smooth((365-z)/150)*(.12+.88*smooth(x/95))
  leg=1-(1-leg)*smooth((z-147)/55)
  shin=smooth((215-z)/64)
  foot=smooth((94-z)/48)
  toe=smooth((-y-67)/46)*foot
  return {'Hips':1-leg,'Thigh'+k:leg*(1-shin),'Shin'+k:leg*(shin-foot),'Foot'+k:leg*foot-toe,'Toe'+k:toe}
 t=smooth((z-422)/92);c=smooth((z-490)/95)
 n=smooth((z-651)/49);h=smooth((z-676)/38)
 return {'Hips':1-t,'Spine':t-c,'Chest':c-n,'Neck':n-h,'Head':h}
def bind(obj,face=False):
 g={b.name:obj.vertex_groups.new(name=b.name) for b in a.bones if not face or b.name=='Head'}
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
# Sink the original eyes, leaving the sculpted brows above them.
for v in o.data.vertices:
 x,y,z=v.co*1000
 if y<-40:
  if y<-88 and 770<z<808:
   f=smooth((70-abs(x))/20)*smooth((808-z)/9)*smooth((z-770)/15)
   v.co.y+=.001*f*(-151+.006*x*x+.005*(z-752)**2-y)
  r=math.hypot(abs(x)-56,z-862)
  # Blend the old raised rim into the cheek instead of cutting a steep recess.
  blend=smooth((58-r)/29)*smooth((879+.46*(abs(x)-22)-z)/12)*smooth((abs(x)-19)/16)
  v.co.y+=.001*blend*(-103+.0046*x*x+.24*(z-862)-y)
o.data.update()
# Curl the joined fingers around the palm in the local sleeve frame.
o.shape_key_add(name='Basis')
for title,amount in [('HalfGrip',.5),('Fist',1.)]:
 grip=o.shape_key_add(name=title,from_mix=False)
 for vert in grip.data:
  x,y,z=vert.co*1000
  d=1 if x>0 else -1
  u=(abs(x)-394-z+427)/sqrt(2)
  v=(abs(x)-394+z-427)/sqrt(2)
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
  vert.co=(d*(394+(nu+nv)/sqrt(2))*.001,y*.001,(427+(nv-nu)/sqrt(2))*.001)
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
  cx=0+sign*56
  def eye(u,z,extra=0):
   return cx+38*u,-94+15*sign*u-25*sqrt(max(0,1-u*u-(z/35)**2))-extra,862+z
  def edge(u):
   b=35*sqrt(max(0,1-u*u))
   top=[45,-3 if sign<0 else 45,45,8+18*sign*u,8+18*sign*u,1-5*sign*u][i]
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
   r=sqrt(max(0,1-u*u-((z-862)/35)**2))
   return x,y+74*r,z
  for k,m in enumerate([lid,white,rim,lid]):grid(m,48,18 if k in (1,3) else 6,lambda u,v:socket(u,v,k))
  u=[-.28*sign,-.40,-.19*sign,-.25*sign,-.25*sign,-.1*sign][i]
  z=[-2,-11 if sign<0 else -3,-22,-8,-8,-9][i]
  x,y,z=eye(u,z)
  orb(black,x,y+10*blink,z,6.6,4.3,6.6)
 # Mouth follows convex chin
 def pos(x,z,d=0):
  hit,pt,_,_=o.ray_cast(Vector((x,-250,z))*.001,Vector((0,1,0)))
  assert hit
  return x,pt.y*1000-(d-.45),z
 def bounds(u):
  r=sqrt(max(0,1-u*u))
  mid=[794-4*u*u,794+3*u,782,783-8*u*u,769-4*u*u,786-7*u*u-2*cos(2*pi*u)][i]
  h=[2.8,2.8,10,10,28,3.3][i]*r
  return [37,23,12,40,45,33][i]*u,mid-h,mid+h
 def opening(u,t):
  x,l,h=bounds(u)
  return pos(x,l+(h-l)*t,1.)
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
    return pos(x,low+(high-low)*v,2.35+.55*(1-u*u)*sin(pi*v))
   grid(teeth,6,5,tooth)
 def lip(u,v):
  if i!=4:return pos(u*9,bounds(u*.71)[1]+1,-2)
  x,l,h=bounds(u*.71)
  return pos(x,l+.4+16*v*sqrt(1-u*u),2.9)
 grid(tongue,24,8,lip)
 orb(water,81,-104 if i==5 else -30,814 if i==5 else 830,8,8,19,.95)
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
# Skin overlay with vertex gradient
mesh=o.data
# Clear the static mouth in the rig copy, using surrounding skin texels.
img=next(i for i in bpy.data.images if i.size[0]==2048)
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
 eye_region=y<-40 and abs(z-862)<50 and abs(x)<120
 if not eye_region and (abs(x)>105 or y>-75 or abs(z-794)>38):continue
 tri=np.array([uv[k].uv[:] for k in p.loop_indices])*w-.5
 low=np.maximum(0,np.floor(tri.min(0)).astype(int))
 high=np.minimum(w,np.ceil(tri.max(0)).astype(int)+1)
 Y,X=np.mgrid[low[1]:high[1],low[0]:high[0]]
 bc=(np.stack([X,Y],-1)-tri[0])@np.linalg.pinv(tri[1:]-tri[0])
 pos=xyz[0]+bc@(xyz[1:]-xyz[0])
 r=np.hypot(pos[:,:,0]/67,(pos[:,:,2]-794)/15)
 if eye_region:
  r=np.hypot((np.abs(pos[:,:,0])-56)/40,(pos[:,:,2]-862)/36)
 mask=(bc.min(2)>=-.03)&(bc.sum(2)<=1.03)&(r<1.25)
 if eye_region:mask &= pos[:,:,2]<875+.46*(np.abs(pos[:,:,0])-22)
 f=np.clip((1.25-r[mask])*3,0,1)[:,None]
 dest=pix[Y[mask],X[mask],:3]
 tone=[.92,.57,.32] if eye_region else [.95,.59,.335]
 pix[Y[mask],X[mask],:3]=dest*(1-f)+f*np.array(tone)
img.pixels.foreach_set(pix.ravel());img.update();img.filepath_raw=str(root/'TrainerColor.png')
img.file_format='PNG'
img.save()
# The source GLB image still carries its original packed bytes after save().
# Bind a fresh datablock to ensure reopening and exporting use the painted PNG.
painted=bpy.data.images.load(str(root/'TrainerColor.png'),check_existing=False)
painted.pack()
img.user_remap(painted)
bpy.data.images.remove(img)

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
import sys
def show(name):
 for ob in (o,face,flush):
  for k in ob.data.shape_keys.key_blocks[1:]:
   k.value=float(k.name==name or (ob==o and name in ['Angry','Shout'] and k.name=='Fist'))
 bpy.context.view_layer.update()
show('Neutral')
rig.show_in_front=True
bpy.ops.object.select_all(action='DESELECT')
for ob in (o,rig,face,flush):ob.select_set(True)
bpy.context.view_layer.objects.active=rig
base=str(root/'HeadbuttTrainer-Rig')
# Show packed colors immediately, including on machines without Material Preview.
for mat in bpy.data.materials:
 if mat.node_tree:
  for link in mat.node_tree.links:
   if link.to_socket.name=='Base Color' and link.from_node.type=='TEX_IMAGE':
    mat.node_tree.nodes.active=link.from_node
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  view=area.spaces.active
  view.shading.type='SOLID'
  view.shading.color_type='TEXTURE'
  view.shading.light='STUDIO'
  view.overlay.show_bones=False
  view.overlay.show_outline_selected=False
  view.region_3d.view_location=(0,0,.51)
  view.region_3d.view_rotation=(.737,.659,.099,.111)
  view.region_3d.view_distance=2.05
  view.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=base+'.blend')
bpy.ops.wm.open_mainfile(filepath=base+'.blend')
s=bpy.context.scene
o,face,flush,rig=[s.objects[n] for n in ('Villager11-HeadbuttTrainer','Expressions','Flush','VillagerRig')]
assert bytes(bpy.data.images['TrainerColor.png'].packed_file.data)==(root/'TrainerColor.png').read_bytes()
if 'export' in sys.argv:
 bpy.ops.export_scene.fbx(filepath=base+'.fbx',use_selection=True,add_leaf_bones=False,bake_anim=False,use_mesh_modifiers=False,path_mode='COPY',embed_textures=True)
 bpy.ops.export_scene.gltf(filepath=base+'.glb',export_format='GLB',use_selection=True,export_animations=False)
s.render.engine='CYCLES'
s.cycles.samples=5
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Studio')
s.world.color=(0.73,0.76,0.8)
for x,y,z,e in [(-2,-3,4,220),(2,2,3,140)]:
 bpy.ops.object.light_add(type='AREA',location=(x,y,z))
 l=bpy.context.object
 l.rotation_euler=(Vector((0,0,.5))-l.location).to_track_quat('-Z','Y').to_euler()
 l.data.energy=e
 l.data.shape='DISK'
 l.data.size=3
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=.421
s.render.resolution_x=s.render.resolution_y=400
s.render.resolution_percentage=100

cam.location=(.24,-4,.93)
cam.rotation_euler=(Vector((0,0,.825))-cam.location).to_track_quat('-Z','Y').to_euler()
def render(name):
 s.render.filepath=str(root/(name+'.png'))
 bpy.ops.render.render(write_still=True)
for name in names+['Blink']:
 show(name)
 render(name)
show('Angry')
import mathutils
for n,axis,degrees in [('Chest','X',14),('Head','X',14),('Forearm.L','X',-56),('Forearm.R','X',-56),('UpperArm.L','Y',18),('UpperArm.R','Y',-18),('Thigh.L','X',-32),('Shin.L','X',40)]:
 bone=rig.pose.bones[n]
 q=bone.bone.matrix_local.to_quaternion()
 bone.rotation_quaternion=q.inverted()@mathutils.Quaternion(Vector(axis=='X' and (1,0,0) or (0,1,0)),math.radians(degrees))@q
cam.data.ortho_scale=1.15
cam.location=(2,-4,1.4)
cam.rotation_euler=(Vector((0,-.08,.5))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.resolution_x=s.render.resolution_y=700
render('PoseTest')

