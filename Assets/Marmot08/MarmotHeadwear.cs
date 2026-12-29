using UnityEngine;

// Mesh parts share a common coordinate frame. A single socket follows weight changes.
internal abstract class MarmotAccessory
{
    readonly int count;
    const int MaxParts = 4;
    readonly string resource;
    readonly Mesh[,] models;
    readonly MeshFilter[] parts = new MeshFilter[MaxParts];
    protected readonly Transform anchor;
    protected Transform socket;
    Material palette;
    public int Selected { get; private set; }

    protected MarmotAccessory(SkinnedMeshRenderer body, int count, string resource, string boneName = "Head")
    {
        this.count = count;
        this.resource = resource;
        models = new Mesh[count + 1, MaxParts];
        if (!body) return;
        foreach (var bone in body.bones)
            if (bone && bone.name == boneName) { anchor = bone; break; }
        if (!anchor) return;
        // A peer may be cloned from a dressed player.
        socket = anchor.Find(GetType().Name);
        if (!socket) return;
        socket.gameObject.SetActive(false);
        for (int i = 0; i < socket.childCount; i++)
            parts[i] = socket.GetChild(i).GetComponent<MeshFilter>();
    }

    void Load()
    {
        palette = Resources.Load<Material>("Headwear/Palette");
        foreach (var mesh in Resources.LoadAll<Mesh>(resource))
        {
            var fields = mesh.name.Split('_');
            if (fields.Length == 3 && int.TryParse(fields[0], out int id) && id > 0 && id <= count &&
                int.TryParse(fields[1], out int index) && (uint)index < MaxParts)
                models[id, index] = mesh;
        }
    }

    public void Cycle(bool reverse, float weight)
    {
        Equip((Selected + (reverse ? count : 1)) % (count + 1), weight);
    }

    public void Equip(int id, float weight)
    {
        if (!anchor || id == Selected || id < 0 || id > count) return;
        if (id == 0)
        {
            socket.gameObject.SetActive(false);
            Selected = 0;
            return;
        }
        if (!palette) Load();
        if (!models[id, 0] || !palette)
        {
            Debug.LogError($"Missing {resource} mesh {id} or palette.");
            return;
        }
        if (!socket)
        {
            socket = new GameObject(GetType().Name).transform;
            socket.SetParent(anchor, false);
        }
        for (int i = 0; i < MaxParts; i++)
        {
            var mesh = models[id, i];
            if (!mesh)
            {
                if (parts[i]) parts[i].gameObject.SetActive(false);
                continue;
            }
            if (!parts[i])
            {
                var obj = new GameObject { layer = anchor.gameObject.layer };
                obj.transform.SetParent(socket, false);
                parts[i] = obj.AddComponent<MeshFilter>();
                obj.AddComponent<MeshRenderer>().sharedMaterial = palette;
            }
            var part = parts[i];
            part.name = mesh.name;
            part.sharedMesh = mesh;
            part.transform.SetLocalPositionAndRotation(Vector3.zero, Quaternion.identity);
            part.transform.localScale = Vector3.one;
            part.gameObject.SetActive(true);
        }
        Selected = id;
        ResetMotion();
        Fit(weight);
        socket.gameObject.SetActive(true);
    }

    public abstract void Fit(float weight);
    protected virtual void ResetMotion() {}

    protected void Pose(int index, Vector3 pivot, Vector3 angles, float lift = 0, float stretch = 1, int parent = -1)
    {
        var t = parts[index].transform;
        var rotation = Quaternion.Euler(angles);
        var scale = new Vector3(1, 1, stretch);
        var offset = (pivot - rotation * Vector3.Scale(pivot, scale) + Vector3.forward * lift) * .001f;
        if (parent >= 0)
        {
            var p = parts[parent].transform;
            offset = p.localPosition + p.localRotation * offset;
            rotation = p.localRotation * rotation;
        }
        t.SetLocalPositionAndRotation(offset, rotation);
        t.localScale = scale;
    }

}

internal sealed class MarmotHeadwear : MarmotAccessory
{
    internal const int Count = 9;
    float gait, flight, landing, delayedBite;
    bool jumping;

    public MarmotHeadwear(SkinnedMeshRenderer body) : base(body, Count, "Headwear/Hats") {}

    protected override void ResetMotion()
    {
        gait = flight = delayedBite = 0;
        landing = .45f;
        jumping = false;
    }

    public override void Fit(float weight)
    {
        if (Selected != 0) socket.localPosition = new Vector3(.002f, .04f, .064f) * weight;
    }

