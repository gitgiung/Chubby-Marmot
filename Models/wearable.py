"""Blender 5.3: run on the original Marmot08.blend. Dimensions below are mm."""
import bpy as b, bmesh, math, random
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector as V, Matrix
from pathlib import Path
out=Path(__file__).resolve().parent
dest=out.parents[1]/'Assets/Marmot08/Resources/Headwear'
dest.mkdir(exist_ok=True,parents=True)
s=b.context.scene
rig=s.objects['MarmotRig']
body=rig.children[0]
rig.animation_data.action=b.data.actions['Idle']
s.frame_set(1)
bind=rig.data.bones['Head'].matrix_local
rng=random.Random(35)
colors='172947 354f75 fff5dc e69814 ffc13c ffe2ae 72895d 455f41 a2b985 ffb421 ffe578 b90726 df3028 ffbda3 adb7c3 535968 25202a b85618 e69139 ffc773 ffe3a5 f74e19 b1270b d39a5b 743f24 271915 fffffa d99038 674434 462f28 151117 d8c9ac'.split()
mats=[]
for i,h in enumerate(colors):
    c=[(n/255)**2.2 for n in bytes.fromhex(h)]+[1]
    mat=b.data.materials.new('Swatch%02d'%i)
    mat.diffuse_color=c
    mat.use_nodes=True
    bs=mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=c
    bs.inputs['Roughness'].default_value=.28 if i in (9,10,11,14,15,30) else .68
    bs.inputs['Metallic'].default_value=.72 if i in (9,10,14,15) else 0
    mats.append(mat)
# A single palette and submesh per wearable in Unity.
for name in (["Dyes","Finish"] if asset=="Hats" else []):
    im=b.data.images.new(name,256,128,alpha=True)
    im.colorspace_settings.name='Non-Color'
    px=[]
    for y in range(128):
        for x in range(256):
            i=y//32*8+x//32
            px.extend([n/255 for n in bytes.fromhex(colors[i])]+[1] if name=='Dyes' else
                      [float(i in (9,10,14,15))*.72,0,0,.72 if i in (9,10,11,14,15,30) else .32])
    im.pixels[:]=px
    im.filepath_raw=str(dest/(name+'.png'))
    im.file_format='PNG'
    im.save()

verts=[]; faces=[]; ids=[]; hats=[]
def grid(c,rows,loop=False):
    start=len(verts); n=len(rows[0])
    for row in rows: verts.extend(row)
    for j in range(len(rows)-int(not loop)):
        a=start+j*n; d=start+(j+1)%len(rows)*n
        for k in range(n):
            l=(k+1)%n
            faces.append((a+k,a+l,d+l,d+k));ids.append(c)

def ring(n):return [tau*i/n for i in range(n)]
def lathe(c,profile,center=(0,0,0),n=48,scale=1,tilt=0):
    grid(c,[[V(center)+V((r*cos(t),scale*r*sin(t),z+tilt*r*sin(t))) for t in ring(n)] for r,z in profile],True)

