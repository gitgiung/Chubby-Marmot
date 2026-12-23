using UnityEngine;

[DisallowMultipleComponent, RequireComponent(typeof(Animator))]
public sealed class ChildGreeting : MonoBehaviour
{
    [SerializeField] Transform target;
    [SerializeField, Min(0.1f)] float detectionRange = 5f;
    [SerializeField, Range(0, 360)] float fieldOfView = 120f;
    [SerializeField, Min(0)] float eyeHeight = 0.8f;
    [SerializeField, Min(0)] float targetHeight = 0.16f;
    [SerializeField] LayerMask obstacles = Physics.DefaultRaycastLayers;
    [SerializeField, Min(0)] float resetDelay = 1f;

    static readonly int Greet = Animator.StringToHash("Greet");
    static readonly int Idle = Animator.StringToHash("Idle");
    Animator animator;
    bool greeted;
    float unseenTime;

    NpcGaze gaze;
    bool visible;

    void Awake()
    {
        animator = GetComponent<Animator>();
        gaze = new NpcGaze(transform);
    }

    void OnDisable() => gaze?.Restore();

    void LateUpdate()
    {
        if (animator.isActiveAndEnabled)
            gaze.Apply(visible ? target : null, targetHeight, eyeHeight);
    }

    void Update()
    {
        gaze.Restore();
        if (!animator.isActiveAndEnabled) return;
        visible = CanSeeMarmot();
        if (!visible)
        {
            unseenTime += Time.deltaTime;
            if (unseenTime >= resetDelay) greeted = false;
            return;
        }

        unseenTime = 0;
        if (greeted || animator.IsInTransition(0) ||
            animator.GetCurrentAnimatorStateInfo(0).shortNameHash != Idle) return;

        animator.SetTrigger(Greet);
        greeted = true;
    }

    bool CanSeeMarmot()
    {
        if (!target || !target.gameObject.activeInHierarchy) return false;
        Vector3 offset = target.position - transform.position;
        if (offset.sqrMagnitude > detectionRange * detectionRange) return false;
        offset.y = 0;
        if (Vector3.Angle(transform.forward, offset) > fieldOfView * 0.5f) return false;

        Vector3 eye = transform.TransformPoint(Vector3.up * eyeHeight);
        return !Physics.Linecast(eye, target.position + Vector3.up * targetHeight,
            out var hit, obstacles, QueryTriggerInteraction.Ignore) || hit.transform.IsChildOf(target);
    }
}
