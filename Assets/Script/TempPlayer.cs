using UnityEngine;
using UnityEngine.InputSystem;

// Temporary third-person marmot: Move walks relative to the camera, Look orbits the camera.
// Uses the scene's Main Camera and the project's InputSystem_Actions.
// A CharacterController does not push Rigidbodies by itself, so this script pushes what it walks into (PhysicsDoor).
[RequireComponent(typeof(CharacterController))]
public sealed class TempPlayer : MonoBehaviour
{
    [SerializeField, Min(0)] float speed = 1.2f;
    [SerializeField, Min(0)] float turnSpeed = 540f;
    [Tooltip("how hard it pushes doors; lower = the door gives way more slowly")]
    [SerializeField, Range(0.05f, 1)] float push = 0.2f;
    [Header("Camera")]
    [SerializeField, Min(0.1f)] float distance = 2.2f;
    [SerializeField, Min(0)] float lookHeight = 0.4f;
    [Tooltip("degrees per mouse pixel")]
    [SerializeField, Min(0)] float sensitivity = 0.12f;

    static readonly int Speed = Animator.StringToHash("Speed");

    InputAction move, look;
    CharacterController controller;
    Animator animator;
    Transform cam;
    float yaw, pitch = 15f, fall;
    Vector3 walk;

    Rigidbody pushed;
    Vector3 pushPoint, pushDirection;

    void Awake()
    {
        controller = GetComponent<CharacterController>();
        animator = GetComponentInChildren<Animator>();
        cam = Camera.main.transform;
        move = InputSystem.actions.FindAction("Player/Move", true);
        look = InputSystem.actions.FindAction("Player/Look", true);
        yaw = transform.eulerAngles.y;
    }

    void OnEnable()
    {
        move.Enable();
        look.Enable();
        Cursor.lockState = CursorLockMode.Locked;
    }

    void OnDisable() => Cursor.lockState = CursorLockMode.None;

    void Update()
    {
        Vector2 input = Vector2.ClampMagnitude(move.ReadValue<Vector2>(), 1f);
        walk = Quaternion.Euler(0, yaw, 0) * new Vector3(input.x, 0, input.y) * speed;
        if (walk.sqrMagnitude > 0.0001f)
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(walk), turnSpeed * Time.deltaTime);

        fall = controller.isGrounded ? -1f : fall + Physics.gravity.y * Time.deltaTime; // -1 keeps it on slopes
        // An open door pressed against the marmot lifts it a little every frame, up to the top of the door.
        // So going up only counts with ground right under the feet, and a door is not ground.
        float height = transform.position.y;
        controller.Move((walk + Vector3.up * fall) * Time.deltaTime);
        if (transform.position.y > height && !OnGround())
        {
            controller.enabled = false; // a CharacterController overrides position changes while enabled
            transform.position = new Vector3(transform.position.x, height, transform.position.z);
            controller.enabled = true;
        }
        animator.SetFloat(Speed, walk.magnitude);
    }

    bool OnGround()
    {
        const float reach = 0.15f; // slopes and steps leave a small gap under the middle of the body
        Vector3 middle = transform.TransformPoint(controller.center);
        foreach (RaycastHit hit in Physics.RaycastAll(middle, Vector3.down, controller.center.y + reach, ~0, QueryTriggerInteraction.Ignore))
            if (hit.collider != controller && !hit.collider.TryGetComponent(out PhysicsDoor _)) return true;
        return false;
    }

    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        Vector3 into = Vector3.ProjectOnPlane(-hit.normal, Vector3.up);
        if (!hit.rigidbody || hit.rigidbody.isKinematic || into.sqrMagnitude < 0.01f) return;
        pushed = hit.rigidbody;
        pushPoint = hit.point;
        pushDirection = into.normalized;
    }

    // Once per physics step, not per frame, so the push is the same at every frame rate.
    // It only works up to walking speed: walk slowly, the door opens slowly.
    void FixedUpdate()
    {
        if (!pushed) return;
        float missing = Vector3.Dot(walk - pushed.GetPointVelocity(pushPoint), pushDirection);
        if (missing > 0) pushed.AddForceAtPosition(pushDirection * missing * push * pushed.mass, pushPoint, ForceMode.Impulse);
        pushed = null;
    }

    void LateUpdate()
    {
        // shortcut: per-frame delta fits a mouse, a gamepad stick turns slowly; scale by time when gamepads matter
        Vector2 turn = look.ReadValue<Vector2>() * sensitivity;
        yaw += turn.x;
        pitch = Mathf.Clamp(pitch - turn.y, -5f, 70f);

        Quaternion view = Quaternion.Euler(pitch, yaw, 0);
        Vector3 target = transform.position + Vector3.up * lookHeight;
        Vector3 position = target - view * Vector3.forward * distance;
        if (Physics.Linecast(target, position, out RaycastHit hit, ~0, QueryTriggerInteraction.Ignore))
            position = Vector3.Lerp(target, hit.point, 0.9f);
        cam.SetPositionAndRotation(position, view);
    }
}
