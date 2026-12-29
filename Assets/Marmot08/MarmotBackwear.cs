using UnityEngine;

// Follow the skinned back without baking the full 12k-vertex mesh every frame.
internal sealed class MarmotBackwear : MarmotAccessory
{
    internal const int Count = 10;
    readonly SkinnedMeshRenderer skin;
    readonly Transform pelvis, chest;
    readonly Matrix4x4 pelvisBind, spineBind, chestBind;
    readonly int rounded, down, up;
    float motion, flight, turns;

    public MarmotBackwear(SkinnedMeshRenderer body) : base(body, Count, "Headwear/Backs", "Spine")
    {
        if (!anchor || !body.sharedMesh) return;
        skin = body;
        var bones = body.bones;
        var mesh = body.sharedMesh;
        var binds = mesh.bindposes;
        for (int i = 0; i < bones.Length && i < binds.Length; i++)
        {
            if (!bones[i]) continue;
            if (bones[i] == anchor) spineBind = binds[i];
            else if (bones[i].name == "Pelvis") { pelvis = bones[i]; pelvisBind = binds[i]; }
            else if (bones[i].name == "Chest") { chest = bones[i]; chestBind = binds[i]; }
        }
        rounded = mesh.GetBlendShapeIndex("Rounded");
        down = mesh.GetBlendShapeIndex("Down");
        up = mesh.GetBlendShapeIndex("Up");
    }

    float Shape(int i) => i < 0 ? 0 : skin.GetBlendShapeWeight(i) * .01f;

    public override void Fit(float weight)
    {
        if (Selected == 0 || !pelvis || !chest) return;
        var worldToSpine = anchor.worldToLocalMatrix;
        var rear = worldToSpine * pelvis.localToWorldMatrix * pelvisBind;
        var front = worldToSpine * chest.localToWorldMatrix * chestBind;
        float low = Shape(rounded), entering = Shape(down), leaving = Shape(up);

        // Marmot08-Sploot vertices 782, 2781 and 2787, projected onto the midline.
        // Millimetres in the imported mesh's rest frame, including its mirrored X axis.
        Vector3 Surface(float x, float z, float dx, float dz, float fat, float correction,
                        float pelvisInfluence, float chestInfluence)
        {
            var v = new Vector3(x + dx * low + fat * weight, 0,
                z + dz * low + 162 * weight + correction * (entering - 1.107f * leaving)) * .001f;
            return rear.MultiplyPoint3x4(v) * pelvisInfluence +
                   spineBind.MultiplyPoint3x4(v) * (1 - pelvisInfluence - chestInfluence) +
                   front.MultiplyPoint3x4(v) * chestInfluence;
        }

        var tail = Surface(105.58f, 384.12f, -1.17f, -148.85f, 34.99f, 10.22f, .73f, 0);
        var center = Surface(13.61f, 388.28f, 1.14f, -136.64f, 10.15f, 5.97f, .243f, .029f);
        var neck = Surface(-76.01f, 376.10f, 12.02f, -123.14f, -14.04f, .25f, .042f, .247f);
        var along = neck - tail;
        // Follow the upper back as the marmot stands, keeping long props clear of the tail.
        float upright = Mathf.InverseLerp(.35f, .98f, anchor.TransformDirection(along.normalized).y);
        var shoulders = Surface(-106, 373, -9, -122, -22, 0, 0, .47f);
        center = Vector3.Lerp(center, shoulders, upright);
        var normal = Vector3.Cross(spineBind.MultiplyVector(Vector3.up), along).normalized;
        if (normal == Vector3.zero) return;
        socket.SetLocalPositionAndRotation(center - .005f * normal, Quaternion.LookRotation(normal, along));
    }

    protected override void ResetMotion() => motion = flight = turns = 0;

    public void Animate(float time, float dt, float speed, bool jumping, float weight)
    {
        if (Selected == 0) return;
        Fit(weight);
        motion = Mathf.MoveTowards(motion, speed, 6 * dt);
        flight = Mathf.MoveTowards(flight, jumping ? 1 : 0, 8 * dt);
        float sway = motion * Mathf.Sin(time * 12);
        float bounce = motion * Mathf.Sin(time * 24);
        switch (Selected)
        {
            case 1:
            case 2:
            case 6:
                Pose(0, Vector3.zero, new Vector3(1.5f * bounce, 2 * sway, 0), 3 * bounce);
                break;
            case 3:
                float flap = 3 * Mathf.Sin(time * 3) + 7 * sway + flight * (12 + 26 * Mathf.Sin(time * 24));
                Pose(0, new Vector3(-39, 0, 15), new Vector3(0, flap, 0));
                Pose(1, new Vector3(39, 0, 15), new Vector3(0, -flap, 0));
                break;
            case 5:
                Pose(0, Vector3.zero, new Vector3(3 * bounce, 5 * sway, 0), 0, 1 + .06f * bounce);
                break;
            case 8:
                Pose(1, new Vector3(0, -104, 82), new Vector3(-18 * flight + 12 * bounce, 0, 0));
                break;
            case 9:
                turns = Mathf.Repeat(turns + dt * (30 + motion * 285), 360);
                Pose(1, Vector3.zero, new Vector3(0, 0, turns));
                break;
            case 10:
                Pose(1, new Vector3(0, 0, 48), new Vector3(5 * bounce, 8 * sway, 13 * Mathf.Sin(time * 2)),
                    4 * Mathf.Sin(time * 4) + 8 * flight);
                break;
        }
    }
}
