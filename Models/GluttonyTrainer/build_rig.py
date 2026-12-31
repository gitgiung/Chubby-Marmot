import bpy,bmesh,numpy as np, math
from mathutils import Matrix,Vector
from pathlib import Path
root=Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
def read(t):
 bpy.ops.import_scene.fbx(filepath=str(root/('GluttonyTrainer-'+t+'.fbx')))
 o=next(o for o in bpy.context.selected_objects if o.type=='MESH')
 m=o.data
 m.transform(Matrix.Rotation(-math.pi/2,4,'Z')@o.matrix_world)
 o.parent=None;o.matrix_world=Matrix.Identity(4)
 bm=bmesh.new();bm.from_mesh(m)
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000005)
 print(t,len(bm.verts),sum(not e.is_manifold for e in bm.edges))
 bm.to_mesh(m);bm.free()
 P=np.array([v.co[:] for v in m.vertices])*1000
 P[:,2]-=P[:,2].min()
 return o,P
thin,T=read('Thin')
fat,F=read('Fat')

# Coordinates in thousandths of character height, facing -Y
def smooth(x):
 t=np.clip(x,0,1);return t*t*(3-2*t)
def mix(a,b,w):return a+(b-a)*w[:,None]
def adj(o):
 e=np.array([e.vertices[:] for e in o.data.edges]);i,j=np.concatenate((e,e[:,::-1])).T
 n=np.bincount(i).clip(1)
 return lambda p:np.stack([np.bincount(i,c[j])/n for c in p.T],1)
def relax(o,p,w,it):
 avg=adj(o)
 for _ in range(it):p=mix(p,avg(p),w)
 return p
for obj,p,big in [(thin,T,False),(fat,F,True)]:
 x,y,z=p.T
 hand=smooth((abs(x)-(360 if big else 218))/35)*smooth((465-z)/45)
 w=hand*.22
 if big:w=np.maximum(w,.76*smooth((y-147)/42)*smooth((80-abs(z-375))/35))
 p[:]=relax(obj,p,w,10 if big else 4)
# Align center of ankles
T[:,1]-=1
F[:,1]-=35
# Symmetric polyharmonic spline cage, front and rear silhouette pairs
src=[];dst=[]
def pin(x,y,z,X,Y,Z):
 for d in ([1,-1] if x else [1]):
  src.append((x*d,y,z));dst.append((X*d,Y,Z))
for z,w,f,b,Z,W,A,B in [
(241,108,-64,60,194,239,-184,129),(283,114,-65,62,233,255,-200,153),(320,104,-59,57,263,264,-209,173),
(374,85,-53,52,293,266,-221,190),(410,80,-60,74,365,269,-268,197),
(450,91,-91,68,469,274,-265,202),(490,75,-80,57,541,238,-245,176),
(535,59,-56,35,589,206,-212,165),(587,49,-54,31,633,165,-159,154),
(638,76,-40,30,687,187,-99,134),(667,53,-25,19,708,135,-110,115),
(697,16,-24,6,721,84,-112,99),(721,30,-91,29,730,96,-128,100),
(750,53,-87,68,751,121,-125,116),(780,73,-102,98,780,124,-114,135),
(810,83,-124,114,810,110,-133,142),(847,96,-86,118,847,106,-86,140),
(890,107,-71,105,890,107,-73,103),(941,53,-44,54,941,55,-45,54)]:
 pin(0,f,z,0,A,Z);pin(0,b,z,0,B,Z)
 pin(w,(f+b)/2,z,W,(A+B)/2,Z)
 if 320<=z<=638:
  for d in [-1,1]:pin(w*.707,(f+b)/2+d*(b-f)*.354,z,W*.707,(A+B)/2+d*(B-A)*.354,Z)
for v in [(0,-78,335,0,-230,218),(0,-74,390,0,-246,303),(30,-66,370,52,-220,283),(0,-53,390,0,-224,309),
(0,-88,711,0,-112,696),(0,-20,710,0,-78,720),(83,5,804,105,1,804),(129,6,804,159,4,804),(32,-86,828,36,-94,828),(0,-105,790,0,-114,790),(0,0,1000,0,0,1000),
(51,0,213,120,0,164),(13,0,220,20,0,171),(92,0,220,215,0,171),(55,-49,225,116,-131,178),(53,42,225,115,103,178),(0,0,240,0,0,194)]:pin(*v)
def warp(p):
 a=np.array(src);b=np.array(dst)
 def dist(x):return np.sqrt(np.maximum((x*x).sum(1)[:,None]+(a*a).sum(1)-2*x@a.T,0))
 M=np.column_stack([a*.01,np.ones(len(a))])
 C=np.linalg.solve(np.block([[dist(a)-np.eye(len(a))*1,M],[M.T,np.zeros((4,4))]]),np.vstack([b-a,np.zeros((4,3))]))
 return p+np.vstack([dist(q)@C[:-4] for q in np.array_split(p,32)])+np.column_stack([p*.01,np.ones(len(p))])@C[-4:]
