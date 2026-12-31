using System;
using System.Collections.Generic;
using Unity.Collections;
using Unity.Netcode;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using UnityEngine.Rendering;

// Draws a whole wheat field from one object: every patch is a GPU instance of a few shared meshes,
// so thousands of stalks cost no scene objects. The ground under the wheat is this object's own mesh.
// A headbutt (MarmotHeadbutt) mows a circle where the marmot hit, a belly slam (MarmotSlam) a wider one all around where it lands: a patch it touches gets its own meshes without those stems, and they fly off as straw.
// The second UV of the wheat meshes says where the stem of each vertex stands (wheat_patch.py), so whole stems go and nothing is sliced.
// Stubble and a few fallen straws stay on the soil where they stood.
// shortcut: every half mown patch costs a draw call and about 1 MB; pack them together if whole fields get mown bit by bit.
// shortcut: mown wheat does not grow back and is not saved; add that when the game decides what mowing is for.
[ExecuteAlways, DisallowMultipleComponent]
public sealed partial class WheatField : MonoBehaviour
{
    [Serializable]
    struct Kind
    {
        [Tooltip("detailed, simple, far")] public Mesh[] lods;
        [Tooltip("x, z (local, m), turn (deg), height scale")] public Vector4[] patches;
    }

    const int Batch = 500; // a URP instancing buffer holds 511 with both matrices
    const float ShadowMargin = 3f; // patches just outside the view still throw shadows into it
    const string Message = "Wheat.Cut.2"; // .2: the radius goes along
    const float CutRadius = .45f; // the marmot is .53 m wide, plus what its shoulders push aside
    public const float SlamRadius = .8f; // a little past the .6 m a slam reaches walls, so the crater shows around the whole belly
    const int StrawPerStem = 3;

    [SerializeField] Kind[] kinds = {};
    [Tooltip("must have GPU instancing on")]
    [SerializeField] Material material;
    [Tooltip("distance where the simple and the far mesh take over (m, 60 degree camera, LOD bias 2)")]
    [SerializeField] Vector2 lodDistance = new Vector2(6, 18);

    [AutoStaticsCleanup] static List<Vector4> cuts = new(); // x, y, z, radius: for whoever joins later
    [AutoStaticsCleanup] static NetworkManager network;

    sealed class Mown { public Matrix4x4 at; public Mesh[] lods; } // detailed, simple

    readonly List<Mown> mown = new();
    readonly List<(Matrix4x4[] stubble, Matrix4x4[] straws)> litter = new(); // one entry per patch and cut
    Mesh strawMesh, stubbleMesh;
    readonly Plane[] planes = new Plane[6];
    List<Matrix4x4>[] all;
    Matrix4x4[][] visible; // one buffer per LOD
    Bounds bounds;
    ParticleSystem straw;

    void OnEnable()
    {
        all = new List<Matrix4x4>[kinds.Length];
        int most = 0;
        bounds = new Bounds(transform.position, Vector3.zero);
        for (int k = 0; k < kinds.Length; k++)
        {
            all[k] = new List<Matrix4x4>(Array.ConvertAll(kinds[k].patches, p => transform.localToWorldMatrix *
                Matrix4x4.TRS(new Vector3(p.x, 0, p.y), Quaternion.Euler(0, p.z, 0), new Vector3(1, p.w, 1))));
            foreach (var m in all[k]) bounds.Encapsulate(new Bounds(m.GetPosition(), Vector3.one * 4));
            most = Mathf.Max(most, all[k].Count);
        }
        visible = new[] { new Matrix4x4[most], new Matrix4x4[most], new Matrix4x4[most] };
        // cells of FoodPalette.png
        Vector2 stalk = new(.9375f, .5625f), ear = new(.8125f, .5625f);
        strawMesh = Quads("WheatStraw",
            (stalk, new Vector3[] { new(-.01f, -.14f), new(-.01f, .06f), new(.01f, .06f), new(.01f, -.14f) }),
            (ear, new Vector3[] { new(0, .05f), new(-.022f, .11f), new(0, .18f), new(.022f, .11f) }));
        stubbleMesh = Quads("WheatStubble",
            (stalk, new Vector3[] { new(-.011f, -.03f, -.006f), new(-.011f, .07f, -.006f), new(.011f, .06f, -.006f), new(.011f, -.03f, -.006f) }),
            (stalk, new Vector3[] { new(.011f, -.03f, -.006f), new(.011f, .06f, -.006f), new(0, .065f, .012f), new(0, -.03f, .012f) }),
            (stalk, new Vector3[] { new(0, -.03f, .012f), new(0, .065f, .012f), new(-.011f, .07f, -.006f), new(-.011f, -.03f, -.006f) }));
        stubbleMesh.normals = Array.ConvertAll(stubbleMesh.normals, _ => Vector3.up); // lit like the soil around it
        RenderPipelineManager.beginCameraRendering += Draw;
    }

