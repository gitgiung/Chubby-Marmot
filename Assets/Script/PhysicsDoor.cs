using UnityEngine;

// A door that opens only because something bumps into it: no key press, no trigger.
// Any non-kinematic Rigidbody swings the leaf; a weak spring closes it again.
// The object's origin must be on the hinge line (the village door FBX files are made that way).
// A CharacterController does not push Rigidbodies by itself: it needs OnControllerColliderHit.
[DisallowMultipleComponent, RequireComponent(typeof(MeshFilter))]
public sealed class PhysicsDoor : MonoBehaviour
{
    [Tooltip("furthest it opens to either side (deg)")]
    [SerializeField, Range(0, 170)] float maxAngle = 90f;
    [Tooltip("opens only counterclockwise seen from above, and once pushed swings fully open and stays; for a frame with a door stop, where a closed door could not be pushed from the other side")]
    [SerializeField] bool oneWay;
    [Tooltip("heavier = harder to push")]
    [SerializeField, Min(0.1f)] float mass = 3f;
    [Tooltip("closing strength; 0 = stays where it was left")]
    [SerializeField, Min(0)] float spring = 3f;
    [Tooltip("how fast the swing dies out")]
    [SerializeField, Min(0)] float damping = 3.5f;

    HingeJoint hinge;
    float inertia;

    // The leaf sits inside the frame, so building colliders beside it would jam it: let it swing through them.
    void Start()
    {
        var box = GetComponent<BoxCollider>();
        foreach (var c in Physics.OverlapSphere(transform.position, 2f * box.bounds.size.magnitude, ~0, QueryTriggerInteraction.Ignore))
            if (!c.attachedRigidbody && !(c is CharacterController)) Physics.IgnoreCollision(box, c);
        enabled = oneWay; // only that kind needs FixedUpdate
    }

    void FixedUpdate()
    {
        if (hinge.angle > -10f) return;
        hinge.spring = new JointSpring { spring = 3f * inertia, damper = damping * inertia, targetPosition = -maxAngle };
        enabled = false;
    }

    void Awake()
    {
        Bounds leaf = GetComponent<MeshFilter>().sharedMesh.bounds;
        Vector3 up = transform.InverseTransformDirection(Vector3.up); // the FBX root is turned 90 degrees about X

        var box = gameObject.AddComponent<BoxCollider>();
        box.center = leaf.center;
        box.size = leaf.size - Vector3.one * 0.03f; // clear of the frame and floor, so the leaf does not jam

        var body = gameObject.AddComponent<Rigidbody>();
        body.mass = mass;
        body.useGravity = false;
        body.interpolation = RigidbodyInterpolation.Interpolate;
        body.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
        body.sleepThreshold = 0f; // asleep it would stop about a degree before closed

        // The hinge joint alone gives way when a body overlaps the open leaf, and the door tilts out of its frame.
        // So the hinge line is fixed in place and only turning about it is easy. Do not use Freeze Rotation here:
        // together with the joint limits it makes the door spin out of control.
        inertia = mass * Vector3.ProjectOnPlane(leaf.center, up).sqrMagnitude * 4f / 3f;
        Vector3 alongHinge = Vector3.Scale(up, up);
        body.centerOfMass = Vector3.zero;
        body.constraints = RigidbodyConstraints.FreezePosition;
        body.inertiaTensor = inertia * (alongHinge + (Vector3.one - alongHinge) * 1000f);
        body.inertiaTensorRotation = Quaternion.identity;
        body.maxDepenetrationVelocity = 1f; // pushed out of an overlap gently, not flung past maxAngle

        hinge = gameObject.AddComponent<HingeJoint>();
        hinge.anchor = Vector3.zero;
        hinge.axis = up;
        hinge.useLimits = true;
        hinge.limits = new JointLimits { min = -maxAngle, max = oneWay ? 0 : maxAngle };
        // scaled by the leaf's inertia, so wide and narrow doors close equally slowly
        hinge.useSpring = true;
        hinge.spring = new JointSpring { spring = spring * inertia, damper = damping * inertia };
    }
}