Q=warp(T)
x,y,z=T.T
d=np.sign(x);u=abs(x)
def ip(v,*pairs):return np.interp(v,*zip(*pairs))
# Legs and slippers
cx=ip(z,(0,68),(75,57),(110,52),(210,51))
l=ip(z,(0,1.68),(55,1.68),(77,3),(100,5.7),(165,5.85),(205,5.8),(212,3.4),(220,2.4))
leg=np.stack([d*(119+(u-cx)*l), (y+np.clip((70-z)/65,0,1)*29)*l-41*smooth((80-z)/30)-15,ip(z,(0,0),(65,60),(100,80),(205,157),(225,180),(250,200))],1)
Q=mix(leg,Q,smooth((z-204)/11))
# Arm centerline, thickness and hand
def armMask(p,big):
 x,y,z=p.T;u=abs(x)
 if big:return smooth((u-195+.73*(np.maximum(z,475)-615))/55)*smooth((738-z)/55)*smooth((z-270)/30)
 return smooth((u-43+.78*(np.maximum(z,455)-610))/28)*smooth((682-z)/39)*smooth((z-270)/30)
arm=armMask(T,False)
v=(u-52)*.65+(646-z)*.76
r=(u-52)*.76-(646-z)*.65
f=ip(v,(-40,2),(15,3.6),(80,5),(180,5.25),(245,4.2),(270,2.1),(300,1.65))
ax=ip(v,(-70,120),(0,190),(100,280),(200,355),(270,408),(400,492))
az=ip(v,(-70,702),(0,649),(100,579),(200,496),(270,435),(400,311))
A=np.stack([d*(ax+.70*f*r),y*f+ip(v,(0,27),(230,28),(310,16)),az+.68*f*r],1)
A=mix(A,np.stack([d*(400+(u-225)*1.34),y*2.15+17,435+(z-441)*1.09],1),smooth((v-243)/49))
Q=mix(Q,A,arm)
# Lift knit hem while keeping the belt and its knot low
Q[:,2]+= (1-arm)*smooth((z-397)/46)*smooth((573-z)/114)*43
Q[:,2]-=(1-arm)*smooth((z-310)/61)*smooth((443-z)/39)*32
# Preserve eye spacing and skull
H=np.stack([x*(1+.24*smooth((870-z)/90)),y+13*smooth((885-z)/72),z],1)
Q=mix(Q,H,smooth((z-754)/49))

Q=relax(thin,Q,.62*smooth((900-z)/70)*(1-.8*smooth((v-270)/35)*arm),12)

Q=relax(thin,Q,.62*(smooth((z-125)/75)*smooth((267-z)/38)+arm*smooth((280-v)/56)+smooth((z-535)/60)*smooth((735-z)/52)*(1-arm)),17)

# Tuck torso inside a growing abdominal surface, preserve shorts and ties.
bow=smooth((-y-50)/14)*smooth((53-u)/25)*smooth((z-300)/30)*smooth((423-z)/24)
Q[:,2]=Q[:,2]*(1-bow)+(211+(z-370)*.72)*bow
Q[:,0]*=1-.60*bow
Q[:,1]=Q[:,1]*(1-bow)+(-245+(y+70)*1.6)*bow
tuck=smooth((Q[:,2]-255)/102)*smooth((515-Q[:,2])/48)*(1-arm)
Q[:,:2]*=(1-.16*tuck)[:,None]
Q=relax(thin,Q,tuck*.48,6)
# Round out jawline
Q[:,0]*=1-.08*smooth((z-704)/36)*smooth((809-z)/45)*smooth((-y+22)/70)
Q[:,1]-=21*smooth((z-707)/35)*smooth((801-z)/37)*smooth((-y+13)/70)
bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=80)
bel=bpy.context.object
mat=bpy.data.materials.new('Belly');mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.87,.282,.108,1)
bel.data.materials.append(mat)
for face in bel.data.polygons:face.use_smooth=True
R=np.array([v.co[:] for v in bel.data.vertices])
B=R*[271,248,158]+[0,-33,412]
B[:,1]+=24*np.exp(-(B[:,0]/15)**2-((B[:,2]-373)/10)**2)*(B[:,1]<0)
B0=R*[49,41,71]+[0,-9,450]