def ball(c,p,size,n=16,rot=None):
    a,bh,h=size
    R=rot if rot is not None else Matrix.Identity(3)
    grid(c,[[V(p)+R@V((a*cos(u)*cos(t),bh*cos(u)*sin(t),h*sin(u))) for t in ring(n)]
            for u in [pi*(i/(n//2)-.5) for i in range(n//2+1)]])

def tube(c,points,r,n=8,closed=False):
    pts=list(map(V,points)); rows=[]
    for j,p in enumerate(pts):
        v=(pts[(j+1)%len(pts) if closed else min(j+1,len(pts)-1)]-pts[j-1 if j or closed else 0]).normalized()
        u=v.orthogonal().normalized() if not j else (u-v*v.dot(u)).normalized()
        w=v.cross(u)
        radius=r if isinstance(r,(int,float)) else r[j]
        rows.append([p+radius*(cos(t)*u+sin(t)*w) for t in ring(n)])
    if not closed:rows=[[pts[0]]*n]+rows+[[pts[-1]]*n]
    grid(c,rows,closed)

def welt(c,r,z,width,scale=1,tilt=0):
    tube(c,[(r*cos(t),scale*r*sin(t),z+tilt*r*sin(t)) for t in ring(56)],width,8,True)

def finish(name):
    mesh=b.data.meshes.new(name)
    mesh.from_pydata([(origin.x+x*.001,y*.001,origin.z+z*.001) for x,y,z in verts],[],faces)
    for mat in mats:mesh.materials.append(mat)
    for f,i in zip(mesh.polygons,ids):f.material_index=i;f.use_smooth=True
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000001)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(mesh);bm.free()
    uv=mesh.uv_layers.new()
    for f in mesh.polygons:
        i=f.material_index
        for k in f.loop_indices:uv.data[k].uv=((i%8+.5)/8,(i//8+.5)/4)
    mesh.update()
    obj=b.data.objects.new(name,mesh);s.collection.objects.link(obj)
    hats.append(obj)
    print(name,len(mesh.vertices),sum(len(f.vertices)-2 for f in mesh.polygons),'tris')
    verts.clear();faces.clear();ids.clear()


def export(bone='Head', frame=None):
    # Unity mirrors X on importing a Z-up FBX.
    if frame is None: frame=bind
    b.ops.object.select_all(action='DESELECT')
    exports=[]
    for hat in hats:
        copy=hat.copy();copy.data=hat.data.copy()
        hat.name='Source_'+hat.name
        copy.name=hat.data.name
        copy.data.transform(frame.inverted())
        copy.data.materials.clear()
        s.collection.objects.link(copy);copy.select_set(True);exports.append(copy)
    b.ops.export_scene.fbx(filepath=str(dest/(asset+'.fbx')),use_selection=True,axis_forward='-Y',axis_up='Z',
        apply_scale_options='FBX_SCALE_ALL',bake_anim=False,object_types={'MESH'},use_triangles=True)
    for obj in exports:b.data.objects.remove(obj,do_unlink=True)
    for o in list(s.objects):
        if o not in hats and o not in [body,rig]:o.hide_render=True
    for i,hat in enumerate(hats):
        hat.parent=rig;hat.parent_type='BONE';hat.parent_bone=bone
        hat.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones[bone].length,0))@rig.data.bones[bone].matrix_local.inverted()
        hidden=not hat.name.startswith('Source_01_')
        hat.hide_render=hidden;hat.hide_set(hidden)
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(out/(out.name+'.blend')),compress=True)
def render():
    # Contact sheet from evaluated player geometry.
    b.context.view_layer.update()
    dg=b.context.evaluated_depsgraph_get()
    base=b.data.meshes.new_from_object(body.evaluated_get(dg))
    body.hide_render=True
    def layout(i):return V((0,(i%cols-(cols-1)/2)*dx,((rows-1)/2-i//cols)*dz))
    for i in range(rows*cols):
        offset=layout(i)
        model=b.data.objects.new('Preview',base);s.collection.objects.link(model)
        model.location=offset
    for hat in hats:
        offset=layout(int(hat.data.name[:2])-1)
        hat.hide_render=False;hat.hide_set(False)
        hat.matrix_parent_inverse=hat.matrix_parent_inverse.copy()
        hat.parent=None
        hat.matrix_world=Matrix.Translation(offset)@rig.pose.bones['Head'].matrix@bind.inverted()
    s.world=b.data.worlds.new('Softbox');s.world.color=(.68,.65,.61)
    for loc,power,size in [((2,-2,3),190,3),((2,2,1),110,3),((-2,0,3),220,3)]:
        b.ops.object.light_add(type='AREA',location=loc)
        l=b.context.object;l.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=size
    b.ops.object.camera_add(location=(4,0,.88 if asset=="Hats" else .80))
    cam=s.camera=b.context.object
    cam.rotation_euler=V((-4,0,-.56)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width
    s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.max_bounces=2;s.cycles.use_denoising=True
    s.render.resolution_x=rx;s.render.resolution_y=ry;s.render.resolution_percentage=100
    s.render.filepath=str(out/'Preview.png');s.render.image_settings.file_format='PNG'
    s.view_settings.exposure=0
    b.ops.render.render(write_still=True)
