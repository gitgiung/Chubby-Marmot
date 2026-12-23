using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(CharacterController), typeof(Animator))]
[DisallowMultipleComponent]
public sealed class MarmotMovement : MonoBehaviour
{
    [SerializeField] Transform view;
    [SerializeField, Min(0)] float speed = 2.2f;
    [SerializeField, Min(0)] float turnSpeed = 720f;
    [SerializeField, Min(0)] float jumpHeight = 0.7f;
    [SerializeField, Min(0.1f)] float gravity = 15f;

    static readonly int Moving = Animator.StringToHash("Moving");
    static readonly int Jump = Animator.StringToHash("Base Layer.Jump");
    static readonly int Land = Animator.StringToHash("Base Layer.Land");
    static readonly int JumpPhase = Animator.StringToHash("JumpPhase");
    bool airborne;
    CharacterController motor;
    Animator animator;
    InputAction move, jump;
    Vector3 spawn;
    float verticalSpeed;
    float jumpUntil = -1f;

    void Awake()
    {
        motor = GetComponent<CharacterController>();
        animator = GetComponent<Animator>();
        spawn = transform.position;
        move = InputSystem.actions.FindAction("Player/Move", true);
        jump = InputSystem.actions.FindAction("Player/Jump", true);
    }

    void Update()
    {
        float dt = Time.deltaTime;
        if (dt <= 0 || !motor.enabled) return;
        Vector2 input = Vector2.ClampMagnitude(move.ReadValue<Vector2>(), 1f);
        Vector3 direction = Quaternion.Euler(0, view.eulerAngles.y, 0) *
            new Vector3(input.x, 0, input.y);
        // The imported Marmot08 faces local -X.
        if (direction.sqrMagnitude > 0.001f)
            transform.rotation = Quaternion.RotateTowards(transform.rotation,
                Quaternion.LookRotation(direction) * Quaternion.Euler(0, 90, 0), turnSpeed * dt);

        if (jump.WasPressedThisFrame()) jumpUntil = Time.time + 0.12f;
        if (motor.isGrounded)
        {
            verticalSpeed = -1f;
            if (Time.time <= jumpUntil)
            {
                verticalSpeed = Mathf.Sqrt(2f * gravity * jumpHeight);
                jumpUntil = -1f;
            }
        }

        float rise = (verticalSpeed - gravity * dt * 0.5f) * dt;
        verticalSpeed -= gravity * dt;
        var flags = motor.Move(speed * dt * direction + Vector3.up * rise);
        if ((flags & CollisionFlags.Above) != 0) verticalSpeed = Mathf.Min(0, verticalSpeed);
        animator.SetBool(Moving, motor.isGrounded && direction.sqrMagnitude > 0.001f);

        // Sample the in-place pose by vertical speed. The motor owns all travel.
        if (!motor.isGrounded)
        {
            float launchSpeed = Mathf.Sqrt(2f * gravity * jumpHeight);
            float phase = 0.5f - 0.5f * verticalSpeed / Mathf.Max(launchSpeed, 0.01f);
            animator.SetFloat(JumpPhase, Mathf.Clamp01(phase));
            if (!airborne) animator.CrossFadeInFixedTime(Jump, 0.045f, 0, 0f);
            airborne = true;
        }
        else if (airborne)
        {
            animator.CrossFadeInFixedTime(Land, 0.035f, 0, 0f);
            airborne = false;
        }

        // The test pasture has open edges.
        if (transform.position.y < spawn.y - 5f)
        {
            motor.enabled = false;
            transform.position = spawn;
            motor.enabled = true;
            verticalSpeed = 0;
            jumpUntil = -1f;
        }
    }
}
