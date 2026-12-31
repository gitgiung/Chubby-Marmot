using UnityEngine;
using UnityEngine.InputSystem;

// Headbutt: a short lunge on Player/Attack (left mouse, gamepad west) while nothing is carried. It hits a BreakableWall in front of the nose, or else shakes a tree of the terrain there (TreeShake) and mows the wheat there (WheatField).
// Locked until the marmot has watched the whole lesson at the trainer (HeadbuttLesson sets HasHeadbutt).
// shortcut: the body only lunges, there is no headbutt animation clip and the other player does not see a pose; add a clip when the motion is decided.
[RequireComponent(typeof(MarmotMovement), typeof(CharacterController))]
[DisallowMultipleComponent]
public sealed class MarmotHeadbutt : MonoBehaviour
{
    const float Lunge = .35f, Duration = .12f, Cooldown = .6f, Reach = .42f; // Reach: middle of the marmot to its nose, as in MarmotMovement
    MarmotMovement movement;
    CharacterController motor;
    MarmotCamera orbit;
    InputAction attack;
    float started = -10;
    bool landed = true;

    void Awake()
    {
        movement = GetComponent<MarmotMovement>();
        motor = GetComponent<CharacterController>();
        orbit = FindAnyObjectByType<MarmotCamera>();
        attack = InputSystem.actions.FindAction("Player/Attack", true);
    }

    void Update()
    {
        // The other player's copy has its movement switched off.
        if (!movement.enabled || !motor.enabled || Time.deltaTime <= 0) return;
        float t = Time.time - started;
        // A click that only grabs the mouse for the camera is not a headbutt (same rule as eating).
        if (t >= Cooldown && movement.HasHeadbutt && movement.OnGround && !movement.IsEating && !movement.HeldFood && attack.WasPressedThisFrame() &&
            (attack.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            started = Time.time;
            landed = false;
            t = 0;
        }
        Vector3 nose = -transform.right; // Marmot08 faces local -X
        float step = Lunge / Duration * Time.deltaTime;
        if (t < Duration) motor.Move(nose * step);
        else if (t < 2 * Duration)
        {
            if (!landed) Land(nose);
            motor.Move(-nose * step);
        }
    }

    void Land(Vector3 nose)
    {
        landed = true;
        Vector3 head = transform.TransformPoint(motor.center) + nose * Reach;
        foreach (var touched in Physics.OverlapSphere(head, .25f))
            if (touched.GetComponentInParent<BreakableWall>() is BreakableWall wall && wall)
            {
                wall.Hit(nose);
                return;
            }
        TreeShake.Headbutt(head, nose);
        WheatField.Headbutt(head, nose);
    }
}