# Fit broad surfaces towards the corrected scan
from mathutils.bvhtree import BVHTree
tree=BVHTree.FromPolygons(F.tolist(),[p.vertices[:] for p in fat.data.polygons],all_triangles=True)
wface=(1-.95*smooth((-y-65)/19)*smooth((z-750)/23))*smooth((z-680)/34)*smooth((805-z)/37)*smooth((133-u)/55)
wleg=(1-smooth((-y-15)/35)*smooth((z-208)/26)*smooth((63-u)/32))*smooth((z-57)/45)*smooth((321-z)/60)
wupper=smooth((z-487)/66)*smooth((740-z)/69)
wfit=np.maximum.reduce([wface,wleg,wupper,arm*smooth((285-v)/44)])
avg=adj(thin)
ids=np.where(wfit>.01)[0]
for j in range(6):
 near=np.array([tree.find_nearest(q)[0][:] for q in Q[ids]])
 D=np.zeros_like(Q);D[ids]=near-Q[ids]
 for _ in range(5):D=avg(D)
 Q+=D*wfit[:,None]*.53
 Q=mix(Q,avg(Q),wfit*.38)

# Remove long isolated tips by local edge relaxation
for ob,p in [(thin,T),(thin,Q),(fat,F)]:
 av=adj(ob)
 for _ in range(6):
  delta=av(p)-p
  p+=delta*(smooth((np.linalg.norm(delta,axis=1)-1)/3)*smooth((abs(p[:,0])-191)/28)*smooth((470-p[:,2])/55))[:,None]*.75

# Fair the ankle, neckline and waist transitions
area=np.maximum.reduce([smooth((z-48)/24)*smooth((135-z)/34),smooth((z-573)/46)*smooth((714-z)/34),smooth((z-246)/61)*smooth((405-z)/37)*(1-arm)*(1-bow)])
Q=relax(thin,Q,.68*area,14)
Q[:,2]-=smooth((z-710)/24)*smooth((775-z)/40)*smooth((-y-20)/40)*14
# Give the wrist and forearm a fuller contour
Q[:,0]+=d*arm*smooth((v-49)/50)*smooth((345-v)/80)*10

# Seat the knot against the waistband, fair the jaw and the shoe transition.
knot=smooth((-y-43)/14)*smooth((57-u)/24)*smooth((z-301)/29)*smooth((425-z)/29)
Q[:,1]+=knot*(24+smooth((362-z)/42)*15)
Q[:,2]+=knot*smooth((368-z)/42)*12
Q=relax(thin,Q,.58*(knot+smooth((z-650)/36)*smooth((756-z)/26)*smooth((-y+40)/65)),12)
Q[:,1]-=smooth((z-687)/38)*smooth((780-z)/39)*smooth((-y-32)/42)*14
shoe=smooth((93-z)/27)
Q[:,2]+=shoe*9*smooth(z/46)
Q[:,0]+=d*smooth((z-50)/29)*smooth((122-z)/39)*(u-56)*1.1
Q=relax(thin,Q,.6*smooth((z-39)/26)*smooth((125-z)/40),8)

def bones(big):
 h={}
 def add(n,p,q,par=None):h[n]=(np.array(p,dtype=float),np.array(q,dtype=float),par)
 add('Root',(0,0,0),(0,0,75))
 pts=[(0,0,303),(0,0,408),(0,0,530),(0,9,677),(0,14,726),(0,14,946)] if not big else [(0,0,250),(0,0,390),(0,0,535),(0,24,684),(0,27,728),(0,27,946)]
 prev='Root'
 for i,n in enumerate(['Hips','Spine','Chest','Neck','Head']):
  add(n,pts[i],pts[i+1],prev);prev=n
 for k,d in [('.L',1),('.R',-1)]:
  def chain(names,points,parent):
   for n,p,q in zip(names,points,points[1:]):
    add(n+k,(d*p[0],*p[1:]),(d*q[0],*q[1:]),parent);parent=n+k
  chain(['Shoulder','UpperArm','Forearm','Hand'],[(27,12,637),(190,28,630),(310,28,530),(402,16,440),(467,8,351)] if big else [(14,0,641),(54,0,643),(139,0,537),(221,-4,447),(271,-6,360)],'Chest')
  chain(['Thigh','Shin','Foot','Toe'],[(117,0,255),(120,-8,148),(121,5,61),(121,-84,27),(121,-143,22)] if big else [(46,0,310),(51,-4,195),(56,3,66),(66,-58,25),(66,-95,20)],'Hips')
 return h
