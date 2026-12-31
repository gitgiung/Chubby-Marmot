using UnityEngine;
using UnityEngine.Events;

// A pad whose slab sinks while a marmot stands on it. Drop a SM_WeightPad_* prefab into a scene, nothing else to set up.
// Nothing is sent to the other player: every machine has both marmots where they stand, so each finds out by itself, also after joining later.
public sealed class WeightPad : MonoBehaviour
{
    [SerializeField] MeshCollider slab;
    [SerializeField, Min(.001f), Tooltip("in the pad's own scale: at scale 0.5, 0.07 sinks 3.5 cm")] float pressDepth = .07f;
    [SerializeField, Min(.01f)] float pressTime = .15f;
    [SerializeField, Min(0), Tooltip("seconds it stays down after the last marmot stepped off; 0 = comes up the moment a jump lifts the feet")] float holdSeconds;
    [SerializeField, Range(0, 1), Tooltip("0 = any marmot, 1 = only the fully obese one (MarmotMovement.Weight)")] float requiredWeight;
    public UnityEvent OnPressed = new(), OnReleased = new();
    public bool IsPressed { get; private set; }
    Vector3 home;
    float lastStood = float.NegativeInfinity, sunk; // sunk: 0 up, 1 down

    void Awake() => home = slab.transform.localPosition;

    void Update()
    {
        // Every frame, so a jump lets go at once. The 5 cm the ray reaches below the feet is more than the 3.5 cm sink, so the slab going down never loses the marmot.
        bool stood = SomeoneStands();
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

    // By place, not by touch: the other player's copy has no collider.
    // One paw on the slab is enough, so it looks under each paw, not only under the middle of the marmot.
    // shortcut: paw spots are fixed numbers for the 67 cm marmot, read them from the rig if the body changes shape.
    static readonly Vector2[] Paws = { new(0, 0), new(.2f, .07f), new(.2f, -.07f), new(-.2f, .07f), new(-.2f, -.07f) }; // (toward the nose, to the side) in metres
    bool SomeoneStands()
    {
        foreach (var marmot in FindObjectsByType<MarmotMovement>())
        {
            if (marmot.Weight < requiredWeight) continue;
            Transform t = marmot.transform;
            Vector3 nose = -t.right, side = t.forward; // the marmot's nose points along -right
            foreach (var paw in Paws)
                if (slab.Raycast(new Ray(t.position + (nose * paw.x + side * paw.y) + Vector3.up * .1f, Vector3.down), out _, .15f)) return true;
        }
        return false;
    }
}
