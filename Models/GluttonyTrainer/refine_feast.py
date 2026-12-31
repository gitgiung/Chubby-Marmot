import bpy,numpy as np,math
from pathlib import Path
from mathutils import Vector as V,Quaternion as Qu,Matrix
folder=Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(folder/'Feast-v2.blend'))
s=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
D=bpy.data.objects
thin=D['Gluttony.Transform'];fat=D['Gluttony.Full']

from mathutils.bvhtree import BVHTree
from math import pi,sin,cos
s.frame_set(1)
for o in list(D):
 if o.name.startswith(('Sleepy eyelid','Smile crease')):bpy.data.objects.remove(o,do_unlink=True)
def newmat(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(*color,1)
 return m
skin=newmat('Eyelid skin',(.82,.31,.111))
brown=newmat('Lashes',(.074,.018,.006))
def mesh(name,pts,faces,mat):
 m=bpy.data.meshes.new(name);m.from_pydata(pts,[],faces);m.update()
 for p in m.polygons:p.use_smooth=True
 o=D.new(name,m);s.collection.objects.link(o);m.materials.append(mat)
 return o
def attach(o,rig,bone):
 o.parent=rig;group=o.vertex_groups.new(name=bone)
 group.add(list(range(len(o.data.vertices))),1,'REPLACE')
 o.modifiers.new('Skin','ARMATURE').object=rig
def hide(o,start,end):
 for f,v in [(1,True),(start-1,True),(start,False),(end,False),(end+1,True)]:
  o.hide_render=o.hide_viewport=v
  for name in ('hide_render','hide_viewport'):o.keyframe_insert(name,frame=f)
# Closed lids use an offset of the actual face rather than eyeball-sized primitives.
for body in [thin,fat]:
 big=body==fat
 m=body.data
 tree=BVHTree.FromPolygons([v.co[:] for v in m.vertices],[p.vertices[:] for p in m.polygons],all_triangles=False)
 for sign in (-1,1):
  def surface(a,b,offset):
   x=sign*((.034 if big else .033)+a*(.031 if big else .028))
   z=(.84 if big else .837)+b*(.028 if big else .031)
   pt=tree.ray_cast((x,-.32,z),(0,1,0))[0]
   return (x+sign*.003*max(0,a)**2,pt.y-offset,z)
  pts=[surface(0,0,.0015)];faces=[]
  N=64
  for j in range(1,19):
   r=j/18
   for i in range(N):
    a=2*pi*i/N;pts.append(surface(r*cos(a),r*sin(a),.0019-.0022*r**21))
    k=(j-1)*N+1+i;l=(j-1)*N+1+(i+1)%N
    face=(0,k,l) if j==1 else (k-N,k,l,l-N)
    faces.append(face if sign>0 else face[::-1])
  lid=mesh('Closed lid',pts,faces,skin)
  pts=[];faces=[]
  for j in range(43):
   u=j/21-1
   for side in [-1,1]:
    pts.append(surface(.82*u,.045-.23*u*u+.057*side*(1-.8*u*u),.0036))
   if j:
    i=j*2;faces.append((i-2,i,i+1,i-1))
  line=mesh('Lash',pts,faces,brown)
  for o in [lid,line]:
   attach(o,body.parent,'Head')
   if big:hide(o,164,216)
   else:
    for a in [13,52,84,115,137]:
     for f,v in [(a-2,True),(a-1,False),(a+1,False),(a+2,True)]:
      o.hide_render=o.hide_viewport=v
      for name in ('hide_render','hide_viewport'):o.keyframe_insert(name,frame=f)

import bmesh
def seam(co):
 x,y,z=co
 return abs(x)-max(.192,.247-.705*(z-.55))
def isarm(co):return co.z>.28 and co.z<.73 and seam(co)>0
m=fat.data
m.materials.append(newmat('Shoulder skin',(.855,.32,.123)))
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=fat;fat.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bm=bmesh.from_edit_mesh(m)
# Separate both axillary webs at the natural crease. Fill both sides independently.
bmesh.ops.delete(bm,geom=[v for v in bm.verts if .427<v.co.z<.714 and -.007<seam(v.co)<.014],context='VERTS')
for face in list(bm.faces):
 if min(v.co.z for v in face.verts)>.416 and any(isarm(v.co) for v in face.verts) and not all(isarm(v.co) for v in face.verts):bm.faces.remove(face)
bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
edges=[e for e in bm.edges if e.is_boundary]
print('Seam',len(edges))
fs=bmesh.ops.holes_fill(bm,edges=edges,sides=0)['faces']
print('Cap',len(fs),[len(f.verts) for f in fs][:10])
for fc in fs:
 fc.material_index=len(m.materials)-1;fc.smooth=True
bmesh.ops.triangulate(bm,faces=fs)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bmesh.update_edit_mesh(m);bpy.ops.object.mode_set(mode='OBJECT')
# Round the severed surfaces back into the shoulder and rib cage.
coords=np.array([v.co[:] for v in m.vertices])
Q=coords.copy()
for i,p in enumerate(coords):
 x,y,z=p;d=1 if x>0 else -1
 if abs(x)<.135 or z<.397 or z>.724:continue
 if isarm(V(p)):
  t=(abs(x)-.19)*.76+(.63-z)*.65
  center=np.array([d*(.19+.76*t),.028,.63-.65*t])
  radial=p-center
  u=np.clip((seam(p)-.012)/.06,0,1)
  blend=(1-u)**2
  Q[i]=center+radial*(1-.94*blend)
 else:
  mask=np.clip((abs(x)-.153)/.065,0,1)*np.clip((z-.40)/.086,0,1)*np.clip((.705-z)/.062,0,1)*np.clip((.163-abs(y-.028))/.09,0,1)
  Q[i,0]-=d*.044*mask
  if z<.62:
   fold=np.clip((abs(x)-.192)/.058,0,1)*np.clip((z-.405)/.053,0,1)*np.clip((.62-z)/.069,0,1)*np.clip((.153-abs(y-.025))/.085,0,1)
   Q[i,0]-=d*.037*fold
   Q[i,1]-=.026*fold
edges=np.array([e.vertices[:] for e in m.edges]);a,b=np.vstack((edges,edges[:,::-1])).T
count=np.bincount(a,minlength=len(Q)).clip(1)
amount=np.clip(np.linalg.norm(Q-coords,axis=1)/.008,0,1)[:,None]
for _ in range(14):
 mean=np.stack([np.bincount(a,c[b],minlength=len(Q))/count for c in Q.T],1)
 Q+=.56*amount*(mean-Q)
for block in m.shape_keys.key_blocks:
 data=np.array([v.co[:] for v in block.data])
 block.data.foreach_set('co',(data+Q-coords).astype('f').ravel())
m.vertices.foreach_set('co',Q.astype('f').ravel());m.update()
for v in m.vertices:
 x,y,z=coords[v.index];side='.L' if x>0 else '.R'
 if abs(x)<.14 or z<.30 or z>.728:continue
 if isarm(V(coords[v.index])):
  t=(abs(x)-.19)*.76+(.63-z)*.65
  def ease(u):
   u=np.clip(u,0,1);return u*u*(3-2*u)
  elbow=ease((t-.103)/.108);wrist=ease((t-.237)/.079)
  ww={'UpperArm'+side:1-elbow,'Forearm'+side:elbow-wrist,'Hand'+side:wrist}
 else:
  if not any(fat.vertex_groups[g.group].name.startswith(('UpperArm','Shoulder','Forearm','Hand')) for g in v.groups):continue
  c=min(1,max(0,(z-.434)/.115));ww={'Chest':c,'Spine':1-c}
 for g in list(v.groups):
  if fat.vertex_groups[g.group].name!='Surface':fat.vertex_groups[g.group].remove([v.index])
 for n,w in ww.items():
  if w>0:fat.vertex_groups[n].add([v.index],float(w),'REPLACE')
for d,k in [(1,'.L'),(-1,'.R')]:
 bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32)
 o=bpy.context.object;o.name='Deltoid'+k
 direction=V((d*.12,0,-.1)).normalized()
 for v in o.data.vertices:
  v.co=V((d*.19,.028,.63))+direction*.055+V((0,0,1)).rotation_difference(direction)@V((v.co.x*.073,v.co.y*.073,v.co.z*.123))
 for p in o.data.polygons:p.use_smooth=True
 o.data.materials.append(m.materials[-1]);attach(o,fat.parent,'UpperArm'+k)
 hide(o,145,216)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24)
 o=bpy.context.object;o.name='Elbow'+k
 for v in o.data.vertices:
  v.co=V((d*.31,.028,.53))+direction*.018+V((0,0,1)).rotation_difference(direction)@V((v.co.x*.063,v.co.y*.065,v.co.z*.085))
 for p in o.data.polygons:p.use_smooth=True
 o.data.materials.append(m.materials[-1]);attach(o,fat.parent,'Forearm'+k)
 hide(o,145,216)
