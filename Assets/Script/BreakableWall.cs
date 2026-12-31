using System.Collections;
using System.Collections.Generic;
using Unity.Collections;
using Unity.Netcode;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

// The cracked, solid section that stands where the village wall had its dog hole. The marmot breaks it with headbutts (MarmotHeadbutt).
// It comes with SM_VillageWall_DogHole_2m.fbx (see BreakableWallImport), so every scene that uses that wall has it.
// SM_Crate_Breakable.fbx gets it too, with its own numbers below: a crate breaks the same way as the wall.
// The bare tree by the river (FellableTree) uses the counting and the sharing, with the wall's three headbutts.
// shortcut: the headbutt is added when a scene loads, so the marmot prefab stays untouched while other work has it open;
// put it on the prefab once that is free.
public sealed partial class BreakableWall : MonoBehaviour
{
    const string Message = "Wall.Hits.1";
    const float RubbleTime = 5;
    // The wall's values; BreakableWallImport sets others on the crate.
    public int hitsToBreak = 3;
    public float piecesPerCubicMetre = 26, pieceRest = .3f; // pieceRest: how high a piece of size 1 lies on the ground
    public Vector2 pieceSize = new(.12f, .45f);

    struct State : INetworkSerializeByMemcpy
    {
        public int id, hits;
        public Vector3 direction;
    }

    [AutoStaticsCleanup] static List<BreakableWall> walls = new();
    [AutoStaticsCleanup] static NetworkManager network;
    int id, hits;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Watch() => SceneManager.sceneLoaded += (_, _) => Install();

    static void Install()
    {
        foreach (var marmot in FindObjectsByType<MarmotMovement>())
            if (!marmot.GetComponent<MarmotHeadbutt>()) marmot.gameObject.AddComponent<MarmotHeadbutt>();
    }

    void Awake()
    {
        // The same on every machine, unlike the order objects are found in.
        id = Vector3Int.RoundToInt(transform.position * 10).GetHashCode();
        walls.Add(this);
    }

    void OnDestroy() => walls.Remove(this);

    void Update()
    {
        var manager = NetworkManager.Singleton;
        if (manager == network || !manager || !manager.IsListening) return;
        network = manager;
        manager.CustomMessagingManager.RegisterNamedMessageHandler(Message, Receive);
        manager.CustomMessagingManager.RegisterNamedMessageHandler(TreeShake.Message, TreeShake.Receive);
        // Whoever joins later sees the walls that are already cracked or gone.
        if (manager.IsServer) manager.OnClientConnectedCallback += client =>
        {
            foreach (var wall in walls) if (wall.hits > 0) wall.Send(Vector3.zero, client);
        };
    }

    public void Hit(Vector3 direction)
    {
        if (hits >= hitsToBreak) return;
        Show(hits + 1, direction);
        var manager = NetworkManager.Singleton;
        if (!manager || !manager.IsListening) return;
        // shortcut: the host does not pass a guest's hit on to other guests, a pair has only one; relay when there are more players.
        if (!manager.IsServer) Send(direction, NetworkManager.ServerClientId);
        else foreach (ulong client in manager.ConnectedClientsIds)
            if (client != NetworkManager.ServerClientId) Send(direction, client);
    }

    void Send(Vector3 direction, ulong to)
    {
        using var writer = new FastBufferWriter(FastBufferWriter.GetWriteSize<State>(), Allocator.Temp);
        writer.WriteValueSafe(new State { id = id, hits = hits, direction = direction });
        NetworkManager.Singleton.CustomMessagingManager.SendNamedMessage(Message, to, writer, NetworkDelivery.ReliableSequenced);
    }

    static void Receive(ulong sender, FastBufferReader reader)
    {
        if (reader.Length - reader.Position != FastBufferWriter.GetWriteSize<State>()) return;
        reader.ReadValueSafe(out State state);
        foreach (var wall in walls)
            if (wall.id == state.id && state.hits > wall.hits) wall.Show(state.hits, state.direction);
    }

    // Everything above the ground; the foundation (SM_WallBase) stays.
    IEnumerable<MeshCollider> Pieces() => System.Array.FindAll(GetComponentsInChildren<MeshCollider>(), piece => piece.name.Contains("Chunk"));

