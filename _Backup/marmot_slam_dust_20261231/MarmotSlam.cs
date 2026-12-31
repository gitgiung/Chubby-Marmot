using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

// Belly slam of the fully obese marmot (MarmotMovement.Weight 1; any marmot while TestAlwaysOn): Player/Attack (left mouse, gamepad west) on the ground, nothing carried.
// It hops, hangs in the air for a moment and shoots down; where it lands, every BreakableWall within reach takes one hit, as from a headbutt (the hit is shared with the other player there).
// A WeightPad it lands on goes down.
// A marmot that learned the headbutt cannot slam, so the two never share the click.
// shortcut: no slam animation clip, the body only hops and the jump pose plays; add a clip when the motion is decided.
// shortcut: added when a scene loads, like MarmotHeadbutt, so the marmot prefab stays untouched; put it on the prefab once that is free.
[RequireComponent(typeof(MarmotMovement), typeof(CharacterController))]
[DisallowMultipleComponent]
public sealed class MarmotSlam : MonoBehaviour
{
    // Pop: the first step up in one frame. It must be more than the 0.2 m MarmotMovement pulls a walking marmot back down a stair.
    const float Pop = .3f, RiseSpeed = 3, RiseTime = .22f, HangEnd = .34f, DropSpeed = 14, Cooldown = .8f, Radius = .6f;
    static readonly bool TestAlwaysOn = true; // for testing: the slam works without being obese; set false when the obese marmot is in
    MarmotMovement movement;
    CharacterController motor;
    MarmotCamera orbit;
    InputAction attack;
    float started = -10;
    bool slamming;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Watch() => SceneManager.sceneLoaded += (_, _) =>
    {
        foreach (var marmot in FindObjectsByType<MarmotMovement>())
            if (!marmot.GetComponent<MarmotSlam>()) marmot.gameObject.AddComponent<MarmotSlam>();
    };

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
        // A click that only grabs the mouse for the camera is not a slam (same rule as the headbutt).
        if (!slamming && t >= Cooldown && (TestAlwaysOn || movement.Weight >= 1) && !movement.HasHeadbutt && movement.OnGround && !movement.WatchingLesson && !movement.IsEating &&
            !movement.HeldFood && attack.WasPressedThisFrame() &&
            (attack.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            started = Time.time;
            slamming = true;
            motor.Move(Vector3.up * Pop);
            return;
        }
        if (!slamming) return;
        if (t < HangEnd)
        {
            // MarmotMovement pulls down by its own gravity all the while (about 1 + 15t m/s, its private verticalSpeed); without this it would sink instead of hang.
            float pull = 1 + 15 * t;
            motor.Move(Vector3.up * ((pull + RiseSpeed * Mathf.Max(0, 1 - t / RiseTime)) * Time.deltaTime));
        }
        else if (movement.OnGround || t > 2)
        {
            slamming = false;
            if (movement.OnGround) Land();
        }
        else motor.Move(Vector3.down * (DropSpeed * Time.deltaTime));
    }

    void Land()
    {
        var done = new HashSet<BreakableWall>();
        foreach (var touched in Physics.OverlapSphere(transform.position, Radius))
            if (touched.GetComponentInParent<BreakableWall>() is BreakableWall wall && wall && done.Add(wall))
            {
                // Pieces fly away from the marmot; right on top of the thing, they go where the nose points (Marmot08 faces local -X).
                Vector3 away = Vector3.ProjectOnPlane(touched.bounds.center - transform.position, Vector3.up);
                wall.Hit(away.sqrMagnitude > .01f ? away : -transform.right);
            }
        WeightPad.Slam(movement);
    }
}
