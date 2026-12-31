import bpy, bmesh, math, numpy as np
from mathutils import Vector as V
from pathlib import Path
folder=Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(folder/'Feast-v3.blend'))
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene;D=bpy.data.objects
fat=D['Gluttony.Full'];rig=fat.parent;m=fat.data
s.frame_set(146)

def islands(bm):
 left=set(bm.verts)
 while left:
  q=[left.pop()]
  for v in q:
   for e in v.link_edges:
    u=e.other_vert(v)
    if u in left:q.append(u);left.remove(u)
  yield q
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def cutplane(v):
 return (abs(v.co.x)-.31)*.68+(.53-v.co.z)*.733

fabric=bpy.data.materials.new('Ivory knit • armhole')
fabric.use_nodes=True
fabric.diffuse_color=(.815,.595,.399,1)
bs=fabric.node_tree.nodes['Principled BSDF']
bs.inputs[0].default_value=fabric.diffuse_color
bs.inputs['Roughness'].default_value=.68
m.materials.append(fabric)

for o in list(D):
 if o.name.startswith(('Elbow.','Deltoid.')):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=fat;fat.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bm=bmesh.from_edit_mesh(m)
groups=sorted(islands(bm),key=len,reverse=True)
dw=bm.verts.layers.deform.active
def move(v,co):
 diff=V(co)-v.co
 for layer in bm.verts.layers.shape.values():v[layer]+=diff
 v.co=co
def put(v,w):
 for k in list(v[dw].keys()):del v[dw][k]
 for n,val in dict(w,Surface=1).items():
  if val>1e-6:v[dw][fat.vertex_groups[n].index]=val
def add(co,w):
 v=bm.verts.new(co)
 for layer in bm.verts.layers.shape.values():v[layer]=co
 v[bm.verts.layers.shape['Settle']]=V((2*co[0],2*co[1],co[2]))
 put(v,w)
 return v
def panel(vs,mat=1):
 fc=bm.faces.new(vs);fc.material_index=mat;fc.smooth=True
def bridge(a,b,mat=1):
 for i in range(len(a)):panel([a[i-1],a[i],b[i],b[i-1]],mat)
for group in groups[1:]:
 d=1 if group[0].co.x>0 else -1
 k='.L' if d>0 else '.R'
 bmesh.ops.delete(bm,geom=[v for v in group if cutplane(v)<.078],context='VERTS')
 arm=[v for v in group if v.is_valid]
 loop=[v for v in arm if v.is_boundary]
 border=[loop[0]]
 while len(border)<len(loop):
  near=[e.other_vert(border[-1]) for e in border[-1].link_edges if e.is_boundary and e.other_vert(border[-1]) not in border]
  if not near:break
  border.append(near[0])
 print('Wrist',len(loop),len(border))
 assert len(border)==len(loop)
 def polar(v):
  return math.atan2(v.co.y-.025,(abs(v.co.x)-.31)*.733+(v.co.z-.53)*.68-.019)
 angles=np.unwrap([polar(v) for v in border]);step=np.sign(angles[-1]-angles[0])*math.tau/len(border)
 linear=step*np.arange(len(border));linear+=np.mean(angles-linear)
 angles=linear*.73+angles*.27
 # Stations along the upper arm and forearm. Last segment rounds off inside the shoulder.
 def section(t,ang):
  h=np.clip((t+.078)/.153,0,1)
  axis=V((d*(.76-.08*h),0,-.65-.083*h)).normalized()
  up=V((-axis.z*d,0,abs(axis.x)))
  center=V((d*.31,.028,.53))+axis*t+up*(.019*smooth((t+.08)/.16))
  center.y-=.004*smooth(t/.08)
  r=np.interp(t,[-.236,-.232,-.224,-.211,-.196,-.178,-.156,-.13,-.103,-.074,-.045,-.022,0,.02,.042,.061,.078],[.002,.024,.042,.057,.067,.073,.076,.077,.076,.072,.067,.064,.063,.061,.055,.047,.041])
  return center+up*(r*math.cos(ang)*(1-.23*smooth((t-.017)/.061)))+V((0,r*math.sin(ang)*(1+.16*smooth(t/.078)),0))
 def weights(t):
  e=smooth((t+.071)/.142)
  w=smooth((t-.081)/.063)
  return {'UpperArm'+k:1-e,'Forearm'+k:e*(1-w),'Hand'+k:w}
 for v in arm:
  t=cutplane(v)
  if t<.124:
   put(v,weights(t))
   if v not in loop:
    q=section(.078,polar(v))+V((d*.68,0,-.733))*(t-.078)
    move(v,v.co.lerp(q,.82*smooth((.116-t)/.036)))
 for v,a in zip(border,angles):move(v,section(.078,a))
 old=border
 for t in np.linspace(.072,-.236,51):
  ring=[add(section(t,a),weights(t)) for a in angles]
  bridge(old,ring);old=ring
 panel(old)
 for _ in range(5):
  changes=[]
  for v in arm:
   t=cutplane(v)
   if .072<t<.118:
    mean=sum((e.other_vert(v).co for e in v.link_edges),V())/len(v.link_edges)
    changes.append((v,v.co.lerp(mean,.58*smooth((.118-t)/.018))))
  for v,q in changes:move(v,q)

