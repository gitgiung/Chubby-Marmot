"""Generate one grooved wheat kernel, the world mesh and its HUD icon."""
import bpy as b, bmesh
from math import sin,cos,pi,exp
from mathutils import Vector as V, Matrix
from pathlib import Path
out=Path(__file__).resolve().parent
dest=out.parents[1]/'Assets/Marmot08/Resources/Wheat'
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
verts=[];faces=[];ids=[]
# Swatches in the existing Marmot palette.
for i in range(37):
    u=pi*i/36
    z=-.119*cos(u)
    r=.069*sin(u)**.78*(1+.20*cos(u))
    for j in range(48):
        t=2*pi*j/48
        groove=exp(-((sin(t)-.08*cos(u))/.18)**2)*max(0,cos(t))
        verts.append((r*sin(t)+.009*sin(u)**2,.84*r*cos(t)-.36*r*groove,z))
        if i:
            a=(i-1)*48+j;c=(i-1)*48+(j+1)%48
            faces.append((a,c,c+48,a+48))
            ids.append(17 if groove>.72 and i>4 and i<32 else 18 if groove>.43 or i<4 else 19 if i>28 else 4)
for i in range(-2,3):
    base=len(verts)
    for j in range(6):
        f=j/5
        for k in range(8):
            t=k*pi/4;r=.005*(1-f**2)
            verts.append((i*(.006+.008*f)+r*cos(t),.002+r*sin(t)-.012*f,.103+(.046-.008*abs(i))*f))
            if j:
                a=base+8*(j-1)+k;c=base+8*(j-1)+(k+1)%8
                faces.append((a,c,c+8,a+8));ids.append(5 if i%2 else 19)
mesh=b.data.meshes.new('Wheat')
mesh.from_pydata(verts,[],faces)
for i in range(32):
    mat=b.data.materials.new('Grain%02d'%i)
    h={4:'f9af27',5:'ffe2ae',17:'a04b0e',18:'ed9221',19:'ffcb63'}.get(i,'ffffff')
    mat.diffuse_color=[(n/255)**2.2 for n in bytes.fromhex(h)]+[1]
    mat.use_nodes=True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=mat.diffuse_color
    mesh.materials.append(mat)
for f,i in zip(mesh.polygons,ids):f.material_index=i;f.use_smooth=True
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000001)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(mesh);bm.free()
uv=mesh.uv_layers.new()
for f in mesh.polygons:
    i=f.material_index
    for k in f.loop_indices:uv.data[k].uv=((i%8+.5)/8,(i//8+.5)/4)
o=b.data.objects.new('Wheat',mesh);s.collection.objects.link(o)
copy=o.copy();copy.data=mesh.copy();copy.data.materials.clear()
copy.data.transform(Matrix.Rotation(-pi/2,4,'X'))
s.collection.objects.link(copy);copy.select_set(True)
b.ops.export_scene.fbx(filepath=str(dest/'Kernel.fbx'),use_selection=True,axis_forward='-Y',axis_up='Z',apply_scale_options='FBX_SCALE_ALL',bake_anim=False,use_triangles=True)
b.data.objects.remove(copy,do_unlink=True)
for loc,power,size in [((-.4,1,1),13,1),((1,.4,.1),5,.6),((.2,-1,.5),40,.5)]:
    b.ops.object.light_add(type='AREA',location=loc)
    l=b.context.object;l.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=size
b.ops.object.camera_add(location=(.15,2,.28))
cam=s.camera=b.context.object;cam.rotation_euler=V((-.15,-2,-.27)).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=.29
o.rotation_euler.y=-.55
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.max_bounces=2;s.cycles.use_denoising=True
s.render.film_transparent=True;s.render.resolution_x=s.render.resolution_y=256;s.render.resolution_percentage=100
s.render.filepath=str(dest/'Grain.png');s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='Standard'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out/'Wheat.blend'),compress=True)
b.ops.render.render(write_still=True)