    void OnDisable()
    {
        RenderPipelineManager.beginCameraRendering -= Draw;
        foreach (var patch in mown) Clear(patch);
        mown.Clear();
        litter.Clear();
        CoreUtils.Destroy(strawMesh);
        CoreUtils.Destroy(stubbleMesh);
        if (straw) CoreUtils.Destroy(straw.gameObject);
    }

    void Update()
    {
        var manager = NetworkManager.Singleton;
        if (!Application.isPlaying || manager == network || !manager || !manager.IsListening) return;
        network = manager;
        manager.CustomMessagingManager.RegisterNamedMessageHandler(Message, Receive);
        if (manager.IsServer) manager.OnClientConnectedCallback += client =>
        {
            foreach (Vector4 cut in cuts) Send(cut, Vector3.zero, cut.w, client);
        };
    }

    // Mows the wheat around a point, here and on the other player's screen. The straw flies off along the direction.
    public static void Headbutt(Vector3 at, Vector3 direction) => Mow(at, direction, CutRadius);

    // Mows a wide circle around where a slam landed; the straw flies off outwards.
    public static void Slam(Vector3 at) => Mow(at, Vector3.up, SlamRadius);

    static void Mow(Vector3 at, Vector3 direction, float radius)
    {
        if (!CutAll(at, direction, radius)) return;
        var manager = NetworkManager.Singleton;
        if (!manager || !manager.IsListening) return;
        // shortcut: the host does not pass a guest's cut on to other guests, a pair has only one; relay when there are more players.
        if (!manager.IsServer) Send(at, direction, radius, NetworkManager.ServerClientId);
        else foreach (ulong client in manager.ConnectedClientsIds)
            if (client != NetworkManager.ServerClientId) Send(at, direction, radius, client);
    }

    static bool CutAll(Vector3 at, Vector3 direction, float radius)
    {
        bool any = false;
        foreach (var field in FindObjectsByType<WheatField>()) any |= field.Cut(at, direction, radius);
        if (any) cuts.Add(new Vector4(at.x, at.y, at.z, radius));
        return any;
    }

    static void Send(Vector3 at, Vector3 direction, float radius, ulong to)
    {
        using var writer = new FastBufferWriter(28, Allocator.Temp);
        writer.WriteValueSafe(at);
        writer.WriteValueSafe(direction);
        writer.WriteValueSafe(radius);
        NetworkManager.Singleton.CustomMessagingManager.SendNamedMessage(Message, to, writer, NetworkDelivery.ReliableSequenced);
    }

    static void Receive(ulong sender, FastBufferReader reader)
    {
        if (reader.Length - reader.Position != 28) return;
        reader.ReadValueSafe(out Vector3 at);
        reader.ReadValueSafe(out Vector3 direction);
        reader.ReadValueSafe(out float radius);
        if (radius > 0 && radius <= SlamRadius) CutAll(at, direction, radius);
    }

