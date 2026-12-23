from pathlib import Path
from math import sin, pi, radians
from mathutils import Quaternion, Vector
import bpy

root = Path(__file__).resolve().parent
X,Y,Z = (1,0,0),(0,1,0),(0,0,1)
def rot(axis, degrees):
    return Quaternion(axis, radians(degrees))

def ease(t):
    t = min(1,max(0,t))
    return t*t*(3-2*t)

def add_smile(objects, num):
    from mathutils.bvhtree import BVHTree
    body = next(ob.data for ob in objects if ob.type=='MESH' and ob.name.startswith('Villager'))
    surface = BVHTree.FromPolygons([v.co for v in body.vertices], [p.vertices[:] for p in body.polygons])
    face = bpy.data.objects['Expressions']
    mesh = face.data
    smile = face.shape_key_add(name='Smile', from_mix=False)
    cx, cz, scale = (0,.713,1) if num==8 else (.001,.658,.79)
    # Fit the mouth and tongue grids to the curved cheek surface.
    for material,cols,rows in [('Mouth',45,17),('Tongue',25,9)]:
        ids = sorted({v for p in mesh.polygons if mesh.materials[p.material_index].name==material for v in p.vertices})
        assert len(ids)==cols*rows
        for i,index in enumerate(ids):
            u = 2*(i%cols)/(cols-1)-1
            t = (i//cols)/(rows-1)
            x = cx + scale*u*(.044 if material=='Mouth' else .024)
            if material=='Mouth':
                top = .004+.009*u*u
                z = top-(1-t)*(.031*(1-u*u)**.83+.001)
                depth = .0035
            else:
                z = -.025+.009*u*u+.010*t*(1-u*u)**.65
                depth = .005
            z = cz+scale*z
            point = surface.ray_cast((x,-1,z),(0,1,0))[0]
            smile.data[index].co = (x,point.y-depth,z)

def build(num, label):
    src, = (root.parent/'Villagers-Animated').glob(f'{num:02}-*/*.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src))
    s = bpy.context.scene
    rig = s.objects['VillagerRig']
    bones = rig.pose.bones
    for scene in list(bpy.data.scenes):
        if scene != s:
            bpy.data.scenes.remove(scene)
    s.timeline_markers.clear()
    s.frame_set(145)
    objects = [rig] + [ob for ob in s.objects if ob.type=='MESH']
    for ob in objects:
        ob.animation_data_clear()
        if ob.type=='MESH' and ob.data.shape_keys:
            ob.data.shape_keys.animation_data_clear()
    add_smile(objects,num)
    s.frame_start, s.frame_end = 1,73
    s.name = label
    s.render.fps = 24
    s.timeline_markers.new(label,frame=1)
    rest = {b.name:b.bone.matrix_local.to_quaternion() for b in bones}
    idle = {n:r@bones[n].rotation_quaternion@r.inverted() for n,r in rest.items()}
    origin = rest['Hips']@bones['Hips'].location
    print(label,origin,[(b.name,tuple(round(a,3) for a in b.head)) for b in rig.data.bones if b.name.endswith('.R')])
    def pose(name,q):
        b = bones[name]
        r = rest[name]
        b.rotation_mode = 'QUATERNION'
        b.rotation_quaternion = r.inverted()@q@r
        b.keyframe_insert(data_path='rotation_quaternion',frame=j+1,group=name)
    for j in range(73):
        def ramp(a,b): return ease((j-a)/(b-a))
        look = ramp(0,9)-ramp(55,72)
        bounce = sin(pi*j/72)**2
        lean, tilt = 0,0
        if num==8:
            up = ramp(6,20)-ramp(49,65)
            wave = sin((j-20)*pi/6)*up
            tilt = -5*up
            pose('UpperArm.R',idle['UpperArm.R'].slerp(rot(X,-24)@rot(Y,38),up))
            arm = bones['Forearm.R'].bone
            direction = (arm.tail_local-arm.head_local).normalized()
            target = Vector((-.38+.45*wave,-.62,1)).normalized()
            bent = direction.rotation_difference((rot(X,-24)@rot(Y,38)).inverted()@target)
            pose('Forearm.R',idle['Forearm.R'].slerp(bent,up))
            pose('Hand.R',rot(Y,19*wave)@idle['Hand.R'])
        else:
            # Two ballistic hops with a shared compression between landings.
            lift = squat = reach = 0
            for start, duration, depth in [(16,8,.048),(36,7,.039)]:
                t = (j-start)/duration
                if 0<=t<=1:
                    lift = 4*t*(1-t)*9.81*(duration/24)**2/8
                squat += depth*(ramp(start-9,start-4)-ramp(start-4,start))
                squat += depth*.86*(ramp(start+duration,start+duration+3)-ramp(start+duration+3,start+duration+11))
                reach += ramp(start-4,start+2)-ramp(start+duration-1,start+duration+6)
            lean = 210*squat-4*reach
            hips = bones['Hips']
            hips.location = rest['Hips'].inverted()@(origin+Vector((0,0,lift-squat)))
            hips.keyframe_insert(data_path='location',frame=j+1)
            for d,k in [(1,'.L'),(-1,'.R')]:
                # Solve the knee from the original planted ankle.
                a,b = bones['Thigh'+k].bone,bones['Shin'+k].bone
                u = idle[a.name]
                v = u@idle[b.name]
                delta = u@(a.tail_local-a.head_local)+v@(b.tail_local-b.head_local)+Vector((0,0,squat))
                line = delta.normalized()
                pole = u@(a.tail_local-a.head_local)
                pole = (pole-line*pole.dot(line)).normalized()
                h = (delta.length_squared+a.length**2-b.length**2)/(2*delta.length)
                knee = line*h+pole*(a.length**2-h*h)**.5
                thigh = (a.tail_local-a.head_local).rotation_difference(knee)
                shin = (b.tail_local-b.head_local).rotation_difference(delta-knee)
                pose(a.name,thigh)
                pose(b.name,thigh.inverted()@shin)
                pose('Foot'+k,shin.inverted()@v@idle['Foot'+k])
                pose('UpperArm'+k,rot(X,330*squat-22*reach)@rot(Y,-d*69*reach)@idle['UpperArm'+k])
                pose('Forearm'+k,rot(X,-24*reach)@idle['Forearm'+k])
        pose('Spine',rot(Y,tilt)@rot(X,lean-3*bounce)@idle['Spine'])
        pose('Head',rot(X,12*look-lean*.65)@rot(Y,tilt*.6)@idle['Head'])
        face = s.objects['Expressions'].data.shape_keys.key_blocks
        for key,value in [('Blink',ramp(6,8)-ramp(8,10)+ramp(55,57)-ramp(57,59)),
                          ('Surprised',.32*(ramp(0,4)-ramp(4,8))),
                          ('Smile',ramp(8,15)-ramp(60,72))]:
            face[key].value=value
            face[key].keyframe_insert(data_path='value',frame=j+1)
    rig.animation_data.action.name=label
    s.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(label+'.blend')))
    bpy.ops.export_scene.fbx(filepath=str(root/(label+'.fbx')),use_selection=True,add_leaf_bones=False,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,path_mode='COPY',embed_textures=True,use_mesh_modifiers=False)
    bpy.ops.export_scene.gltf(filepath=str(root/(label+'.glb')),use_selection=True,export_animation_mode='SCENE',export_frame_range=True,export_morph_normal=False)

    # Play the expression and skeleton together in single-clip viewers.
    import json, struct
    path = root/(label+'.glb')
    raw = path.read_bytes()
    end = 20 + struct.unpack_from('<I',raw,12)[0]
    doc = json.loads(raw[20:end])
    clip = dict(name=label,channels=[],samplers=[])
    for track in doc['animations']:
        for channel in track['channels']:
            channel['sampler'] += len(clip['samplers'])
            clip['channels'].append(channel)
        clip['samplers'].extend(track['samplers'])
    doc['animations'] = [clip]
    chunk = json.dumps(doc,separators=(',',':')).encode()
    chunk += b' '*(-len(chunk)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,20+len(chunk)+len(raw)-end,len(chunk),b'JSON')+chunk+raw[end:])

build(8,'CarrotBoy_Wave')
build(9,'MarmotGirl_Hop')