def weights(o,p,big):
 x,y,z=p.T;u=abs(x)
 am=armMask(p,big)
 leg=smooth(((307 if big else 334)-z)/(118 if big else 102))*(1-.85*smooth(1-u/(83 if big else 42))*smooth((z-(134 if big else 192))/54))
 spine=smooth((z-(275 if big else 325))/129)
 chest=smooth((z-434)/115)
 neck=smooth((z-631)/64);head=smooth((z-679)/41)
 trunk=(1-am)*(1-leg)
 w={'Hips':trunk*(1-spine),'Spine':trunk*(spine-chest),'Chest':trunk*(chest-neck),'Neck':trunk*(neck-head),'Head':trunk*head}
 for k,d in [('.L',1),('.R',-1)]:
  side=(d*x>=0) if d==1 else (d*x>0)
  a=am*side;l=leg*side*(1-am)
  e=smooth((u-310+530-z+76)/150) if big else smooth((u-139+537-z+49)/98)
  hand=smooth((u-402+440-z+43)/86) if big else smooth((u-221+447-z+39)/78)
  sh=smooth((u-(149 if big else 34))/(92 if big else 35))
  knee=smooth(((189 if big else 226)-z)/(82 if big else 63))
  foot=smooth(((91 if big else 96)-z)/46)
  toe=smooth((-y-(61 if big else 40))/45)
  for n,val in [('Shoulder',a*(1-sh)),('UpperArm',a*sh*(1-e)),('Forearm',a*sh*e*(1-hand)),('Hand',a*sh*e*hand),('Thigh',l*(1-knee)),('Shin',l*knee*(1-foot)),('Foot',l*knee*foot*(1-toe)),('Toe',l*knee*foot*toe)]:
   w[n+k]=val
 names=list(w);W=np.stack(list(w.values()),1)
 av=adj(o)
 for _ in range(5):W=.32*W+.68*av(W)
 W[W<.002]=0;W/=W.sum(1)[:,None]
 return names,W
def put(o,p):
 o.data.vertices.foreach_set('co',(p*.001).astype('f').ravel());o.data.update()
 for poly in o.data.polygons:poly.use_smooth=True
 o.data.shade_smooth()
 if o.data.has_custom_normals:
  bpy.context.view_layer.objects.active=o
  bpy.ops.mesh.customdata_custom_splitnormals_clear()
def bind(o,p,big):
 bpy.ops.object.select_all(action='DESELECT')
 tag='Full' if big else 'Transform'
 o.name='Gluttony.'+tag;o.data.name=o.name
 a=bpy.data.armatures.new('Skeleton.'+tag)
 rig=bpy.data.objects.new('Rig.'+tag,a);s.collection.objects.link(rig)
 bpy.context.view_layer.objects.active=rig;rig.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 h=bones(big);end=bones(True)
 for n,(pt,tail,par) in h.items():
  b=a.edit_bones.new(n);b.head=Vector(pt*.001);b.tail=Vector(tail*.001)
  if par:b.parent=a.edit_bones[par]
  b.use_deform=n!='Root'
 bpy.ops.object.mode_set(mode='OBJECT')
 a.display_type='STICK';rig.show_in_front=False
 names,W=weights(o,p,big) if big else nw
 if not big:
  # Use identical skin weights at the belly/shirt boundary.
  extra=np.zeros((len(B),len(names)))
  f=smooth((B[:,2]-295)/138);g=smooth((B[:,2]-446)/122)
  for n,w in [('Hips',1-f),('Spine',f-g),('Chest',g)]:extra[:,names.index(n)]=w
  W=np.vstack([W,extra])
 for name,vals in zip(names,W.T):
  group=o.vertex_groups.new(name=name)
  for i in np.flatnonzero(vals):group.add([int(i)],float(vals[i]),'REPLACE')
 o.parent=rig;o.modifiers.new('Skin','ARMATURE').object=rig
 if big:return rig
 basis=o.shape_key_add(name='Basis')
 key=o.shape_key_add(name='Obese')
 delta={n:end[n][0]-h[n][0] for n in h}
 target=np.vstack([Q,B])-W@np.array([delta[n] for n in names])
 key.data.foreach_set('co',(target*.001).astype('f').ravel())
 key.slider_max=1.12
 for n,(pt,tail,par) in h.items():
  if not par:continue
  local=a.bones[n].matrix_local.to_3x3().inverted()@Vector((delta[n]-delta[par])*.001)
  for i,c in enumerate(local):
   if abs(c)<1e-7:continue
   drv=rig.pose.bones[n].driver_add('location',i).driver
   var=drv.variables.new();var.name='gain';var.type='SINGLE_PROP'
   var.targets[0].id_type='KEY';var.targets[0].id=o.data.shape_keys
   var.targets[0].data_path='key_blocks["Obese"].value'
   drv.expression='gain*%.9f'%c
 return rig
