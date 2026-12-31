using Unity.Collections;
using Unity.Netcode;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using UnityEngine.Events;

// A pad whose slab sinks when an obese marmot slams down on it (MarmotSlam); only standing on it does nothing.
// It stays down while a marmot stands on it. Once the feet leave, it comes up and needs another slam.
// Drop a SM_WeightPad_* prefab into a scene, nothing else to set up.
// Only the slam is sent to the other player: every machine has both marmots where they stand, so each finds out by itself when they leave.
// shortcut: whoever joins later sees a pad that is already down as up; send the pressed pads on connect if that matters.
[DefaultExecutionOrder(-1)] // before the marmots move: halfway through a frame a slamming marmot can be lifted off the slab for a moment
public sealed partial class WeightPad : MonoBehaviour
{
    const string Message = "Pad.Slam.1";
    [AutoStaticsCleanup] static NetworkManager network;
    [SerializeField] MeshCollider slab;
    [SerializeField, Min(.001f), Tooltip("in the pad's own scale: at scale 0.5, 0.07 sinks 3.5 cm")] float pressDepth = .07f;
    [SerializeField, Min(.01f)] float pressTime = .15f;
    [SerializeField, Min(0), Tooltip("seconds it stays down after the last marmot stepped off; 0 = comes up the moment a jump lifts the feet")] float holdSeconds;
    [SerializeField, Range(0, 1), Tooltip("0 = any marmot, 1 = only the fully obese one (MarmotMovement.Weight)")] float requiredWeight;
    public UnityEvent OnPressed = new(), OnReleased = new();
    public bool IsPressed { get; private set; }
    Vector3 home;
    float lastStood = float.NegativeInfinity, sunk; // sunk: 0 up, 1 down
    int id;
    bool armed; // slammed, and somebody has stood on it since
    float graceEnds;

    void Awake()
    {
        home = slab.transform.localPosition;
        // The same on every machine, as in BreakableWall.
        id = Vector3Int.RoundToInt(transform.position * 10).GetHashCode();
    }

    void Update()
    {
        var manager = NetworkManager.Singleton;
        if (manager != network && manager && manager.IsListening)
        {
            network = manager;
            manager.CustomMessagingManager.RegisterNamedMessageHandler(Message, Receive);
        }
        // Every frame, so a jump lets go at once. The 5 cm the ray reaches below the feet is more than the 3.5 cm sink, so the slab going down never loses the marmot.
        bool stood = armed && SomeoneStands();
        if (!stood && Time.time >= graceEnds) armed = false;
        if (stood) lastStood = Time.time;
        bool down = stood || Time.time - lastStood < holdSeconds;
        if (down != IsPressed)
        {
            IsPressed = down;
            (down ? OnPressed : OnReleased).Invoke();
        }
        sunk = Mathf.MoveTowards(sunk, IsPressed ? 1 : 0, Time.deltaTime / pressTime);
        slab.transform.localPosition = home + Vector3.down * Mathf.SmoothStep(0, pressDepth, sunk);
    }

    // Called by MarmotSlam where the marmot lands.
    public static void Slam(MarmotMovement who)
    {
        var manager = NetworkManager.Singleton;
        foreach (var pad in FindObjectsByType<WeightPad>())
        {
            if (!pad.Stands(who)) continue;
            pad.Arm(0);
            if (!manager || !manager.IsListening) continue;
            using var writer = new FastBufferWriter(sizeof(int), Allocator.Temp);
            writer.WriteValueSafe(pad.id);
            if (!manager.IsServer) manager.CustomMessagingManager.SendNamedMessage(Message, NetworkManager.ServerClientId, writer);
            else foreach (ulong client in manager.ConnectedClientsIds)
                if (client != NetworkManager.ServerClientId) manager.CustomMessagingManager.SendNamedMessage(Message, client, writer);
        }
    }

    static void Receive(ulong sender, FastBufferReader reader)
    {
        if (reader.Length - reader.Position != sizeof(int)) return;
        reader.ReadValueSafe(out int id);
        // The message can come before the marmot's copy has landed here, so the pad waits half a second for it.
        foreach (var pad in FindObjectsByType<WeightPad>()) if (pad.id == id) pad.Arm(.5f);
    }

    void Arm(float grace)
    {
        armed = true;
        graceEnds = Time.time + grace;
    }

    bool SomeoneStands()
    {
        foreach (var marmot in FindObjectsByType<MarmotMovement>()) if (Stands(marmot)) return true;
        return false;
    }

    // By place, not by touch: the other player's copy has no collider.
    // One paw on the slab is enough, so it looks under each paw, not only under the middle of the marmot.
    // shortcut: paw spots are fixed numbers for the 67 cm marmot, read them from the rig if the body changes shape.
    static readonly Vector2[] Paws = { new(0, 0), new(.2f, .07f), new(.2f, -.07f), new(-.2f, .07f), new(-.2f, -.07f) }; // (toward the nose, to the side) in metres
    bool Stands(MarmotMovement marmot)
    {
        if (marmot.Weight < requiredWeight) return false;
        Transform t = marmot.transform;
        Vector3 nose = -t.right, side = t.forward; // the marmot's nose points along -right
        foreach (var paw in Paws)
            if (slab.Raycast(new Ray(t.position + (nose * paw.x + side * paw.y) + Vector3.up * .1f, Vector3.down), out _, .15f)) return true;
        return false;
    }
}
