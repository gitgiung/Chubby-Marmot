using UnityEngine;
using UnityEngine.InputSystem;

// Headbutt: a short lunge on Player/Attack (left mouse, gamepad west) while nothing is carried. It hits a BreakableWall in front of the nose, or else shakes a tree of the terrain there (TreeShake) and mows the wheat there (WheatField).
// Locked until the marmot has watched the whole lesson at the trainer (HeadbuttLesson sets HasHeadbutt).
[RequireComponent(typeof(MarmotMovement), typeof(CharacterController))]
[DisallowMultipleComponent]
public sealed class MarmotHeadbutt : MonoBehaviour
{
    internal const float Lunge = .35f, ClipLength = .42f;
    const float Duration = .12f, Cooldown = .6f;
    // At contact the 0.67-scale model's forehead extends about 34 cm from the root.
    const float Forehead = .24f, Radius = .10f, ContactMargin = .015f;
    internal const float Reach = Forehead + Radius;
    MarmotMovement movement;
    CharacterController motor;
    MarmotCamera orbit;
    InputAction attack;
    float started = -10;
    internal Vector3 Stroke { get; private set; }
    internal float Fraction { get; private set; }
    bool landed = true;

    void Awake()
    {
        movement = GetComponent<MarmotMovement>();
        movement.HeadbuttMotor = this;
        motor = GetComponent<CharacterController>();
        orbit = FindAnyObjectByType<MarmotCamera>();
        attack = InputSystem.actions.FindAction("Player/Attack", true);
    }

    internal static float StrokeAt(float seconds) => seconds < Duration
        ? Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.035f, Duration, seconds))
        : Mathf.SmoothStep(1, 0, (seconds - Duration) / Duration);

    Vector3 HeadCenter => transform.TransformPoint(motor.center)
        - Vector3.up * Mathf.Min(.025f, motor.height * transform.lossyScale.y * .1f);

    void Update()
    {
        // The other player's copy has its movement switched off.
        if (!movement.enabled || !motor.enabled || Time.deltaTime <= 0) return;
        float t = Time.time - started;
        // A click that only grabs the mouse for the camera is not a headbutt (same rule as eating).
        if (t >= Cooldown && !movement.WatchingLesson && movement.HasHeadbutt && movement.OnGround && !movement.IsEating && !movement.HeldFood && attack.WasPressedThisFrame() &&
            (attack.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            started = Time.time;
            movement.PlayHeadbutt();
            Vector3 forward = -transform.right;
            float limit = Lunge;
            if (Physics.SphereCast(HeadCenter, Radius, forward, out var hit,
                Forehead + Lunge, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                limit = Mathf.Clamp(hit.distance - Forehead, 0, Lunge);
            Stroke = forward * limit;
            Fraction = 0;
            landed = false;
            t = 0;
        }
        if (landed && Fraction == 0) return;
        // Sample full extension once even when contact falls between frames.
        bool contact = !landed && t >= Duration;
        float next = contact ? 1f : StrokeAt(t);
        if (next != Fraction && Stroke != Vector3.zero) movement.MoveHeadbutt(Stroke * (next - Fraction));
        Fraction = next;
        if (contact)
        {
            Land(Stroke == Vector3.zero ? -transform.right : Stroke.normalized);
        }
        if (landed && Fraction == 0) Stroke = Vector3.zero;
    }

    void Land(Vector3 nose)
    {
        landed = true;
        Vector3 head = HeadCenter + nose * Forehead;
        foreach (var touched in Physics.OverlapSphere(head, Radius + ContactMargin,
                     Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            if (touched.GetComponentInParent<BreakableWall>() is BreakableWall wall && wall)
            {
                wall.Hit(nose);
                return;
            }
        TreeShake.Headbutt(head, nose);
        WheatField.Headbutt(head, nose);
    }
}
