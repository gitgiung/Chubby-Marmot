"""Run with Blender 5.3 --background --factory-startup --python build.py
Optional -- 1 3 ... selects villagers. Rebuilds only the derived rig files.
"""
import bpy, math, sys, numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion
ROOT=Path(__file__).resolve().parent
# millimetres: shoulder x/z, armpit x/z, wrist x/z, hand depth, chin, hip,
# leg spacing (half), ankle depth, robe bottom, head depth
FIT=[
 (164,626,200,499,356,447,10,700,337,104,7,174,17),
 (99,614,116,533,277,447,-4,720,342,73,5,162,5),
 (128,541,188,410,299,391,7,599,308,88,20,156,20),
 (181,627,217,470,378,415,8,684,346,131,21,189,22),
 (122,611,152,507,301,447,14,705,340,85,16,155,29),
 (96,604,122,528,277,428,-8,676,330,74,2,146,10),
 (154,623,185,502,343,446,10,700,332,108,11,163,20),
 (139,552,202,399,311,391,0,613,336,107,11,202,8),
 (97,499,145,413,261,367,-5,578,288,77,-5,163,5),
 (107,615,128,533,285,443,-22,690,340,88,-12,167,0)]
SIDES=[(1,'.L'),(-1,'.R')]
def smooth(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)

