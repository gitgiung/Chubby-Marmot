using UnityEngine;

// The array index is the pickup ID on both machines. Only the local player's
// ownership mask contributes to the HUD, even when both players are in range.
public sealed class WheatSeeds : MonoBehaviour
{
    [SerializeField] Vector2[] points;
    [SerializeField, Min(.05f)] float reach = .48f;
    Transform[] grains;
    Texture2D icon;
    GUIStyle digits;
    string label = "0";
    float lastPickup = -10;
    const float FlightDuration = .44f;
    float[] pickupTimes;
    uint taken, mine;

    public int Count { get; private set; }
    internal int PeerCount { get; private set; }
    internal uint Taken => taken;
    internal uint PeerSeeds => taken & ~mine;
    uint ValidBits => uint.MaxValue >> (32 - points.Length);

    void Awake()
    {
        var meshes = Resources.LoadAll<Mesh>("Wheat/Kernel");
        var material = Resources.Load<Material>("Wheat/Amber");
        icon = Resources.Load<Texture2D>("Wheat/Grain");
        if (points == null || points.Length < 1 || points.Length > 32 || meshes.Length != 1 || !material || !icon)
        {
            Debug.LogError("WheatSeeds requires 1–32 points, the kernel mesh, material and icon.", this);
            enabled = false;
            return;
        }
        grains = new Transform[points.Length];
        pickupTimes = new float[points.Length];
        for (int i = 0; i < points.Length; ++i)
        {
            var obj = new GameObject($"Wheat {i + 1:00}");
            grains[i] = obj.transform;
            obj.transform.SetParent(transform, false);
            obj.transform.localPosition = Position(i);
            obj.AddComponent<MeshFilter>().sharedMesh = meshes[0];
            obj.AddComponent<MeshRenderer>().sharedMaterial = material;
        }
    }

    Vector3 Position(int i) => new Vector3(points[i].x, 0, points[i].y);

    void Update()
    {
        float time = Time.time;
        for (int i = 0; i < grains.Length; i++)
        {
            if ((taken & (1u << i)) != 0) continue;
            float phase = time * 3 + i * 1.7f;
            grains[i].SetLocalPositionAndRotation(Position(i) + Vector3.up * (.205f + .033f * Mathf.Sin(phase)),
                Quaternion.Euler(0, 30 * time + 47 * i, -26 + 6 * Mathf.Sin(phase)));
        }
    }

    // Called by the solo player or host. Resolve simultaneous contact by distance.
    internal bool Collect(Vector3? local, Vector3? guest)
    {
        if (!isActiveAndEnabled) return false;
        uint next = taken, owned = mine;
        for (int i = 0; i < grains.Length; ++i)
        {
            uint bit = 1u << i;
            if ((taken & bit) != 0) continue;
            var center = transform.TransformPoint(Position(i));
            float a = local.HasValue ? (local.Value - center).sqrMagnitude : float.PositiveInfinity;
            float b = guest.HasValue ? (guest.Value - center).sqrMagnitude : float.PositiveInfinity;
            if (Mathf.Min(a, b) > reach * reach) continue;
            next |= bit;
            if (a <= b) owned |= bit;
        }
        if (next == taken) return false;
        Apply(next, owned);
        return true;
    }

    internal void Apply(uint collected, uint owned)
    {
        if (grains == null || (collected & ~ValidBits) != 0 || (owned & ~collected) != 0) return;
        uint added = owned & ~mine;
        Count = PeerCount = 0;
        for (int i = 0; i < grains.Length; ++i)
        {
            uint bit = 1u << i;
            if ((owned & bit) != 0) Count++;
            else if ((collected & bit) != 0) PeerCount++;
            if ((added & bit) != 0)
            {
                pickupTimes[i] = lastPickup = Time.unscaledTime;
            }
            if (((taken ^ collected) & bit) != 0)
                grains[i].gameObject.SetActive((collected & bit) == 0);
        }
        taken = collected;
        mine = owned;
        label = Count.ToString();
        if (taken == 0) lastPickup = -10;
    }

    // A new guest starts with an empty pouch. Don't transfer the previous guest's seeds.
    internal void ReleaseGuest() => Apply(mine, mine);

    static void Pill(Rect rect, Color color) =>
        GUI.DrawTexture(rect, Texture2D.whiteTexture, ScaleMode.StretchToFill, true, 0, color, 0, rect.height * .5f);

    internal void DrawCounter()
    {
        if (!isActiveAndEnabled || Event.current.type != EventType.Repaint) return;
        digits ??= new GUIStyle(GUI.skin.label) {
            alignment = TextAnchor.MiddleCenter, fontStyle = FontStyle.Bold,
            padding = new RectOffset(), normal = { textColor = new Color(1, .95f, .78f) }
        };
        float age = Time.unscaledTime - lastPickup;
        float pop = Mathf.Sin(Mathf.Clamp01(age / .32f) * Mathf.PI);
        float s = Mathf.Clamp(Screen.height / 900f, .78f, 1.7f);
        var safe = Screen.safeArea;
        float x = safe.xMax - 142 * s, y = Screen.height - safe.yMax + 20 * s;
        var rect = new Rect(x, y, 120 * s, 48 * s);
        Pill(new Rect(x, y + 3*s, rect.width, rect.height), new Color(.10f, .055f, .02f, .38f));
        Pill(rect, Color.Lerp(new Color(.90f, .66f, .30f), Color.white, pop));
        Pill(new Rect(x + 2*s, y + 2*s, 116*s, 44*s), new Color(.19f, .12f, .075f, .97f));
        float size = (45 + pop * 7) * s;
        var target = new Vector2(x + 28*s, y + 24*s);
        GUI.DrawTexture(new Rect(target.x - size/2, target.y - size/2, size, size), icon);
        digits.fontSize = Mathf.RoundToInt((26 + 4*pop) * s);
        GUI.Label(new Rect(x + 48*s, y, 61*s, 47*s), label, digits);
        if (age >= FlightDuration) return;
        var view = Camera.main;
        if (!view) return;
        // Overlapping pickup radii can award two grains in the same frame.
        for (int i = 0; i < grains.Length; ++i)
        {
            if ((mine & (1u << i)) == 0) continue;
            float elapsed = Time.unscaledTime - pickupTimes[i];
            if (elapsed >= FlightDuration) continue;
            var projected = view.WorldToScreenPoint(grains[i].position);
            if (projected.z <= 0) continue;
            float t = Mathf.SmoothStep(0, 1, elapsed / FlightDuration);
            Vector2 pos = Vector2.Lerp(new Vector2(projected.x, Screen.height - projected.y), target, t);
            pos.y -= Mathf.Sin(t * Mathf.PI) * 80*s;
            GUI.DrawTexture(new Rect(pos.x - 18*s, pos.y - 18*s, 36*s, 36*s), icon);
        }
    }
}