    // In the imported Head frame X is lateral, Y points to the nose and Z points up.
    // Pivots and displacements below use millimetres, as in Models/Headwear/build.py.
    public void Animate(float time, float dt, float speed, bool airborne, float bite)
    {
        if (Selected == 0 || dt <= 0) return;
        gait = Mathf.MoveTowards(gait, speed, 6 * dt);
        flight = Mathf.MoveTowards(flight, airborne ? 1 : 0, 9 * dt);
        landing = jumping && !airborne ? 0 : Mathf.Min(.45f, landing + dt);
        jumping = airborne;
        float rebound = Mathf.Sin(landing * 28) * Mathf.Exp(-landing * 8);
        if (landing >= .45f) rebound = 0;
        float step = Mathf.Sin(time * 12) * gait;
        float bob = Mathf.Sin(time * 24) * gait;
        float bounce = rebound + .4f * flight;
        var seat = new Vector3(4, 3, 150);
        switch (Selected)
        {
            case 1: // Cap settles brim first.
                Pose(0, seat, new Vector3(-5 * bounce, 0, 0), 5 * bounce);
                break;
            case 2: // Pompom
                Pose(1, new Vector3(6, 5, 230), new Vector3(16 * bob + 28 * bounce, 23 * step, 0),
                    4 * bob + 6 * bounce);
                break;
            case 3: // Daisy on the band
                Pose(1, new Vector3(58, 96, 160), new Vector3(9 * bob, 19 * step + 30 * bounce, 0));
                break;
            case 4:
                Pose(0, seat, new Vector3(0, 7 * step - 13 * rebound, 5 * bob), 14 * bounce);
                break;
            case 5: // Elastic mushroom cap
                Pose(0, seat, new Vector3(0, 3 * step, 0), 0, 1 + .05f * bob - .17f * rebound + .06f * flight);
                break;
            case 6:
                Pose(0, seat, new Vector3(4 * rebound, -7 * bounce, 0), 16 * bounce);
                break;
            case 7:
                Pose(1, new Vector3(6, 5, 216), new Vector3(22 * step + 32 * bounce, 8 * bob, 0));
                break;
            case 8:
                float flap = flight * (50 + 39 * Mathf.Sin(time * 34));
                Pose(1, new Vector3(19, -45, 238), new Vector3(-flap, 0, 0));
                Pose(2, new Vector3(19, 55, 238), new Vector3(flap, 0, 0));
                float idle = Mathf.Repeat(time, 5.4f);
                float peck = (Pulse(idle - 2) + Pulse(idle - 2.37f)) * (1 - gait) * (1 - flight);
                Pose(3, new Vector3(-37, 10, 226), new Vector3(0, -78 * peck + 6 * bob, 0), -38 * peck);
                break;
            case 9:
                delayedBite = Mathf.Lerp(delayedBite, bite, 1 - Mathf.Exp(-12 * dt));
                Pose(0, seat, new Vector3(3 * bob, 4 * step, 0), 6 * bounce);
                Pose(1, new Vector3(4, 103, 179), new Vector3(-18 * bite, 0, 0), -6 * bite, parent: 0);
                Pose(2, new Vector3(7, 6, 256), new Vector3(-5 * bob, 6 * step + 8 * rebound, 0),
                    8 * bounce, parent: 0);
                Pose(3, new Vector3(8, 59, 272), new Vector3(-22 * delayedBite, 0, 0),
                    -4 * delayedBite, parent: 2);
                break;
        }
    }

    static float Pulse(float t) => Mathf.SmoothStep(1, 0, Mathf.Abs(t) / .16f);
}

internal sealed class MarmotFacewear : MarmotAccessory
{
    internal const int Count = 9;
    const int Brows = 6, Moustache = 7, Clown = 8;

    public MarmotFacewear(SkinnedMeshRenderer body) : base(body, Count, "Headwear/Faces") {}

    public override void Fit(float weight)
    {
        if (Selected == 0) return;
        // The cheek stars spread farther out than the eye sockets on the Obese shape.
        float width = Selected == Clown ? .23f : .10f;
        float rise = Selected == Moustache || Selected == Clown ? .056f : .064f;
        socket.localPosition = new Vector3(.002f, .04f, rise) * weight;
        socket.localScale = new Vector3(1 + width * weight, 1, 1);
    }

    public void Animate(float time, float bite)
    {
        if (Selected == Brows)
        {
            float raise = Mathf.Max(0, 1 - Mathf.Abs(Mathf.Repeat(time, 4) - 2) * 5);
            Pose(0, Vector3.zero, Vector3.zero, 9 * raise + 4 * bite);
        }
        else if (Selected == Moustache)
            Pose(0, new Vector3(0, 184, -27), new Vector3(0, 4 * bite, 0), 6 * bite);
        else if (Selected == Clown)
            Pose(0, new Vector3(0, 188, 12), Vector3.zero, 2 * bite, 1 - .09f * bite);
    }
}
