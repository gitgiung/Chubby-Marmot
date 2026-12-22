"""Rebuild derived expression rigs with Blender 5.3, optional -- 1 4 ..."""
import bpy, numpy as np, math, sys, struct, json
from pathlib import Path
from math import sin, cos, sqrt, pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parent
# Face center, eye line, eye offset, radius, mouth line in millimetres
FITS=[[0,858,48,36,779],[0,875,41,31,797],[-1,754,52,38,673],[-2,876,51,37,778],[0,858,49,36,779],[3,827,42,30,757],[-1,844,49,34,771],[0,807,64,45,713],[1,730,51,35,658],[0,857,40,29,788]]
def smooth(t):
 t=max(0,min(1,t));return t*t*(3-2*t)

def clips(path):
 # Explicit weight tracks retain individual clips in viewers without NLA.
 with path.open('rb') as f:
  f.seek(12);n,t=struct.unpack('<II',f.read(8));doc=json.loads(f.read(n))
  length,tag=struct.unpack('<II',f.read(8));data=bytearray(f.read(length))
 def add(values,time=False):
  a=np.array(values,dtype='<f4').ravel()
  view=dict(buffer=0,byteOffset=len(data),byteLength=a.nbytes)
  acc=dict(bufferView=len(doc['bufferViews']),componentType=5126,count=len(a),type='SCALAR')
  if time:acc.update(min=[float(a[0])],max=[float(a[-1])])
  data.extend(a.tobytes());doc['bufferViews'].append(view);doc['accessors'].append(acc)
  return len(doc['accessors'])-1
 doc['animations']=[]
 for j,name in enumerate(['00_All']+[f'{k+1:02}_{n}' for k,n in enumerate(names)]):
  seq=dict(name=name,channels=[],samplers=[])
  frames=[0,6,12,17,23] if j else [24*i+offset for i in range(6) for offset in (0,6,15,18)]+[143]
  ts=add(np.array(frames)/24,True)
  for ix,node in enumerate(doc['nodes']):
   if node.get('name') not in ('Expressions','Flush'):continue
   keys=doc['meshes'][node['mesh']]['extras']['targetNames']
   values=[[float(key==names[(j-1 if f else 0) if j else f//24]) for key in keys] for f in frames]
   seq['channels'].append(dict(sampler=len(seq['samplers']),target=dict(node=ix,path='weights')))
   seq['samplers'].append(dict(input=ts,output=add(values),interpolation='LINEAR'))
  assert len(seq['channels'])==2
  doc['animations'].append(seq)
 doc['buffers'][0]['byteLength']=len(data)
 js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 with path.open('wb') as f:
  f.write(struct.pack('<4sIIII',b'glTF',2,28+len(js)+len(data),len(js),t));f.write(js)
  f.write(struct.pack('<II',len(data),tag));f.write(data)

def make(idx):
 global names
 center,ez,sep,R,mz=FITS[idx-1]
 src,=(ROOT.parent/'Villagers-Rig').glob(f'{idx:02}-*/*.blend')
 folder=ROOT/src.parent.name
 folder.mkdir(exist_ok=True)
 base=folder/src.stem
 bpy.ops.wm.open_mainfile(filepath=str(src))
 bpy.context.preferences.filepaths.save_version=0
 s=bpy.context.scene
 rig=bpy.data.objects['VillagerRig']
 o=next(a for a in s.objects if a.type=='MESH')
 mesh=o.data
 bvh=BVHTree.FromPolygons([v.co*1000 for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
 def depth(x,z):
  p=bvh.ray_cast(Vector((x,-400,z)),Vector((0,1,0)))[0]
  return p.y if p else -90
 def bind(ob,face=True):
  group=ob.vertex_groups.new(name='Head')
  group.add(list(range(len(ob.data.vertices))),1,'REPLACE')
  ob.parent=rig
  ob.modifiers.new('Skin','ARMATURE').object=rig
 eyeY={d:depth(center+sep*d,ez) for d in (-1,1)}
 def plane(d,u):return eyeY[d]+R*(.405+.565*d*u)
 # Remove painted features only on their local surfaces. Preserve hair and beard.
 img=bpy.data.images['model_basecolor']
 w=img.size[0]
 pix=np.empty((w,w,4),dtype='f');img.pixels.foreach_get(pix.ravel())
 normal=bpy.data.images['model_normal']
 normals=np.empty_like(pix);normal.pixels.foreach_get(normals.ravel())
 uv=mesh.uv_layers.active.data
 sample={}
 blush_pixels=[]
 skin=np.median([pix[int(uv[l.index].uv.y*w)%w,int(uv[l.index].uv.x*w)%w,:3] for l in mesh.loops if abs(mesh.vertices[l.vertex_index].co.z*1000-mz)<14 and 35<abs(mesh.vertices[l.vertex_index].co.x*1000)<65 and mesh.vertices[l.vertex_index].co.y<-.06],0)
 if skin[0]-skin[2]<.38:skin=np.array([.96,.59,.34])
 for p in mesh.polygons:
  xyz=np.array([mesh.vertices[j].co[:] for j in p.vertices])*1000
  x,y,z=xyz.mean(0)
  if z<mz-50 or y>-15:continue
  for j,k in zip(p.vertices,p.loop_indices):
   u,v=uv[k].uv;sample[j]=pix[int(v*w)%w,int(u*w)%w,:3].copy()
  if z>ez+R*2.5 or abs(x-center)>sep+R*2.5:continue
  tri=np.array([uv[k].uv[:] for k in p.loop_indices])*w-.5
  low=np.maximum(0,np.floor(tri.min(0)).astype(int))
  high=np.minimum(w,np.ceil(tri.max(0)).astype(int)+1)
  Y,X=np.mgrid[low[1]:high[1],low[0]:high[0]]
  bc=(np.stack([X,Y],-1)-tri[0])@np.linalg.pinv(tri[1:]-tri[0])
  pos=xyz[0]+bc@(xyz[1:]-xyz[0])
  dx=np.abs(pos[:,:,0]-center)
  re=np.hypot(dx-sep,pos[:,:,2]-ez)/R
  rm=np.hypot(dx/19,(pos[:,:,2]-mz)/7)
  r=np.minimum(rm,re)
  mask=(bc.min(2)>=-.045)&(bc.sum(2)<=1.045)&(r<1.18)
  f=np.clip((1.18-r[mask])*9,0,1)[:,None]
  dest=pix[Y[mask],X[mask],:3]
  pix[Y[mask],X[mask],:3]=dest*(1-f)+f*skin
  normals[Y[mask],X[mask],:3]=normals[Y[mask],X[mask],:3]*(1-f)+f*np.array([.5,.5,1.])
  # Preserve local albedo at boundaries, including brows of hats and hair.
  ok=(bc.min(2)>=-.06)&(bc.sum(2)<=1.06)
  zz=pos[:,:,2][ok]
  def fade(a):
   a=np.clip(a,0,1);return a*a*(3-2*a)
  hue=fade((zz-mz-6)/(1.2*R))*fade((ez+R*1.9-zz)/(1.12*R))
  hue*=fade((sep+1.7*R-dx[ok])/R)*fade((-pos[:,:,1][ok]-25)/45)
  if idx==4:hue*=fade((ez+R*1.02-zz)/(.52*R))
  if idx==9:hue*=fade((ez+R*1.9-zz)/(.9*R))
  blush_pixels.append((Y[ok],X[ok],hue))
 img.pixels.foreach_set(pix.ravel());img.update();img.pack()
 normal.pixels.foreach_set(normals.ravel());normal.update();normal.pack()
 del normals
 strength=np.zeros((w,w),dtype='f')
 for yy,xx,f in blush_pixels:np.maximum.at(strength,(yy,xx),f)
 # Pad UV island boundaries before reducing the heat texture.
 for axis in (0,1):
  for step in (1,2):
   strength=np.maximum(strength,np.maximum(np.roll(strength,step,axis),np.roll(strength,-step,axis)))
 yy,xx=np.where(strength>0)
 col=pix[yy,xx,:3]
 alpha=(strength[yy,xx]*fade((col[:,1]-.32)/.19)*fade((col[:,0]-col[:,2]-.23)/.25))[:,None]
 pix[yy,xx,:3]=col*(1-alpha)+alpha*np.array([.96,.29,.18])
 del strength,blush_pixels
 # Move sockets back on every body shape key, including both grips.
 for vtx in mesh.vertices:
  x,y,z=vtx.co*1000
  d=1 if x>center else -1
  u=(x-center-d*sep)/R
  r=math.hypot(u,(z-ez)/R)
  if r>1.1 or y>-22:continue
  off=max(0,plane(d,u)-y-1)*smooth((1.10-r)/.25)*.001
  for key in mesh.shape_keys.key_blocks:key.data[vtx.index].co.y+=off
  vtx.co.y+=off
 mesh.update()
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
   cx=center+sign*sep
   def eye(u,z,extra=0):
    return cx+R*u,plane(sign,u)-.76*R*sqrt(max(0,1-u*u-(z/40)**2))-extra,ez+z*R/40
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
    r=sqrt(max(0,1-u*u-((z-ez)/R)**2))
    return x,y+1.6*R*r,z
   for k,m in enumerate([lid,white,rim,lid]):grid(m,48,18 if k in (1,3) else 6,lambda u,v:socket(u,v,k))
   u=[-.15*sign,-.40,-.19*sign,-.25*sign,-.25*sign,-.1*sign][i]
   z=[-2,-11 if sign<0 else -3,-29,-5,-5,-6][i]
   x,y,z=eye(u,z)
   orb(black,x,y+R*.32*blink,z,R*.187,R*.105,R*.187)
  # Mouth follows convex chin
  def pos(x,z,d=0):
   x=center+x*R/40
   z=mz+(z-776)*R/40*(.74 if idx in (4,10) else 1)
   return x,depth(x,z)-2.4-d,z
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
  tx=center+sep+R*.55;tz=ez-1.25*R
  orb(water,tx,depth(tx,tz)+(0 if i==5 else R),tz,.21*R,.24*R,.49*R,.95)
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
  key.value=0
  key.data.foreach_set('co',build(i)[0].astype('f').ravel())
 key=face.shape_key_add(name='Blink',from_mix=False)
 key.value=0
 key.data.foreach_set('co',build(0,True)[0].astype('f').ravel())
 
 # A separate, head-bound overlay follows exposed skin, excluding hair.
 remap={};polys=[];coords=[];target=[];heat_uv=[]
 for p in mesh.polygons:
  if any(j not in sample for j in p.vertices):continue
  poly=[]
  for j in p.vertices:
   if j not in remap:
    vtx=mesh.vertices[j];x,y,z=vtx.co*1000
    r,g,b=sample[j]
    heat=smooth((float(r-b)-.10)/.17)*smooth((float(g)-.15)/.17)
    heat*=smooth((z-mz+1)/(.65*R))*smooth((ez+R*2.25-z)/(.75*R))
    heat*=smooth((sep+2.1*R-abs(x-center))/R)
    heat*=smooth((-y-18)/34)
    remap[j]=len(coords)
    coords.append(vtx.co-vtx.normal*.00055)
    target.append(vtx.co+vtx.normal*(.00083*heat-.00012))
   poly.append(remap[j])
  polys.append(poly)
  heat_uv.extend(uv[k].uv[:] for k in p.loop_indices)
 mm=bpy.data.meshes.new('BlushMesh')
 mm.from_pydata(coords,[],polys);mm.update()
 flush=bpy.data.objects.new('Flush',mm);s.collection.objects.link(flush)
 for p in mm.polygons:p.use_smooth=True
 uvmap=mm.uv_layers.new(name='HeatUV')
 for l in mm.loops:uvmap.data[l.index].uv=heat_uv[l.index]
 heat=bpy.data.images.new('HeatRamp',width=1024,height=1024,alpha=False)
 heat.pixels.foreach_set(pix[::4,::4].copy().ravel());heat.update()
 heat.filepath_raw=str(folder/'HeatRamp.png');heat.file_format='PNG';heat.save();heat.pack()
 del pix
 mt=M[mat('Blush',(.95,.08,.05))]
 nt=mt.node_tree
 vc=nt.nodes.new('ShaderNodeTexImage');vc.image=heat
 nt.links.new(vc.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
 mm.materials.append(mt)
 bind(flush)
 flush.shape_key_add(name='Basis')
 for n in names[3:5]:
  key=flush.shape_key_add(name=n,from_mix=False)
  key.value=0
  for vtx,p in zip(key.data,target):vtx.co=p
 for ob in [face,flush]:
  ob.data.shape_keys.name=ob.name+'Keys'
  ob.select_set(True)
 rig.select_set(True);o.select_set(True)
 s.render.fps=24;s.frame_start=1;s.frame_end=144
 s.frame_set(1)
 bpy.context.view_layer.update()
 glb=base.with_suffix('.glb')
 bpy.ops.export_scene.gltf(filepath=str(glb),use_selection=True,export_animations=False,export_morph=True,export_skins=True,export_morph_normal=False)
 clips(glb)
 for i,n in enumerate(names):
  s.timeline_markers.new(n,frame=i*24+1)
  for frame in (1,7,16,19):
   for ob in [face,flush]:
    for key in ob.data.shape_keys.key_blocks[1:]:
     key.value=float(key.name==n)
     key.keyframe_insert(data_path='value',frame=i*24+frame)
 s.frame_set(1)
 bpy.ops.wm.save_as_mainfile(filepath=str(base.with_suffix('.blend')))
 bpy.ops.export_scene.fbx(filepath=str(base.with_suffix('.fbx')),use_selection=True,add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,path_mode='COPY',embed_textures=True,use_mesh_modifiers=False)
 s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
 s.render.resolution_x=s.render.resolution_y=320;s.render.resolution_percentage=100
 s.world=bpy.data.worlds.new('Studio')
 s.world.color=(.95,.95,.95)
 bpy.ops.object.light_add(type='AREA',location=(-.65,-1.5,1.8))
 light=bpy.context.object
 light.data.energy=90;light.data.size=2.2
 focus=Vector((center*.001,0,(ez-26)*.001))
 light.rotation_euler=(focus-light.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add()
 cam=s.camera=bpy.context.object
 cam.data.type='ORTHO';cam.data.ortho_scale=R*.0099
 def render(label,frame,angle=0):
  s.frame_set(frame)
  cam.location=focus+Vector((sin(angle),-cos(angle),0))*2
  cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
  s.render.filepath=str(folder/(label+'.png'))
  bpy.ops.render.render(write_still=True)
 for i,n in enumerate(names):render(n,7+i*24)
 render('Angle',79,1.03)
 print('DONE',idx,flush=True)

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for idx in (map(int,args) if args else range(1,11)):
 make(idx)