print('mesh',len(m.vertices),len(m.shape_keys.key_blocks[0].data))

# Re-solve two links to the palm, retaining the original pickup and tapping paths.
tracks=[]
for f in range(1,217):
 s.frame_set(f)
 rig=(thin if f<145 else fat).parent
 for d,k in [(1,'.L'),(-1,'.R')]:
  a,b,h=[rig.pose.bones[n+k] for n in ('UpperArm','Forearm','Hand')]
  shoulder=a.head.copy();elbow=b.head.copy();wrist=h.head.copy()
  center=h.head.lerp(h.tail,.55)
  tracks.append((f,d,k,rig,shoulder,center,(elbow-shoulder).length,(wrist-elbow).length+.055,a.parent.matrix.to_quaternion()@a.parent.bone.matrix_local.to_quaternion().inverted()))
prev={}
for f,d,k,rig,sh,p,l1,l2,parentq in tracks:
 a,b,h=[rig.pose.bones[n+k] for n in ('UpperArm','Forearm','Hand')]
 axis=(p-sh).normalized();dist=min((p-sh).length,l1+l2-.0003)
 pole=V((d*.88,.46,-1))
 if f>=145:pole=V((d*1,.23,-.72))
 pole=(pole-axis*pole.dot(axis)).normalized()
 run=(l1*l1-l2*l2+dist*dist)/(2*dist)
 el=sh+axis*run+pole*math.sqrt(max(0,l1*l1-run*run))
 uvec=(el-sh).normalized();lvec=(sh+axis*dist-el).normalized()
 ua=(b.bone.head_local-a.bone.head_local).normalized()
 fa=(h.bone.head_local-b.bone.head_local).normalized()
 hand=(h.bone.tail_local-h.bone.head_local).normalized()
 uq=ua.rotation_difference(uvec)
 fq=(uq@fa).rotation_difference(lvec)@uq
 # Slight flex in the plane of the elbow; no independent hand roll.
 bend=uvec.cross(lvec).normalized()
 flex=.12+.05*math.sin(.27*f+d)
 hq=Qu(bend,flex)@(fq@hand).rotation_difference(lvec)@fq
 for bone,par,q in [(a,parentq,uq),(b,uq,fq),(h,fq,hq)]:
  r=bone.bone.matrix_local.to_quaternion()
  local=r.inverted()@par.inverted()@q@r
  if bone.name in prev and local.dot(prev[bone.name])<0:local=-local
  prev[bone.name]=local.copy()
  bone.rotation_mode='QUATERNION';bone.rotation_quaternion=local
  bone.keyframe_insert('rotation_quaternion',frame=f)

s.frame_set(1)
s.render.filepath='//Feast-v3.mp4'
bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=thin.parent;thin.parent.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Feast-v3.blend'))
