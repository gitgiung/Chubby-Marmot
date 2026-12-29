# Render each item from the player's usual rear three-quarter view.
def placed(rig,weight=0,rounded=0):
    transforms=[rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted() for n in ['Pelvis','Spine','Chest']]
    def surface(x,z,dx,dz,fat,p,c):
        v=V((x+dx*rounded+fat*weight,0,z+dz*rounded+162*weight))*.001
        return sum(((mat@v)*k for mat,k in zip(transforms,(p,1-p-c,c))),V())
    rear=surface(-105.58,384.12,1.17,-148.85,-34.99,.73,0)
    center=surface(-13.61,388.28,-1.14,-136.64,-10.15,.243,.029)
    front=surface(76.01,376.1,-12.02,-123.14,14.04,.042,.247)
    forward=(front-rear).normalized()
    upright=max(0,min(1,(forward.z-.35)/.63))
    center=center.lerp(surface(106,373,9,-122,22,0,.47),upright)
    up=forward.cross(transforms[1].to_3x3()@V((0,1,0))).normalized()
    return Matrix.Translation(center-up*.005)@Matrix((forward,up.cross(forward),up)).transposed().to_4x4()@Matrix.Translation(-origin)

def sheet(weight=0,rounded=0,filename='Preview.png'):
    b.context.view_layer.update()
    base=b.data.meshes.new_from_object(body.evaluated_get(b.context.evaluated_depsgraph_get()))
    body.hide_render=True
    for o in list(s.objects):o.hide_render=True
    def layout(i):
        return Matrix.Translation((0,(2-i%5)*1.02,(.5-i//5)*1.39))@Matrix.Rotation(.52,4,'Z')
    for i in range(10):
        model=b.data.objects.new('Preview',base);s.collection.objects.link(model)
        model.matrix_world=layout(i)
    fit=placed(rig,weight,rounded)
    for hat in hats:
        hat.hide_render=False;hat.hide_set(False);hat.parent=None
        hat.matrix_world=layout(int(hat.name[7:9])-1)@fit
    s.world=b.data.worlds.new('Studio');s.world.color=(.6,.61,.65)
    for loc,power,size in [((-2,-2,4),355,4),((-3,3,2),250,3),((2,1,3),260,3)]:
        b.ops.object.light_add(type='AREA',location=loc)
        l=b.context.object;l.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler();l.data.energy=power;l.data.size=size
    b.ops.object.camera_add(location=(-4,0,4.58))
    cam=s.camera=b.context.object
    cam.rotation_euler=V((4,0,-4.5)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=5.1
    s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.max_bounces=2;s.cycles.use_denoising=True
    s.render.resolution_x=2050;s.render.resolution_y=965;s.render.resolution_percentage=100
    s.render.filepath=str(out/filename);s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG'
    s.view_settings.exposure=0
    b.ops.render.render(write_still=True)
if __name__=="__main__":sheet()