    // The same stems go on every machine, whatever the order of the cuts.
    // Direction up: every stem flies away from the point (a slam).
    bool Cut(Vector3 at, Vector3 direction, float radius)
    {
        if (all == null || !(bounds.SqrDistance(at) < 9)) return false;
        bool any = false;
        bool Far(Matrix4x4 m) => Vector3.ProjectOnPlane(m.GetPosition() - at, Vector3.up).magnitude > radius + 1.5f; // half the diagonal of a 2 m patch
        bool Mow(Matrix4x4 m, Mesh detailed, Mesh simple, out Mown rest)
        {
            var stems = new HashSet<Vector2>();
            rest = null;
            var left = Without(detailed, m, at, radius, stems);
            if (!left) return false;
            rest = new Mown { at = m, lods = new[] { left, Without(simple, m, at, radius, stems) } }; // both have the same stems
            foreach (var stem in stems)
            {
                Vector3 foot = m.MultiplyPoint3x4(Foot(stem));
                Fly(foot, direction == Vector3.up ? Vector3.ProjectOnPlane(foot - at, Vector3.up).normalized : direction);
            }
            Drop(m, stems);
            return any = true;
        }
        for (int i = mown.Count - 1; i >= 0; i--)
        {
            var old = mown[i];
            if (Far(old.at) || !Mow(old.at, old.lods[0], old.lods[1], out var rest)) continue;
            Clear(old);
            mown.RemoveAt(i);
            Keep(rest);
        }
        for (int k = 0; k < all.Length; k++)
            for (int i = all[k].Count - 1; i >= 0; i--)
            {
                if (Far(all[k][i]) || !Mow(all[k][i], kinds[k].lods[0], kinds[k].lods[1], out var rest)) continue;
                all[k].RemoveAt(i);
                Keep(rest);
            }
        return any;
    }

    void Keep(Mown patch)
    {
        if (patch.lods[0].vertexCount > 0) mown.Add(patch);
        else Clear(patch);
    }

    static void Clear(Mown patch)
    {
        foreach (var mesh in patch.lods) CoreUtils.Destroy(mesh);
    }

    // Blender x, y of a stem to this mesh: the import turns both around.
    static Vector3 Foot(Vector2 stem) => new(-stem.x, 0, -stem.y);

    // A copy of the mesh without the stems standing in the circle; those are added to gone. Null if there are none.
    static Mesh Without(Mesh source, Matrix4x4 patch, Vector3 at, float radius, HashSet<Vector2> gone)
    {
        var stems = source.uv2;
        var index = new int[stems.Length];
        var kept = new List<int>();
        for (int v = 0; v < stems.Length; v++)
            if (Vector3.ProjectOnPlane(patch.MultiplyPoint3x4(Foot(stems[v])) - at, Vector3.up).sqrMagnitude < radius * radius)
            {
                index[v] = -1;
                gone.Add(stems[v]);
            }
            else
            {
                index[v] = kept.Count;
                kept.Add(v);
            }
        if (kept.Count == stems.Length) return null;
        T[] Pick<T>(T[] from) => kept.ConvertAll(v => from[v]).ToArray();
        return new Mesh
        {
            name = "WheatMown", vertices = Pick(source.vertices), normals = Pick(source.normals), uv = Pick(source.uv), uv2 = Pick(stems),
            triangles = Array.FindAll(Array.ConvertAll(source.triangles, v => index[v]), v => v >= 0)
        };
    }

