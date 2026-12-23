"""Blender 5.3: run on Marmot08.blend. Bake a 16-frame bounding gait in place."""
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
action = bpy.data.actions.new('Run')
action.use_fake_user = True
rig.animation_data.action = action
scene.frame_start, scene.frame_end = 1, 17
scene.render.fps = 60

def pitch(angle):
    return Quaternion((0,1,0), math.radians(-angle))

def rotate(name, q):
    bone = bones[name]
    rest = bone.bone.matrix_local.to_quaternion()
    bone.rotation_mode = 'QUATERNION'
    bone.rotation_quaternion = rest.inverted() @ q @ rest @ base[name]
    bone.keyframe_insert(data_path='rotation_quaternion', group=name, frame=f+1)

# Solve legs against the animated hips and shoulders in armature space.
def leg(front, side, joint, parent, phase):
    upper, lower, paw = (('UpperArm','Forearm','FrontPaw') if front else ('Thigh','Shin','HindPaw'))
    a,b = bones[upper+side].bone, bones[lower+side].bone
    t = (phase + 8) % 16 - 8
    # Contact velocity matches 3.6 m/s at the scene's 0.67 model scale.
    stride = 3.6 / (.67 * 60)
    if abs(t) <= 1:
        travel = -stride*t
        lift = angle = 0
    else:
        u = (abs(t)-1)/7
        travel = -math.copysign((stride+.026*(1-math.exp(-24*u))) * math.cos(math.pi*u/2), t)
        lift = .075 * math.sin(math.pi*u/2)**.72
        angle = -32 * math.sin(math.pi*u/2) * (1+.38*math.sin(math.pi*t/8))
    # Anchor contact relative to the body center, independent of pitch.
    ankle = Vector((a.head_local.x+travel, joint.y, b.tail_local.z+lift))
    delta = ankle-joint
    axis = delta.normalized()
    pole = Vector((-1 if front else 1,0,0))
    pole = (pole-axis*pole.dot(axis)).normalized()
    assert abs(a.length-b.length)<delta.length<a.length+b.length,(f,upper,side,delta.length,a.length+b.length)
    h = (delta.length_squared+a.length**2-b.length**2)/(2*delta.length)
    elbow = h*axis + math.sqrt(a.length**2-h*h)*pole
    first = (a.tail_local-a.head_local).rotation_difference(elbow)
    second = (b.tail_local-b.head_local).rotation_difference(delta-elbow)
    rotate(upper+side,parent.inverted()@first)
    rotate(lower+side,first.inverted()@second)
    rotate(paw+side,second.inverted()@pitch(angle))

from math import sin, cos, pi
for f in range(17):
    t = 2*pi*f/16
    lean = 8*cos(t)
    q = pitch(lean)
    pelvis = bones['Pelvis']
    center = Vector((.055,0,.18))
    shift = Vector((0,.004*sin(t),-.016+.026*sin(t)**2+.014*max(0,cos(t))**2))
    def moved(p):
        return center+shift+q@(p-center)
    pelvis.location = pelvis.bone.matrix_local.to_quaternion().inverted() @ (moved(pelvis.bone.head_local)-pelvis.bone.head_local)
    pelvis.keyframe_insert(data_path='location',group='Pelvis',frame=f+1)
    rotate('Pelvis',q)
    rotate('Neck',pitch(-.5*lean+2*sin(t)))
    rotate('Head',pitch(-.28*lean-2*sin(t-.5)))
    rotate('Tail.01',pitch(-10-.8*lean+8*sin(t)))
    rotate('Tail.02',pitch(-3+9*sin(t-.8)))
    rotate('Tail.03',pitch(8*sin(t-1.4)))
    for side, delay in [('.L',-.27),('.R',.27)]:
        for front in (True,False):
            joint = bones[('UpperArm' if front else 'Thigh')+side].bone.head_local
            leg(front,side,moved(joint),q,f-(8 if front else 0)+delay)
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.export_scene.fbx(filepath=str(folder/'Marmot08-Run.fbx'),use_selection=True,
    apply_scale_options="FBX_SCALE_ALL",add_leaf_bones=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,
    bake_anim_simplify_factor=0)

if 'preview' in sys.argv:
    mesh = next(ob for ob in scene.objects if ob.type=='MESH')
    for m in mesh.data.materials:
        bs = m.node_tree.nodes.get('Principled BSDF')
        m.node_tree.nodes.active = bs.inputs['Base Color'].links[0].from_node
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
    bpy.ops.object.camera_add(location=(2,-6,1.1))
    camera=scene.camera=bpy.context.object
    camera.rotation_euler=(Vector((0,0,.22))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'
    camera.data.ortho_scale=1.25
    scene.render.resolution_x=640
    scene.render.resolution_y=360
    scene.render.resolution_percentage=100
    for frame in (1,5,9,13):
        scene.frame_set(frame)
        scene.render.filepath=str(folder/f'Run{frame}.png')
        bpy.ops.render.render(write_still=True)
    for curve in action.layers[0].strips[0].channelbags[0].fcurves:
        assert abs(curve.evaluate(1)-curve.evaluate(17)) < 1e-5
        curve.modifiers.new('CYCLES')
    scene.frame_end=96
    scene.render.image_settings.media_type='VIDEO'
    scene.render.image_settings.file_format='FFMPEG'
    scene.render.ffmpeg.format='MPEG4'
    scene.render.ffmpeg.codec='H264'
    scene.render.ffmpeg.constant_rate_factor='HIGH'
    scene.render.filepath=str(folder/'Marmot08-Run.mp4')
    bpy.ops.render.render(animation=True)