    void Show(int count, Vector3 direction)
    {
        hits = Mathf.Min(count, hitsToBreak);
        bool broken = hits >= hitsToBreak;
        // A tree does not burst, it falls over.
        if (TryGetComponent(out FellableTree tree)) { tree.Show(hits, broken, direction != Vector3.zero); return; }
        // A model with a damaged stage (the crate) shows it from the first hit on, also to someone who joined later.
        var damaged = System.Array.Find(GetComponentsInChildren<MeshCollider>(true), piece => piece.name.Contains("Damaged"));
        if (damaged && !damaged.gameObject.activeSelf)
        {
            foreach (var piece in Pieces()) Destroy(piece.gameObject);
            damaged.gameObject.SetActive(!broken);
            if (!broken)
            {
                direction = Vector3.ProjectOnPlane(direction, Vector3.up);
                if (direction.sqrMagnitude > .01f)
                {
                    // The first hit is felt: splinters fly and the crate is knocked back.
                    StartCoroutine(Burst(direction.normalized, .25f));
                    StartCoroutine(Jolt(damaged.transform, direction.normalized));
                }
                return;
            }
        }
        direction = Vector3.ProjectOnPlane(direction, Vector3.up);
        // No usable direction: someone who joined later, or a bad message. Nothing to animate.
        if (!(direction.sqrMagnitude > .01f))
        {
            if (broken) foreach (var piece in Pieces()) Destroy(piece.gameObject);
            return;
        }
        direction.Normalize();
        if (broken) StartCoroutine(Burst(direction, 1));
        else foreach (var piece in Pieces())
            {
                // Each hit knocks the pieces a little loose.
                piece.transform.position += direction * Random.Range(.01f, .03f);
                piece.transform.Rotate(Random.insideUnitSphere * 2f, Space.World);
            }
    }

    // The wall bursts into loose stones, away from the headbutt. They have no colliders: MarmotMovement feels its way with casts against every layer,
    // so any rubble would hold the marmot up. The way is free at once.
    // share: 1 is the whole thing, less only throws that share of the pieces and leaves it standing.
    IEnumerator Burst(Vector3 direction, float share)
    {
        var models = System.Array.FindAll(GetComponentsInChildren<MeshFilter>(true), part => part.name.Contains("WallStone") || part.name.Contains("Debris"));
        var terrain = Terrain.activeTerrain;
        float Ground(Vector3 at) => terrain ? terrain.SampleHeight(at) + terrain.transform.position.y : transform.position.y;
        var pieces = new List<MeshCollider>(Pieces());
        Bounds whole = pieces[0].bounds;
        foreach (var piece in pieces) whole.Encapsulate(piece.bounds);
        // The blast starts low, where the head hits, on the marmot's side of the wall.
        Vector3 blast = new Vector3(whole.center.x, Ground(whole.center) + .4f, whole.center.z) - direction;
        var stones = new List<(Transform body, Vector3 spin, float size, float rest)>();
        var speeds = new List<Vector3>();
        foreach (var piece in pieces)
        {
            Bounds box = piece.bounds;
            int count = Mathf.CeilToInt(box.size.x * box.size.y * box.size.z * piecesPerCubicMetre * share);
            for (int i = 0; i < count; i++)
            {
                Vector3 at = box.center + Vector3.Scale(box.extents, new Vector3(Random.Range(-.9f, .9f), Random.Range(-.9f, .9f), Random.Range(-.9f, .9f)));
                float size = Random.Range(pieceSize.x, pieceSize.y);
                var stone = Instantiate(models[Random.Range(0, models.Length)], at, Random.rotation);
                stone.transform.localScale = Vector3.one * size;
                stone.gameObject.SetActive(true);
                stones.Add((stone.transform, Random.insideUnitSphere * 900, size, size * pieceRest + Random.Range(0, pieceRest / 3)));
                Vector3 away = at - blast;
                Vector3 speed = away.normalized * (Mathf.Lerp(13, 5, away.magnitude / 3.5f) * Random.Range(.6f, 1.2f));
                Vector3 ahead = Vector3.Project(speed, direction);
                // Less sideways: the wall goes on to the left and right.
                speeds.Add(ahead + (speed - ahead) * .5f + Vector3.up * Random.Range(1f, 4f) + Random.insideUnitSphere);
            }
            if (share >= 1) Destroy(piece.gameObject);
        }
        for (float time = 0; time < RubbleTime; time += Time.deltaTime)
        {
            for (int i = 0; i < stones.Count; i++)
            {
                var (body, spin, size, rest) = stones[i];
                body.localScale = Vector3.one * (size * Mathf.Clamp01(RubbleTime - time)); // shrinks away in the last second
                if (speeds[i] == Vector3.zero) continue;
                speeds[i] += Physics.gravity * Time.deltaTime;
                Vector3 to = body.position + speeds[i] * Time.deltaTime;
                float floor = Ground(to) + rest;
                if (to.y <= floor && speeds[i].y < 0)
                {
                    to.y = floor;
                    speeds[i] = speeds[i].y < -2 ? new Vector3(speeds[i].x * .6f, speeds[i].y * -.35f, speeds[i].z * .6f) : Vector3.zero;
                }
                body.position = to;
                body.Rotate(spin * Time.deltaTime, Space.World);
            }
            yield return null;
        }
        foreach (var stone in stones) Destroy(stone.body.gameObject);
    }

    // Knocked back, swollen for a moment, then it springs home.
    IEnumerator Jolt(Transform body, Vector3 direction)
    {
        Vector3 home = body.position, size = body.localScale;
        for (float t = 0; t < 1 && body; t += Time.deltaTime / .3f)
        {
            float spring = Mathf.Sin(t * Mathf.PI * 3) * (1 - t);
            body.position = home + direction * (.08f * spring);
            body.localScale = size * (1 + .1f * spring);
            yield return null;
        }
        if (body) (body.position, body.localScale) = (home, size);
    }
}