    // What stays on the soil: a stub of every stem and a fallen straw for every third. The stem decides how they lie, so all players see the same.
    void Drop(Matrix4x4 patch, HashSet<Vector2> stems)
    {
        var stubble = new List<Matrix4x4>();
        var straws = new List<Matrix4x4>();
        foreach (var stem in stems)
        {
            Vector3 foot = patch.MultiplyPoint3x4(Foot(stem));
            var random = new System.Random(Mathf.RoundToInt(foot.x * 500) * 7919 + Mathf.RoundToInt(foot.z * 500));
            float Next(float from, float to) => Mathf.Lerp(from, to, (float)random.NextDouble());
            stubble.Add(Matrix4x4.TRS(foot, Quaternion.Euler(Next(-12, 12), Next(0, 360), 0), new Vector3(1, Next(.5f, 1.3f), 1)));
            if (Next(0, 3) < 1)
                straws.Add(Matrix4x4.TRS(foot + new Vector3(Next(-.06f, .06f), Next(.012f, .022f), Next(-.06f, .06f)),
                    Quaternion.Euler(Next(88, 92), Next(0, 360), 0), Vector3.one * Next(.7f, 1.2f)));
        }
        litter.Add((stubble.ToArray(), straws.ToArray()));
    }

    // Loose straw from one stem, tumbling away like leaves. No direction: someone who joined later, nothing to show.
    void Fly(Vector3 foot, Vector3 direction)
    {
        if (!(direction.sqrMagnitude > .01f)) return;
        if (!straw) straw = MakeStraw();
        for (int i = 0; i < StrawPerStem; i++)
            straw.Emit(new ParticleSystem.EmitParams
            {
                position = foot + Vector3.up * UnityEngine.Random.Range(.05f, .5f),
                velocity = direction.normalized * UnityEngine.Random.Range(1f, 4f) + Vector3.up * UnityEngine.Random.Range(1.5f, 4.5f) + UnityEngine.Random.insideUnitSphere * 1.5f
            }, 1);
    }