put(fat,F);put(thin,T);put(bel,B0)
full=bind(fat,F,True)
# Make weights before joining the abdomen.
nw=weights(thin,T,False)
bpy.ops.object.select_all(action='DESELECT')
for obj in (thin,bel):obj.select_set(True)
bpy.context.view_layer.objects.active=thin
bpy.ops.object.join()
rig=bind(thin,T,False)
key=thin.data.shape_keys.key_blocks['Obese']

def evalmesh(o):
 bpy.context.view_layer.update()
 m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
 return np.array([v.co[:] for v in m.vertices])*1000
for value in (0,.5,1):
 key.value=value
 actual=evalmesh(thin)
 err=np.max(abs(actual-((1-value)*np.vstack([T,B0])+value*np.vstack([Q,B]))))
 print('CHECK',value,err)
 assert err<.02
for r,o in [(rig,thin),(full,fat)]:
 b=r.pose.bones['Forearm.L'];b.rotation_mode='XYZ'
 before=evalmesh(o);b.rotation_euler.x=.65
 after=evalmesh(o);print('Bend',np.linalg.norm(after-before,axis=1).max())
 b.rotation_euler.x=0
full.hide_render=True;fat.hide_render=True
full.hide_set(True);fat.hide_set(True)

s.render.fps=24;s.frame_start=1;s.frame_end=36
for frame,value in [(1,0),(10,0),(12,.16),(15,1.055),(18,.967),(21,1.012),(24,1),(36,1)]:
 key.value=value;key.keyframe_insert('value',frame=frame)
thin.data.shape_keys.animation_data.action.name='Gulp • 24fps'
for f,n in [(10,'Gulp'),(15,'Pop'),(24,'Settle')]:s.timeline_markers.new(n,frame=f)
s.frame_set(1)
rig.show_in_front=False
bpy.ops.object.select_all(action='DESELECT')
thin.select_set(True);bpy.context.view_layer.objects.active=thin
thin.active_shape_key_index=1
for obj in (full,fat):
 obj.hide_set(False)
collection=bpy.data.collections.new('02 • Full scan • standalone rig')
s.collection.children.link(collection)
for obj in (full,fat):
 collection.objects.link(obj);s.collection.objects.unlink(obj);obj.hide_render=False
collection.hide_render=False
bpy.context.view_layer.layer_collection.children[collection.name].exclude=True
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.9,.9,.9,1)
bpy.ops.object.camera_add(location=(0,-5,.5),rotation=(math.pi/2,0,0))
s.camera=bpy.context.object;s.camera.data.type='ORTHO';s.camera.data.ortho_scale=1.16
bpy.ops.object.light_add(type='AREA',location=(-1,-2,2.5))
l=bpy.context.object;l.rotation_euler=(Vector((0,0,.5))-l.location).to_track_quat('-Z','Y').to_euler()
l.data.energy=70;l.data.size=2
for obj in (s.camera,l):obj.hide_set(True)
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
s.render.resolution_x=s.render.resolution_y=768
bpy.context.view_layer.objects.active=thin;thin.select_set(True)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  sp=area.spaces.active;sp.shading.color_type='TEXTURE';sp.overlay.show_floor=False;sp.overlay.show_axis_x=False;sp.overlay.show_axis_y=False;sp.overlay.show_outline_selected=False
  sp.region_3d.view_location=(0,0,.5);sp.region_3d.view_distance=1.65
  sp.region_3d.view_rotation=(.70710678,.70710678,0,0);sp.region_3d.view_perspective='ORTHO'
 if area.type=='PROPERTIES':area.spaces.active.context='DATA'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'GluttonyTrainer.blend'))