# Retopologize the underarm sides. The hem rises towards the front.
def sidecoords(p):
 x,y,z=p
 return (y-.015)/.106,(z-.569+.245*y)/.117
def rho(p):
 u,v=sidecoords(p)
 return (u**4+v**4)**.25
for d in [1,-1]:
 g=[v for v in groups[0] if v.is_valid and d*v.co.x>.109]
 bmesh.ops.delete(bm,geom=[v for v in g if rho(v.co)<1],context='VERTS')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 boundary=[v for v in bm.verts if v.is_boundary and d*v.co.x>0]
 loop=[boundary[0]]
 while len(loop)<len(boundary):
  ans=[e.other_vert(loop[-1]) for e in loop[-1].link_edges if e.is_boundary and e.other_vert(loop[-1]) not in loop]
  if not ans:break
  loop.append(ans[0])
 print('Rib',len(boundary),len(loop))
 if len(loop)!=len(boundary):print('extra',[(v.co[:]) for v in boundary if v not in loop][:5])

 assert len(loop)==len(boundary)
 n=len(loop)
 start=np.array([v.co[:] for v in loop])
 ang=np.unwrap([math.atan2(*sidecoords(v.co)[::-1]) for v in loop])
 ang2=math.copysign(math.tau,ang[-1]-ang[0])*np.arange(n)/n
 ang2+=np.mean(ang-ang2)
 def blur(a,n):
  for _ in range(n):a=.5*a+.25*(np.roll(a,1,axis=0)+np.roll(a,-1,axis=0))
  return a
 rim=blur(start,8)
 for v,q in zip(loop,rim):move(v,q)
 old=loop
 for j in range(1,29):
  r=1-j/29
  a=blur(ang-ang2,16)*r*r+ang2
  u,w=np.cos(a),np.sin(a)
  radius=r/(u**4+w**4)**.25
  yy=.015+.106*radius*u
  zz=.569+.117*radius*w-.245*yy
  h=zz+.292*yy-.38*(yy-.008)**2
  xx=np.interp(h,[.415,.435,.465,.497,.523,.559,.595,.638,.67,.70],[.245,.237,.227,.212,.204,.193,.184,.182,.177,.164])
  xx-=1.8*(yy-.006)**2
  for level in (.46,.501,.541):
   xx+=.013*np.exp(-((h-level)/.019)**2)-.006*np.exp(-((h-level-.02)/.008)**2)
  xyz=np.stack([xx*d,yy,zz],axis=1)
  xyz[:,0]+=(rim[:,0]-xyz[:,0])*r**13
  ring=[]
  for p in xyz:
   c=float(smooth((p[2]-.434)/.115))
   ring.append(add(p,{'Chest':c,'Spine':1-c}))
  bridge(old,ring,2);old=ring
 panel(old,2)

# Blend the hem into both original folds and take the point off the scan's lower edge.
for v in list(groups[0]):
 if not v.is_valid:continue
 x,y,z=v.co
 if abs(x)<.145 or abs(y)>.135 or z>.513 or z<.37:continue
 h=z+.245*y
 if .382<h<.471:
  w=smooth((.115-abs(y-.013))/.036)*smooth((abs(x)-.145)/.035)
  if w>.01:
   for fc in v.link_faces:
    if fc.material_index==1:fc.material_index=2
   lift=.023*math.exp(-((y-.041)/.031)**2-((h-.413)/.025)**2)
   move(v,V((x*(1-.024*w),y,z+w*lift)))
for _ in range(6):
 changes=[]
 for v in groups[0]:
  if not v.is_valid:continue
  x,y,z=v.co
  if abs(x)>.14 and -.111<y<.139 and .37<z<.698:
   w=.48*math.exp(-((rho(v.co)-1)/.19)**2)
   if z+.245*y<.465:w=max(w,.39)
   if w>.02:
    q=sum((e.other_vert(v).co for e in v.link_edges),V())/len(v.link_edges)
    changes.append((v,v.co.lerp(q,w)))
 for v,q in changes:move(v,q)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
print('Non manifold',sum(not e.is_manifold for e in bm.edges))
bmesh.update_edit_mesh(m);bpy.ops.object.mode_set(mode='OBJECT')
s.frame_set(1)
s.render.filepath='//Feast-v4.mp4'
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Feast-v4.blend'))