    ParticleSystem MakeStraw()
    {
        var system = new GameObject("WheatStraw").AddComponent<ParticleSystem>();
        var emission = system.emission; emission.enabled = false; // only Emit() above
        var shape = system.shape; shape.enabled = false;
        var main = system.main;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        main.startLifetime = new ParticleSystem.MinMaxCurve(1.4f, 2.6f);
        main.startSize = new ParticleSystem.MinMaxCurve(.7f, 1.3f);
        main.startRotation3D = true;
        main.startRotationX = main.startRotationY = new ParticleSystem.MinMaxCurve(-.7f, .7f);
        main.startRotationZ = new ParticleSystem.MinMaxCurve(0, 2 * Mathf.PI);
        main.gravityModifier = .45f;
        main.maxParticles = 4000;
        var drag = system.limitVelocityOverLifetime; drag.enabled = true; drag.dampen = 0; drag.drag = 1.5f; drag.multiplyDragByParticleSize = false;
        var flutter = system.noise; flutter.enabled = true; flutter.strength = 1.5f; flutter.frequency = .7f; flutter.scrollSpeed = .5f;
        var spin = system.rotationOverLifetime; spin.enabled = true; spin.separateAxes = true;
        spin.x = spin.y = new ParticleSystem.MinMaxCurve(-.3f, .3f);
        spin.z = new ParticleSystem.MinMaxCurve(-6, 6);
        // shrinks away at the end: the wheat material is opaque, so there is no fade
        var size = system.sizeOverLifetime; size.enabled = true;
        size.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, 1), new Keyframe(.7f, 1), new Keyframe(1, 0)));
        var draw = system.GetComponent<ParticleSystemRenderer>();
        draw.renderMode = ParticleSystemRenderMode.Mesh;
        draw.alignment = ParticleSystemRenderSpace.View; // a side turned to the ground would be black, so they spin facing the camera
        draw.mesh = strawMesh;
        draw.sharedMaterial = material;
        draw.enableGPUInstancing = false; // the wheat shader is not a particle shader
        draw.shadowCastingMode = ShadowCastingMode.Off;
        return system;
    }

    // Flat pieces seen from both sides, each in one colour of the palette.
    static Mesh Quads(string name, params (Vector2 uv, Vector3[] corners)[] quads)
    {
        var points = new List<Vector3>();
        var uvs = new List<Vector2>();
        var corners = new List<int>();
        foreach (var quad in quads)
            foreach (int[] side in new[] { new[] { 0, 1, 2, 0, 2, 3 }, new[] { 0, 2, 1, 0, 3, 2 } })
            {
                foreach (int corner in side) corners.Add(points.Count + corner);
                points.AddRange(quad.corners);
                for (int i = 0; i < 4; i++) uvs.Add(quad.uv);
            }
        var mesh = new Mesh { name = name };
        mesh.SetVertices(points);
        mesh.SetUVs(0, uvs);
        mesh.SetTriangles(corners, 0);
        mesh.RecalculateNormals();
        return mesh;
    }

    void Draw(ScriptableRenderContext context, Camera cam)
    {
        if (!material || cam.cameraType == CameraType.Preview || (cam.cullingMask & 1 << gameObject.layer) == 0) return;
        GeometryUtility.CalculateFrustumPlanes(cam, planes);
        if (!GeometryUtility.TestPlanesAABB(planes, bounds)) return;

        // same rule as a LODGroup: what counts is the size on screen
        const float tan30 = 0.57735f;
        float zoom = 2f / QualitySettings.lodBias * (cam.orthographic ? 1f : Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad) / tan30);
        Vector3 eye = cam.transform.position;
        var size = new Vector3(2.4f, 2f, 2.4f) + Vector3.one * (2 * ShadowMargin);

        // 0 detailed, 1 simple, 2 far, -1 out of sight
        int Lod(Vector3 at)
        {
            if (!GeometryUtility.TestPlanesAABB(planes, new Bounds(at, size))) return -1;
            float d = zoom * (cam.orthographic ? cam.orthographicSize / tan30 : Vector3.Distance(eye, at));
            return d < lodDistance.x ? 0 : d < lodDistance.y ? 1 : 2;
        }

        foreach (var patch in mown)
        {
            int lod = Lod(patch.at.GetPosition());
            if (lod < 0) continue;
            var rp = new RenderParams(material)
            {
                camera = cam, layer = gameObject.layer, receiveShadows = true, worldBounds = new Bounds(patch.at.GetPosition(), size),
                shadowCastingMode = lod < 2 ? ShadowCastingMode.On : ShadowCastingMode.Off
            };
            Graphics.RenderMesh(rp, patch.lods[Mathf.Min(lod, 1)], 0, patch.at); // the far mesh is a closed box, it would hide the hole
        }

        foreach (var (stubble, straws) in litter)
        {
            Vector3 at = stubble[0].GetPosition();
            if (Lod(at) is < 0 or > 1) continue; // too small to see from farther away
            var rp = new RenderParams(material) { camera = cam, layer = gameObject.layer, receiveShadows = true, worldBounds = new Bounds(at, size) };
            Graphics.RenderMeshInstanced(rp, stubbleMesh, 0, stubble);
            if (straws.Length > 0) Graphics.RenderMeshInstanced(rp, strawMesh, 0, straws);
        }

        for (int k = 0; k < all.Length; k++)
        {
            Vector3Int count = default;
            foreach (var m in all[k])
            {
                int lod = Lod(m.GetPosition());
                if (lod >= 0) visible[lod][count[lod]++] = m;
            }
            for (int lod = 0; lod < 3; lod++)
            {
                var rp = new RenderParams(material)
                {
                    camera = cam, layer = gameObject.layer, worldBounds = bounds, receiveShadows = true,
                    shadowCastingMode = lod < 2 ? ShadowCastingMode.On : ShadowCastingMode.Off
                };
                for (int i = 0; i < count[lod]; i += Batch)
                    Graphics.RenderMeshInstanced(rp, kinds[k].lods[lod], 0, visible[lod], Mathf.Min(Batch, count[lod] - i), i);
            }
        }
    }
}
