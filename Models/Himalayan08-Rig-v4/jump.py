"""Blender 5.3: run on Marmot08.blend. Only the preview includes world travel."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Quaternion, Vector

folder = Path(__file__).resolve().parent
scene = bpy.context.scene
rig = scene.objects['MarmotRig']
bones = rig.pose.bones
rig.animation_data.action = bpy.data.actions['Idle']
scene.frame_set(1)
base = {b.name:b.matrix_basis.to_quaternion() for b in bones}
action = bpy.data.actions.new('Jump')
action.use_fake_user = True
rig.animation_data.action = action
scene.frame_start, scene.frame_end = 1, 27
scene.render.fps = 30

def pitch(angle):
    return Quaternion((0,1,0), math.radians(-angle))

def rotate(name, q):
    bone = bones[name]
    rest = bone.bone.matrix_local.to_quaternion()
    bone.rotation_mode = 'QUATERNION'
    bone.rotation_quaternion = rest.inverted() @ q @ rest @ base[name]
    bone.keyframe_insert(data_path='rotation_quaternion', group=name, frame=f+1)

def curve(*values):
    for i,(a,b) in enumerate(zip(timing,timing[1:])):
        if f <= b:
            t = (f-a)/(b-a)
            return values[i]+(values[i+1]-values[i])*t*t*(3-2*t)

# Direct each wrist/ankle from its shoulder/hip, keeping the elbow or knee
# on the correct side. Foot targets stay fixed throughout the landing.
def limb(names, side, parent, pivot, offset, foot_angle):
    upper, lower, paw = [name+side for name in names]
    u,v = bones[upper].bone, bones[lower].bone
    delta = v.tail_local + offset - pivot
    assert abs(u.length-v.length) < delta.length < u.length+v.length, (f,upper,delta.length)
    axis = delta.normalized()
    pole = u.tail_local-u.head_local
    pole = (pole-axis*pole.dot(axis)).normalized()
    h = (delta.length_squared+u.length**2-v.length**2)/(2*delta.length)
    elbow = h*axis + math.sqrt(u.length**2-h*h)*pole
    first = (u.tail_local-u.head_local).rotation_difference(elbow)
    second = (v.tail_local-v.head_local).rotation_difference(delta-elbow)
    rotate(upper,parent.inverted()@first)
    rotate(lower,first.inverted()@second)
    rotate(paw,second.inverted()@pitch(foot_angle))

timing = [0, 3, 6, 9, 12, 16, 18, 20, 23, 26]
for f in range(27):
    q = pitch(curve(0, 14, 11, 3, -5, -8, 0, 0, 0, 0))
    center = Vector((.045,0,.18))
    shift = Vector((0,0,curve(0,0,0,0,0,0,0,-.034,-.009,0)))
    def moved(point):
        return center+shift+q@(point-center)
    pelvis = bones['Pelvis']
    pelvis.location = pelvis.bone.matrix_local.to_quaternion().inverted() @ (moved(pelvis.bone.head_local)-pelvis.bone.head_local)
    pelvis.keyframe_insert(data_path='location',frame=f+1,group='Pelvis')
    rotate('Pelvis',q)
    rotate('Neck',pitch(curve(0,3,2,-2,-4,2,1,-4,1,0)))
    rotate('Head',pitch(curve(0,2,0,-4,-4,0,0,-2,1,0)))
    rotate('Tail.01',pitch(curve(0,1,-4,-10,-12,-8,-6,-10,1,0)))
    rotate('Tail.02',pitch(curve(0,7,9,-2,-7,-9,-5,-2,2,0)))
    rotate('Tail.03',pitch(curve(0,3,8,6,-3,-7,-4,0,1,0)))
    for side in ('.L','.R'):
        for front in (True,False):
            if front:
                names = ('UpperArm','Forearm','FrontPaw')
                dx = curve(0,.014,.002,-.022,-.008,.034,0,0,0,0)
                dz = curve(0,.021,.044,.057,.038,.008,0,0,0,0)
                angle = curve(0,-16,-37,-47,-29,-5,0,0,0,0)
            else:
                names = ('Thigh','Shin','HindPaw')
                dx = curve(0,-.043,-.012,.043,.054,.032,0,0,0,0)
                dz = curve(0,-.009,.026,.054,.049,.01,0,0,0,0)
                angle = curve(0,-28,-36,-20,-12,-10,0,0,0,0)
            joint = bones[names[0]+side].bone.head_local
            limb(names,side,q,moved(joint),moved(bones[names[1]+side].bone.tail_local)
                 -bones[names[1]+side].bone.tail_local-shift+Vector((dx,0,dz)),angle)

scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=str(folder/'Marmot08-Jump.fbx'),use_selection=True,
    apply_scale_options="FBX_SCALE_ALL",add_leaf_bones=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,
    bake_anim_simplify_factor=0)

if 'preview' in sys.argv:
    mesh = next(ob for ob in scene.objects if ob.type=='MESH')
    for m in mesh.data.materials:
        bs = m.node_tree.nodes.get('Principled BSDF')
        m.node_tree.nodes.active = bs.inputs['Base Color'].links[0].from_node
    for i in range(27):
        t = min(1,i/18)
        rig.location.z = .7/.67*4*t*(1-t)
        rig.keyframe_insert(data_path='location',frame=i+1)
    scene.render.engine='BLENDER_WORKBENCH'
    scene.display.shading.light='STUDIO'
    scene.display.shading.color_type='TEXTURE'
    scene.display.shading.show_specular_highlight=False
    scene.display.shading.show_shadows=True
    scene.view_settings.exposure=.55
    scene.display.render_aa='5'
    scene.world=bpy.data.worlds.new('World')
    scene.world.color=(.12,.16,.2)
    bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-.002))
    bpy.ops.object.camera_add(location=(2,-6,1.7))
    camera=scene.camera=bpy.context.object
    camera.rotation_euler=(Vector((0,0,.75))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'
    camera.data.ortho_scale=1.92
    scene.render.resolution_x=640
    scene.render.resolution_y=720
    scene.render.resolution_percentage=100
    for frame in [4,10,17,21]:
        scene.frame_set(frame)
        scene.render.filepath=str(folder/f'Jump{frame}.png')
        bpy.ops.render.render(write_still=True)
    scene.frame_start=-8
    scene.frame_end=36
    scene.render.image_settings.media_type='VIDEO'
    scene.render.image_settings.file_format='FFMPEG'
    scene.render.ffmpeg.format='MPEG4'
    scene.render.ffmpeg.codec='H264'
    scene.render.ffmpeg.constant_rate_factor='HIGH'
    scene.render.filepath=str(folder/'Marmot08-Jump.mp4')
    bpy.ops.render.render(animation=True)

