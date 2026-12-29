import bpy as b, math, os
from math import pi,sin,cos,sqrt
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
out=os.path.dirname(__file__)
def mat(name,c,scale=(2,35,45),metal=0,rough=.45):
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*c,1)
 n=m.node_tree.nodes;link=m.node_tree.links.new
 bs=n.get('Principled BSDF');bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 coord=n.new('ShaderNodeTexCoord');coord.location=(-1100,0)
 v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=scale;v.location=(-900,0)
 noise=n.new('ShaderNodeTexNoise');noise.location=(-700,0);noise.inputs['Scale'].default_value=2;noise.inputs['Detail'].default_value=4;noise.inputs['Distortion'].default_value=.34
 ramp=n.new('ShaderNodeValToRGB');ramp.location=(-440,80)
 for e,k,t in zip(ramp.color_ramp.elements,[.52,1.34],[.25,.75]):e.color=(*(a*k for a in c),1);e.position=t
 bump=n.new('ShaderNodeBump');bump.location=(-200,-250);bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.002
 for a,d in [(coord.outputs['Object'],v.inputs[0]),(v.outputs[0],noise.inputs[0]),(noise.outputs[0],ramp.inputs[0]),(ramp.outputs[0],bs.inputs['Base Color']),(noise.outputs[0],bump.inputs['Height']),(bump.outputs[0],bs.inputs['Normal'])]:link(a,d)
 if name=='Maple':
  flat=n.new('ShaderNodeVectorMath');flat.operation='MULTIPLY';flat.inputs[1].default_value=(1,0,1);flat.location=(-1500,330)
  rad=n.new('ShaderNodeVectorMath');rad.operation='LENGTH';rad.location=(-1300,330)
  mix=n.new('ShaderNodeCombineXYZ');mix.location=(-1100,330)
  link(coord.outputs['Object'],flat.inputs[0]);link(flat.outputs[0],rad.inputs[0]);link(rad.outputs['Value'],mix.inputs[0])
  sep=n.new('ShaderNodeSeparateXYZ');sep.location=(-1300,600);link(coord.outputs['Object'],sep.inputs[0]);link(sep.outputs['Y'],mix.inputs[1]);link(sep.outputs['Z'],mix.inputs[2]);link(mix.outputs[0],v.inputs[0])
  v.inputs[1].default_value=(56,44,2);noise.inputs['Distortion'].default_value=.15
 return m
oak=mat('Honey oak',(.52,.248,.082))
end=mat('Posts',(.44,.19,.061),(34,35,2))
rim=mat('Maple',(.63,.281,.065),(10,44,10))
boards=[mat('Chestnut '+str(i),(.29*i,.112*i,.042*i),(34,2,40)) for i in (.83,1,1.12,.95,1.04)]
felt=mat('Olive felt',(.118,.148,.053),(85,)*3,0,.92)
iron=mat('Forged iron',(.13,.098,.078),(24,)*3,.76,.39)
bronze=mat('Aged brass',(.36,.21,.097),(28,)*3,.73)
rubber=mat('Roller tread',(.033,.024,.02),(75,)*3)
gold=mat('Wheat relief',(.83,.424,.091),(7,)*3,.22)
def group(name,pos):
 o=b.data.objects.new(name,None);s.collection.objects.link(o);o.location=pos;o.empty_display_size=.14;return o
base=group('Cradle',(0,0,0))
h=.41+sqrt(1.23**2-.77**2)
wheel=group('Wheel • Spin Y',(0,0,h));wheel.lock_location=(True,)*3;wheel.lock_rotation=(True,False,True)
def finish(o,name,p,m,par,bev=0):
 o.name=name;o.parent=par;o.location=p;o.data.materials.append(m)
 if bev:
  mod=o.modifiers.new('Soft edges','BEVEL');mod.width=bev;mod.segments=3;mod.harden_normals=True
  o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o
def box(name,p,size,m,par=base,bev=.012):
 b.ops.mesh.primitive_cube_add(size=1);o=b.context.object;o.dimensions=size;b.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,name,p,m,par,bev)
def cyl(name,p,r,w,m,par=base):
 b.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=w,rotation=(pi/2,0,0))
 return finish(b.context.object,name,p,m,par,min(.004,w*.18))
def mesh(name,vs,fs,p,m,par,bev):
 data=b.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
 o=b.data.objects.new(name,data);s.collection.objects.link(o)
 return finish(o,name,p,m,par,bev)
def arc(name,y,width,ri,ro,m,start,span,count,bevel):
 vs=[];fs=[]
 for i in range(count+1):
  a=start+span*i/count
  for r,d in [(ri,-1),(ro,-1),(ro,1),(ri,1)]:vs.append((r*cos(a),d*width/2,r*sin(a)))
  if i:
   j=4*i
   for k in range(4):
    l=(k+1)%4;fs.append((j-4+k,j-4+l,j+l,j+k))
 if span==2*pi:
  vs=vs[:-4];fs=[tuple(v%len(vs) for v in f) for f in fs]
 else:fs.extend([(3,2,1,0),tuple(range(count*4,count*4+4))])
 o=mesh(name,vs,fs,(0,y,0),m,wheel,bevel)
 for f in list(o.data.polygons)[:count*4]:f.use_smooth=f.index%2==1
