using UnityEngine;

[DisallowMultipleComponent, RequireComponent(typeof(Animator))]
public sealed class RancherChase : MonoBehaviour
{
    [SerializeField] Transform target;

    [Header("Detection")]
    [SerializeField, Min(0.1f)] float detectionRange = 5f;
    [SerializeField, Range(0, 360)] float fieldOfView = 120f;
    [SerializeField, Min(0)] float eyeHeight = 0.82f;
    [SerializeField, Min(0)] float targetHeight = 0.16f;
    [Tooltip("Include walls and scenery. Exclude both characters.")]
    [SerializeField] LayerMask obstacles = Physics.DefaultRaycastLayers;

    [Header("Chase")]
    [SerializeField, Min(0)] float speed = 0.72f;
    [SerializeField, Min(1)] float turnSpeed = 240f;
    [SerializeField, Min(0)] float stopDistance = 0.65f;
    [SerializeField, Min(0)] float loseRange = 7f;
    [SerializeField, Min(0)] float memorySeconds = 1.25f;
    [SerializeField, Min(0)] float maxRunSeconds = 8f;
    [SerializeField, Min(0)] float cooldown = 3f;

    static readonly int Idle = Animator.StringToHash("Idle");
    static readonly int Walk = Animator.StringToHash("Walk");
    static readonly int Detect = Animator.StringToHash("Detect");
    static readonly int Run = Animator.StringToHash("Run");
    static readonly int GiveUp = Animator.StringToHash("GiveUp");

    Animator animator;
    Vector3 lastSeen;
    float lostTime, runTime, readyAt;
    bool engaged;

    public Transform Target
    {
        get => target;
        set => target = value;
    }

    NpcGaze gaze;
    bool watching;

    void Awake()
    {
        animator = GetComponent<Animator>();
        gaze = new NpcGaze(transform);
    }

    void OnDisable() => gaze?.Restore();

    void LateUpdate()
    {
        if (animator.isActiveAndEnabled)
            gaze.Apply(watching ? target : null, targetHeight, eyeHeight);
    }

    // Only an explicit gameplay event (such as witnessed theft) can start a chase.
    public bool TryProvoke()
    {
        if (!isActiveAndEnabled || !animator.isActiveAndEnabled || engaged ||
            !target || !target.gameObject.activeInHierarchy || Time.time < readyAt ||
            animator.IsInTransition(0)) return false;
        int state = animator.GetCurrentAnimatorStateInfo(0).shortNameHash;
        if (state != Idle && state != Walk) return false;

        animator.SetBool(Walk, false);
        animator.SetTrigger(Detect);
        engaged = true;
        runTime = lostTime = 0;
        lastSeen = target.position;
        return true;
    }

    void Update()
    {
        gaze.Restore();
        if (!animator.isActiveAndEnabled) return;
        bool available = target && target.gameObject.activeInHierarchy;
        Vector3 offset = available ? target.position - transform.position : Vector3.zero;
        float distance = offset.magnitude;
        bool inRange = available && distance <= detectionRange;
        bool inView = inRange && Vector3.Angle(transform.forward, Horizontal(offset)) <= fieldOfView * 0.5f;
        bool visible = (inView || (engaged && available && distance <= Mathf.Max(detectionRange, loseRange)))
            && CanSeeTarget();
        watching = inView && visible;
        if (!engaged) return;

        // After detection the rancher can turn to follow a target crossing behind him.
        if (visible)
        {
            lastSeen = target.position;
            lostTime = 0;
        }
        else lostTime += Time.deltaTime;

        Vector3 direction = Horizontal(lastSeen - transform.position);
        if (direction.sqrMagnitude > 0.0001f)
            transform.rotation = Quaternion.RotateTowards(transform.rotation,
                Quaternion.LookRotation(direction), turnSpeed * Time.deltaTime);

        // The controller owns the length of Detect, Angry and Shout.
        if (animator.GetCurrentAnimatorStateInfo(0).shortNameHash != Run) return;
        runTime += Time.deltaTime;
        float remaining = direction.magnitude - stopDistance;
        if (!available || (!visible && lostTime >= memorySeconds) ||
            runTime >= maxRunSeconds || remaining <= 0.001f)
        {
            animator.SetTrigger(GiveUp);
            engaged = false;
            readyAt = Time.time + cooldown;
            return;
        }

        if (Vector3.Angle(transform.forward, direction) > 15f) return;
        float step = Mathf.Min(speed * Time.deltaTime, remaining);
        Vector3 origin = transform.position + Vector3.up * 0.35f;
        if (!Physics.SphereCast(origin, 0.2f, direction.normalized, out _, step,
                obstacles, QueryTriggerInteraction.Ignore))
            transform.position += direction.normalized * step;
    }

    bool CanSeeTarget() => !Physics.Linecast(transform.position + Vector3.up * eyeHeight,
        target.position + Vector3.up * targetHeight, obstacles, QueryTriggerInteraction.Ignore);

    static Vector3 Horizontal(Vector3 v) => new Vector3(v.x, 0, v.z);
}

#if UNITY_EDITOR
// The FBX is a continuous take. Its boundary tangents include the preceding
// expression and the first Walk pose, even though Idle itself is periodic.
internal sealed class RancherIdleImporter : UnityEditor.AssetPostprocessor
{
    public override uint GetVersion() => 1;

    void OnPostprocessAnimation(GameObject root, AnimationClip clip)
    {
        if (clip.name != "Idle" || (assetPath != "Assets/Rancher04/Rancher04.fbx" &&
            !assetPath.StartsWith("Assets/Villagers/", System.StringComparison.Ordinal))) return;

        var bindings = UnityEditor.AnimationUtility.GetCurveBindings(clip);
        var curves = new AnimationCurve[bindings.Length];
        for (int i = 0; i < bindings.Length; i++)
        {
            var curve = UnityEditor.AnimationUtility.GetEditorCurve(clip, bindings[i]);
            curves[i] = curve;
            int end = curve.length - 1;
            if (end < 3) continue;

            var first = curve[0];
            var last = curve[end];
            var before = curve[end - 1];
            var after = curve[1];
            float interval = last.time - before.time + (after.time - first.time);
            if (interval <= 0 || Mathf.Abs(last.value - first.value) > 0.001f) continue;

            float slope = (after.value - before.value) / interval;
            first.inTangent = first.outTangent = last.inTangent = last.outTangent = slope;
            last.value = first.value;
            curve.MoveKey(end, last);
            curve.MoveKey(0, first);
        }
        UnityEditor.AnimationUtility.SetEditorCurves(clip, bindings, curves);
    }
}
#endif
