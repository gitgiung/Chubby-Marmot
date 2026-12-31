using System.Collections.Generic;
using Unity.Collections;
using Unity.Netcode;
using Unity.Scripting.LifecycleManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

// Belly slam of the fully obese marmot (MarmotMovement.Weight 1; any marmot while TestAlwaysOn): Player/Attack (left mouse, gamepad west) on the ground or in a jump, nothing carried.
// It hops, hangs in the air for a moment and shoots down (from a jump: down at once), dust flies up; where it lands, every BreakableWall within reach takes one hit, as from a headbutt (the hit is shared with the other player there).
// A WeightPad it lands on goes down, and the wheat around it is mown (WheatField).
// A marmot that learned the headbutt cannot slam, so the two never share the click.
// shortcut: no slam animation clip, the body only hops and the jump pose plays; add a clip when the motion is decided.
// shortcut: added when a scene loads, like MarmotHeadbutt, so the marmot prefab stays untouched; put it on the prefab once that is free.
[RequireComponent(typeof(MarmotMovement), typeof(CharacterController))]
[DisallowMultipleComponent, DefaultExecutionOrder(1)] // after MarmotMovement, so its push down has the last word in a frame
public sealed partial class MarmotSlam : MonoBehaviour
{
    // Pop: the first step up in one frame. It must be more than the 0.2 m MarmotMovement pulls a walking marmot back down a stair.
    const float Pop = .3f, RiseSpeed = 3, RiseTime = .22f, HangEnd = .34f, DropSpeed = 14, Cooldown = .8f, Radius = .6f;
    static readonly bool TestAlwaysOn = true; // for testing: the slam works without being obese; set false when the obese marmot is in
    const string Message = "Slam.Dust.1";
    static readonly int Jump = Animator.StringToHash("Base Layer.Jump");
    [AutoStaticsCleanup] static NetworkManager network;
    [AutoStaticsCleanup] static ParticleSystem dust; // one for all marmots
    MarmotMovement movement;
    Animator animator;
    CharacterController motor;
    MarmotCamera orbit;
    InputAction attack;
    float started = -10;
    bool slamming, landed;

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
        animator = GetComponent<Animator>();
        orbit = FindAnyObjectByType<MarmotCamera>();
        attack = InputSystem.actions.FindAction("Player/Attack", true);
    }

    // Not on a ladder: there the marmot is off the ground too, but not in the jump pose.
    bool InJump => !movement.OnGround && (animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0) : animator.GetCurrentAnimatorStateInfo(0)).fullPathHash == Jump;

    void Update()
    {
        var manager = NetworkManager.Singleton;
        if (manager != network && manager && manager.IsListening)
        {
            network = manager;
            manager.CustomMessagingManager.RegisterNamedMessageHandler(Message, Receive);
        }
        // The other player's copy has its movement switched off.
        if (!movement.enabled || !motor.enabled || Time.deltaTime <= 0) return;
        float t = Time.time - started;
        // A click that only grabs the mouse for the camera is not a slam (same rule as the headbutt).
        if (!slamming && t >= Cooldown && (TestAlwaysOn || movement.Weight >= 1) && !movement.HasHeadbutt && (movement.OnGround || InJump) && !movement.WatchingLesson && !movement.IsEating &&
            !movement.HeldFood && attack.WasPressedThisFrame() &&
            (attack.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            started = movement.OnGround ? Time.time : Time.time - HangEnd; // in a jump: straight to the drop
            slamming = true;
            landed = false;
            if (movement.OnGround) motor.Move(Vector3.up * Pop);
            return;
        }
        if (!slamming) return;
        if (t < HangEnd)
        {
            // MarmotMovement pulls down by its own gravity all the while (about 1 + 15t m/s, its private verticalSpeed); without this it would sink instead of hang.
            float pull = 1 + 15 * t;
            motor.Move(Vector3.up * ((pull + RiseSpeed * Mathf.Max(0, 1 - t / RiseTime)) * Time.deltaTime));
        }
        else
        {
            bool hit = (motor.Move(Vector3.down * (DropSpeed * Time.deltaTime)) & CollisionFlags.Below) != 0;
            if (hit && !landed)
            {
                landed = true;
                Land();
            }
            // Keeps pushing after the hit: a slam early in a jump still has upward speed left in MarmotMovement and would bounce.
            if (movement.OnGround || t > 2) slamming = false;
        }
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
        WheatField.Slam(transform.position);
        Puff(transform.position);
        SendDust(transform.position);
    }

    // As TreeShake does it.
    static void SendDust(Vector3 at)
    {
        var manager = NetworkManager.Singleton;
        if (!manager || !manager.IsListening) return;
        using var writer = new FastBufferWriter(FastBufferWriter.GetWriteSize<Vector3>(), Allocator.Temp);
        writer.WriteValueSafe(at);
        if (!manager.IsServer) manager.CustomMessagingManager.SendNamedMessage(Message, NetworkManager.ServerClientId, writer);
        else foreach (ulong client in manager.ConnectedClientsIds)
            if (client != NetworkManager.ServerClientId) manager.CustomMessagingManager.SendNamedMessage(Message, client, writer);
    }

    static void Receive(ulong sender, FastBufferReader reader)
    {
        if (reader.Length - reader.Position != FastBufferWriter.GetWriteSize<Vector3>()) return;
        reader.ReadValueSafe(out Vector3 at);
        Puff(at);
    }

    // A low ring of dust that rolls outwards from under the belly.
    static void Puff(Vector3 at)
    {
        if (!dust) dust = MakeDust();
        const int Count = 26;
        for (int i = 0; i < Count; i++)
        {
            Vector3 away = Quaternion.Euler(0, (i + Random.value) * 360 / Count, 0) * Vector3.forward;
            dust.Emit(new ParticleSystem.EmitParams
            {
                position = at + away * .2f + Vector3.up * .1f,
                velocity = away * Random.Range(1.2f, 2.6f) + Vector3.up * Random.Range(.2f, .8f)
            }, 1);
        }
    }

    static ParticleSystem MakeDust()
    {
        var system = new GameObject("SlamDust").AddComponent<ParticleSystem>();
        var emission = system.emission; emission.enabled = false; // only Emit() above
        var shape = system.shape; shape.enabled = false;
        var main = system.main;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        main.startLifetime = new ParticleSystem.MinMaxCurve(.45f, .75f);
        main.startSize = new ParticleSystem.MinMaxCurve(.35f, .6f);
        main.startRotation = new ParticleSystem.MinMaxCurve(0, 2 * Mathf.PI);
        main.startColor = new ParticleSystem.MinMaxGradient(new Color(.66f, .53f, .38f, .6f), new Color(.55f, .43f, .3f, .6f)); // the dirt paths
        var drag = system.limitVelocityOverLifetime; drag.enabled = true; drag.dampen = 0; drag.drag = 3; drag.multiplyDragByParticleSize = false;
        var size = system.sizeOverLifetime; size.enabled = true;
        size.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.EaseInOut(0, .4f, 1, 1));
        var fade = system.colorOverLifetime; fade.enabled = true;
        var gradient = new Gradient();
        gradient.SetKeys(new[] { new GradientColorKey(Color.white, 0) }, new[] { new GradientAlphaKey(1, 0), new GradientAlphaKey(.8f, .4f), new GradientAlphaKey(0, 1) });
        fade.color = gradient;
        var draw = system.GetComponent<ParticleSystemRenderer>();
        draw.sharedMaterial = Resources.Load<Material>("SlamDust");
        draw.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        return system;
    }
}