arc('Continuous olive liner',0,.536,.977,1.009,felt,0,2*pi,192,.006)
for d in [-1,1]:
 for i in range(6):arc('Maple rim',d*.30,.076,.967,1.1,rim,i*pi/3+.21,pi/3-.0018,32,.009)
for i in range(48):
 a=i*pi/24
 o=box('Stave', (1.043*sin(a),0,1.043*cos(a)),(.131,.527,.068),boards[i%5],wheel,.004);o.rotation_euler.y=a
for d in [-1,1]:
 box('Long rail',(0,d*.36,.149),(2.05,.133,.192),oak,bev=.019)
 box('Cross tie',(d*1.016,0,.148),(.139,.802,.174),boards[2],bev=.017)
 for q in [-1,1]:
  box('Foot',(d*1.016,q*.36,.15),(.182,.19,.30),end,bev=.029)
  box('Tenon',(d*1.016,q*.463,.151),(.084,.023,.063),oak,bev=.008)
 x=d*.77
 axle=group('Rollers '+str(d),(x,0,.41))
 driver=axle.driver_add('rotation_euler',1).driver
 var=driver.variables.new();var.name='spin';var.type='SINGLE_PROP';var.targets[0].id=wheel;var.targets[0].data_path='rotation_euler[1]'
 driver.expression='-spin*110/13'
 cyl('Shaft',(0,0,0),.036,.96,iron,axle)
 for q in [-1,1]:
  cyl('Tyre',(0,q*.30,0),.13,.09,rubber,axle)
  for t in [-1,1]:cyl('Flange',(0,q*.30+t*.048,0),.121,.012,iron,axle)
  cyl('Hub',(0,q*.367,0),.076,.044,bronze,axle)
  box('Bearing upright',(x,q*.409,.331),(.158,.046,.158),iron,bev=.014)
  cyl('Bearing',(x,q*.409,.41),.079,.046,iron)
  cyl('Axle cap',(0,q*.456,0),.047,.046,bronze,axle)
  box('Strap',(x,q*.436,.158),(.158,.028,.211),iron,bev=.012)
  box('Saddle',(x,q*.36,.257),(.158,.177,.028),iron,bev=.01)
  for z in [.105,.204]:cyl('Rivet',(x,q*.454,z),.023,.016,bronze)

arc('Drum backing',0,.53,1.005,1.037,boards[0],0,2*pi,192,.001)
for q in [-1,1]:
 stem=box('Ear of wheat',(-.008,q*.432,.14),(.344,.014,.009),gold,bev=.004);stem.rotation_euler.y=-.215
 for i in range(5):
  for side in [-1,1]:
   x=-.097+i*.055
   vs=[(-.046,0,0),(.046,0,0)];fs=[]
   for j in range(1,10):
    for k in range(12):
     a=k*pi/6;r=.016*sin(j*pi/10)**1.45
     vs.append((.092*j/10-.046,r*cos(a),r*sin(a)))
   for j in range(10):
    for k in range(12):
     a=2+(j-1)*12+k;c=2+(j-1)*12+(k+1)%12
     fs.append((0,c+12,a+12) if j==0 else ((a,c,1) if j==9 else (a,c,c+12,a+12)))
   o=mesh('Grain',vs,fs,(x,q*.436,.14+x*.215+side*.026),gold,base,0);o.rotation_euler.y=-.215-side*.66
   for f in o.data.polygons:f.use_smooth=True
studio=b.data.collections.new('Studio • preview only');s.collection.children.link(studio)
def stage(o):
 for c in list(o.users_collection):c.objects.unlink(o)
 studio.objects.link(o);o.hide_set(True)
def aim(o,pos):
 o.location=pos;o.rotation_euler=(Vector((0,0,1.22))-o.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add();cam=b.context.object;s.camera=cam;aim(cam,(-3.6,-7,3.35));cam.data.type='ORTHO';cam.data.ortho_scale=3.03;stage(cam)
for pos,size,power,color in [((-3,-4,5),4,510,(1,.85,.66)),((4,-2,3),3,285,(.83,.91,1)),((1,3,4),2,305,(1,.84,.55))]:
 b.ops.object.light_add(type='AREA');o=b.context.object;aim(o,pos);o.data.energy=power;o.data.size=size;o.data.color=color;stage(o)
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001));o=b.context.object;o.data.materials.append(mat('Backdrop',(.34,.366,.308),(.02,)*3));stage(o)
s.world=b.data.worlds.new('Sky');s.world.color=(.32,.32,.32)
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True
s.render.resolution_x=s.render.resolution_y=1200;s.render.resolution_percentage=100
s.render.filepath='//CatWheel.png'
b.ops.object.select_all(action='DESELECT');wheel.select_set(True);b.context.view_layer.objects.active=wheel
for a in b.context.screen.areas:
 if a.type=='VIEW_3D':
  v=a.spaces.active;v.overlay.show_overlays=False;v.shading.color_type='MATERIAL';v.shading.show_cavity=True
  v.region_3d.view_rotation=cam.rotation_euler.to_quaternion();v.region_3d.view_location=(0,0,1.22);v.region_3d.view_distance=4.1;v.region_3d.view_perspective='ORTHO'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=os.path.join(out,'CatWheel.blend'),compress=True)
b.ops.render.render(write_still=True)