def build(idx):
    sx,sz,px,pz,wx,wz,ay,chin,hip,lx,ly,hem,hy=FIT[idx-1]
    src,=(ROOT.parent/'Villagers').glob(f'{idx:02}-*/*.blend')
    folder=ROOT/src.parent.name
    folder.mkdir(exist_ok=True)
    base=folder/(src.stem+'-Rig')
    bpy.ops.wm.open_mainfile(filepath=str(src))
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.render.fps=24
    obj,=[ob for ob in scene.objects if ob.type=='MESH']
    # Tripo splits vertices on UV islands. Weld coincident positions before
    # diffusing weights so the two sides of each seam stay together.
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=.00001)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm=bpy.data.armatures.new(src.stem)
    rig=bpy.data.objects.new('VillagerRig',arm)
    scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(n,a,b,parent=None):
        v=arm.edit_bones.new(n)
        v.head=Vector(a)*.001
        v.tail=Vector(b)*.001
        if parent:v.parent=arm.edit_bones[parent]
    def chain(names,pts,parent,side=''):
        for n,p,q in zip(names.split(),pts,pts[1:]):
            bone(n+side,p,q,parent)
            parent=n+side
    waist=hip+(sz-hip)*.32
    chest=hip+(sz-hip)*.68
    bone('Root',(0,0,0),(0,0,95))
    chain('Hips Spine Chest Neck Head',[(0,ly*.35,hip-18),(0,0,waist),(0,0,chest),(0,ay,chin-39),(0,hy,chin+15),(0,hy,934)],'Root')
    dx,dz=wx-sx,sz-wz
    length=math.hypot(dx,dz)
    u,v=dx/length,dz/length
    reach=max((abs(p.co.x*1000)-wx)*u+(wz-p.co.z*1000)*v for p in obj.data.vertices if abs(p.co.x*1000)>wx)
    knee=hem+17
    ankle=round(hip*.19)
    for d,k in SIDES:
        chain('Shoulder UpperArm Forearm Hand',[(d*sx*.25,ay,sz-10),(d*sx,ay,sz),(d*(sx+.54*dx),ay+5,sz-.54*dz),(d*wx,ay,wz),(d*(wx+reach*u),ay,wz-reach*v)],'Chest',k)
        chain('Thigh Shin Foot Toe',[(d*lx*.88,ly*.35,hip),(d*lx,ly-10,knee),(d*lx,ly,ankle),(d*lx,ly-hip*.26,30),(d*lx,ly-hip*.42,23)],'Hips',k)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type='OCTAHEDRAL'
    rig.show_in_front=True
    verts=obj.data.vertices
    groups={b.name:obj.vertex_groups.new(name=b.name) for b in arm.bones}
    W=np.zeros((len(verts),len(groups)))
    diffusion=np.zeros(len(verts))
    for point in verts:
        x,y,z=point.co*1000
        k='.L' if x>0 else '.R'
        x=abs(x)
        # Sleeves pass outside the armpit. Keep the scarf and plaits off the arms.
        boundary=px+max(.80*(pz-z),-.42*(z-pz),sx-px-25)
        if x>boundary and z<sz+50 and abs(y-ay)<110 and not (idx==9 and y>36 and z>435) and not (idx==6 and z>555 and x>168):
            t=((x-sx)*u+(sz-z)*v)/length
            a=smooth((t+.12)/.37)
            f=smooth((t-.36)/.36)
            h=smooth((t-.90)/.20)
            weights={'Chest':1-a,'UpperArm'+k:a*(1-f),'Forearm'+k:f-h,'Hand'+k:h}
        elif z<hip+18:
            shin=smooth((knee+34-z)/68)
            foot=smooth((ankle+26-z)/52)
            toe=smooth((ly-y-hip*.20)/45)
            leg=smooth((hip+10-z)/(hip-hem+42))*smooth((x+6)/lx)
            rim=smooth((math.hypot(x*.72,y-ly)-lx*.83)/(lx*.5))
            leg=1-smooth((z-hem+12)/38)*(1-leg*(1-.82*rim))
            weights={'Hips':1-leg,'Thigh'+k:leg*(1-shin),'Shin'+k:leg*(shin-foot),'Foot'+k:leg*foot*(1-toe),'Toe'+k:leg*foot*toe}
        else:
            a=smooth((z-waist+42)/84)
            b=smooth((z-chest+41)/82)
            n=smooth((z-chin+64)/48)
            h=smooth((z-chin+23)/40)
            weights={'Hips':1-a,'Spine':a*(1-b),'Chest':a*b*(1-n),'Neck':n*(1-h),'Head':h}
            if idx==9 and x>137 and y>36 and z>435:weights={'Head':1}
            if idx==6 and x>168 and 555<z<765:weights={'Neck':1}
            if idx==10 and y<-103 and x<36 and z>609:weights={'Head':1}
            if idx in (1,7) and y>125 and z>655:
                h=smooth((z-655)/46)
                weights={'Head':h,'Neck':1-h}
        for n,w in weights.items():W[point.index,groups[n].index]=max(0,w)
        diffusion[point.index]=max(.72*smooth((x-sx*.5)/55)*smooth((wx-x)/83)*smooth((z-wz+55)/80)*smooth((chin+5-z)/54),.46*smooth((60-abs(z-hem))/35))
        if idx in (1,6,7,10) and abs(z-chin)<114:
            diffusion[point.index]=max(diffusion[point.index],.66)
    edges=np.array([e.vertices[:] for e in obj.data.edges])
    i,j=np.concatenate([edges,edges[:,::-1]]).T
    count=np.bincount(i,minlength=len(verts)).clip(min=1)
    for _ in range(9):
        avg=np.zeros_like(W)
        np.add.at(avg,i,W[j])
        W+=(avg/count[:,None]-W)*diffusion[:,None]
    for index,row in enumerate(W):
        keep=[int(a) for a in row.argsort()[-4:] if row[a]>1e-5]
        total=sum(row[a] for a in keep)
        assert total>0
        for a in keep:obj.vertex_groups[a].add([index],row[a]/total,'REPLACE')
    obj.parent=rig
    obj.modifiers.new('Skin','ARMATURE').object=rig
    obj.shape_key_add(name='Basis')
    scale=reach/123
    for title,amount in [('HalfGrip',.5),('Fist',1.)]:
        key=obj.shape_key_add(name=title,from_mix=False)
        key.value=0.0
        for p in key.data:
            x,y,z=p.co*1000
            a,b=(abs(x)-wx)/scale,(wz-z)/scale
            t,r=a*u+b*v,a*v-b*u
            if t<0 or abs(r)>77 or abs(x)<wx-38:continue
            yy=(y-ay)/scale
            thumb=smooth((-r-12)/22)*smooth((8-yy)/27)*smooth((111-t)/29)
            flex=smooth(t/55)*amount
            start=42-6*smooth((yy-23)/40)
            radius=17/amount
            angle=min(3.35,max(0,t-start)/radius)
            width=(r+4)*(1-.41*flex)
            along=min(t,start)+(radius+width)*math.sin(angle)
            normal=-4-radius+(radius+width)*math.cos(angle)
            along+=thumb*flex*(t+6-along)
            normal+=thumb*flex*(-55-normal)
            yy+=thumb*flex*30+(1-thumb)*flex*(8-yy)*.16
            p.co=Vector((math.copysign(wx+scale*(along*u+normal*v),x),ay+scale*yy,wz-scale*(along*v-normal*u)))*.001
        # Spread the bend over the joined finger surface, retaining the cuff.
        rest=np.array([p.co[:] for p in verts])
        grip=np.array([p.co[:] for p in key.data])
        mask=np.clip(((abs(rest[:,0])*1000-wx)*u+(wz-rest[:,2]*1000)*v)/(45*scale),0,1)
        mask*=abs(rest[:,0])*1000>wx-35
        for _ in range(4):
            avg=np.zeros_like(grip)
            np.add.at(avg,i,grip[j])
            grip+=.35*amount*mask[:,None]*(avg/count[:,None]-grip)
        key.data.foreach_set('co',grip.astype('f').ravel())
    obj.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(0,0,.5)
            area.spaces.active.region_3d.view_distance=1.6
            area.spaces.active.shading.type='MATERIAL'
            area.spaces.active.overlay.show_overlays=False
    bpy.ops.wm.save_as_mainfile(filepath=str(base.with_suffix('.blend')))
    bpy.ops.export_scene.fbx(filepath=str(base.with_suffix('.fbx')),use_selection=True,add_leaf_bones=False,bake_anim=False,path_mode='COPY',embed_textures=True,use_mesh_modifiers=False)
    bpy.ops.export_scene.gltf(filepath=str(base.with_suffix('.glb')),use_selection=True,export_animations=False,export_morph=True,export_skins=True)
    # Pose only after saving. Bone axes are expressed in rest space.
    def turn(n,axis,angle):
        b=rig.pose.bones[n]
        b.rotation_quaternion=Quaternion(b.bone.matrix_local.to_3x3().inverted()@Vector(axis),math.radians(angle))
    X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
    turn('Head',Z,23)
    turn('Spine',X,6)
    turn('Hips',X,-6)
    turn('Thigh.L',X,-32)
    turn('Shin.L',X,50)
    turn('Foot.L',X,-15)
    turn('Thigh.R',X,12)
    turn('Shin.R',X,8)
    turn('UpperArm.L',Y,24)
    turn('UpperArm.R',Y,-19)
    turn('Forearm.L',X,-74)
    turn('Forearm.R',X,-41)
    obj.data.shape_keys.key_blocks['Fist'].value=1
    bpy.context.view_layer.update()
    mesh=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    co=np.array([p.co[:] for p in mesh.vertices])
    orig=np.array([p.co[:] for p in verts])
    delta=np.linalg.norm(co[i]-co[j],axis=1)-np.linalg.norm(orig[i]-orig[j],axis=1)
    print('DONE',idx,len(verts),'stretch mm',round(delta.max()*1000),np.round(orig[i[delta.argmax()]]*1000),np.round(orig[j[delta.argmax()]]*1000),flush=True)
    scene.render.engine='CYCLES'
    scene.cycles.samples=3
    scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=480
    scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.color=(.9,.9,.9)
    bpy.ops.object.light_add(type='AREA',location=(-1,-2,2.5))
    light=bpy.context.object
    light.data.energy=150
    light.data.size=3
    light.rotation_euler=(Vector((0,0,.5))-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam=scene.camera=bpy.context.object
    cam.data.type='ORTHO'
    cam.data.ortho_scale=1.16
    for num,loc in enumerate([(0,-3,.5),(2.4,-2,.95)]):
        cam.location=loc
        cam.rotation_euler=(Vector((0,0,.49))-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(folder/f'Bend{num}.png')
        bpy.ops.render.render(write_still=True)

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for idx in (map(int,args) if args else range(1,11)):
    build(idx)
