from pathlib import Path
import bpy
for path in sorted(Path(__file__).parent.glob('*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=bpy.context.scene
    bones=scene.objects['VillagerRig'].pose.bones
    scene.frame_set(1)
    start={b.name:b.matrix.copy() for b in bones}
    heights=[]
    for j in range(73):
        scene.frame_set(j+1)
        for n in ('Foot.L','Foot.R'):
            shift=bones[n].head-start[n].translation
            assert shift.xy.length < .0001,(j,n,shift)
            if not (16<j<24 or 36<j<43):
                assert abs(shift.z)<.0001,(j,n,shift)
        heights.append(shift.z)
    print(path.name,max(heights),max(heights[36:]))
    for b in bones:
        assert (b.tail-start[b.name]@b.vector.__class__((0,b.length,0))).length<.0001,b.name
for ext in ('fbx','glb'):
    for path in Path(__file__).parent.glob('*.'+ext):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext=='fbx':
            bpy.ops.import_scene.fbx(filepath=str(path),anim_offset=0)
        else:
            bpy.ops.import_scene.gltf(filepath=str(path))
        smile=next(o.data.shape_keys.key_blocks['Smile'] for o in bpy.context.scene.objects if o.type=='MESH' and o.data.shape_keys and 'Smile' in o.data.shape_keys.key_blocks)
        for frame,target in [(1,0),(21,1),(50,1),(73,0)]:
            bpy.context.scene.frame_set(frame)
            assert abs(smile.value-target)<.01,(path,frame,smile.value)
        print('Verified',path.name)
