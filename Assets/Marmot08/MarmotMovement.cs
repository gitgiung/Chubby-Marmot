using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(CharacterController), typeof(Animator))]
[DisallowMultipleComponent]
public sealed class MarmotMovement : MonoBehaviour
{
    [SerializeField] Transform view;
    [SerializeField, Min(0)] float speed = 2.2f;
    [SerializeField, Min(0)] float runSpeed = 3.6f;
    [SerializeField, Min(0)] float turnSpeed = 720f;
    [SerializeField, Min(0)] float jumpHeight = 0.7f;
    [SerializeField, Min(0.1f)] float gravity = 15f;
    [SerializeField, Min(0.5f)] float idleLookDelay = 4f;

    [SerializeField, Min(.1f)] float pickupReach = .76f;
    [SerializeField] Mesh nibbleMesh;
    SkinnedMeshRenderer body;
    Mesh originalMesh;
    AnimationClip meal;
    string foodName;
    float mealTime;
    public bool IsEating { get; private set; }
    static readonly int HoldFood = Animator.StringToHash("Base Layer.HoldFood");
    FoodCarry carry;
    public FoodPickup HeldFood => carry?.Held;
    public FoodPickup NearbyFood => carry?.Focus;

    static readonly int Moving = Animator.StringToHash("Moving");
    static readonly int Running = Animator.StringToHash("Running");
    static readonly int Run = Animator.StringToHash("Base Layer.Run");
    static readonly int Jump = Animator.StringToHash("Base Layer.Jump");
    static readonly int Land = Animator.StringToHash("Base Layer.Land");
    static readonly int JumpPhase = Animator.StringToHash("JumpPhase");
    static readonly int Idle = Animator.StringToHash("Base Layer.Idle");
    static readonly int Walk = Animator.StringToHash("Base Layer.Walk");
    static readonly int Rise = Animator.StringToHash("Base Layer.Rise");
    static readonly int Look = Animator.StringToHash("Base Layer.Look");
    static readonly int Lower = Animator.StringToHash("Base Layer.Lower");
    MarmotCamera orbit;
    float idleTime;
    bool manualScout;
    bool airborne;
    CharacterController motor;
    Animator animator;
    InputAction move, jump, scout, sprint, eat;
    Vector3 spawn;
    float verticalSpeed;
    float jumpUntil = -1f;

    void Awake()
    {
        motor = GetComponent<CharacterController>();
        animator = GetComponent<Animator>();
        // Carry anchors must be evaluated even if the body is outside the camera frustum.
        animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        carry = new FoodCarry(transform);
        body = GetComponentInChildren<SkinnedMeshRenderer>();
        eat = InputSystem.actions.FindAction("Player/Attack", true);
        spawn = transform.position;
        move = InputSystem.actions.FindAction("Player/Move", true);
        sprint = InputSystem.actions.FindAction("Player/Sprint", true);
        jump = InputSystem.actions.FindAction("Player/Jump", true);
        scout = InputSystem.actions.FindAction("UI/RightClick", true);
        orbit = view.GetComponent<MarmotCamera>();
    }

    void Update()
    {
        float dt = Time.deltaTime;
        if (dt <= 0 || !motor.enabled) return;
        if (!IsEating && HeldFood && motor.isGrounded && HeldFood.EatingClip &&
            body && nibbleMesh && eat.WasPressedThisFrame() &&
            (eat.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            IsEating = true;
            jumpUntil = -1f;
        }
        Vector2 input = IsEating ? Vector2.zero : Vector2.ClampMagnitude(move.ReadValue<Vector2>(), 1f);
        Vector3 direction = Quaternion.Euler(0, view.eulerAngles.y, 0) *
            new Vector3(input.x, 0, input.y);
        // The imported Marmot08 faces local -X.
        if (direction.sqrMagnitude > 0.001f)
            transform.rotation = Quaternion.RotateTowards(transform.rotation,
                Quaternion.LookRotation(direction) * Quaternion.Euler(0, 90, 0), turnSpeed * dt);

        if (!IsEating && jump.WasPressedThisFrame()) jumpUntil = Time.time + 0.12f;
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
        bool sprinting = sprint.IsPressed();
        float moveSpeed = sprinting ? runSpeed : speed;
        var flags = motor.Move(moveSpeed * dt * direction + Vector3.up * rise);
        if ((flags & CollisionFlags.Above) != 0) verticalSpeed = Mathf.Min(0, verticalSpeed);
        bool moving = motor.isGrounded && direction.sqrMagnitude > 0.001f;
        animator.SetBool(Moving, moving);
        animator.SetBool(Running, moving && sprinting);
        if (!IsEating)
        {
            bool wasCarrying = HeldFood;
            carry.Update(motor.isGrounded, pickupReach);
            if (wasCarrying && !HeldFood) manualScout = true;
        }
        if (!meal) UpdateScouting(moving, sprinting, dt);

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

    void OnDisable()
    {
        carry?.ClearFocus();
        if (IsEating) EndMeal();
    }

    void LateUpdate()
    {
        if (meal)
        {
            // Sample the looping demo only once, after the Animator and instead of carry IK.
            mealTime += Time.deltaTime;
            if (mealTime < meal.length) meal.SampleAnimation(gameObject, mealTime);
            if (HeldFood && mealTime >= 112f / meal.frameRate) carry.Consume();
            if (mealTime >= meal.length) EndMeal();
            return;
        }
        if (!HeldFood)
        {
            IsEating = false;
            return;
        }
        var state = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        carry.LateUpdate(state.fullPathHash == HoldFood);
        // A request while running first uses the normal mouth-to-paws transition.
        if (!IsEating || animator.IsInTransition(0) || state.fullPathHash != HoldFood) return;
        meal = HeldFood.EatingClip;
        mealTime = 0;
        foodName = HeldFood.name;
        HeldFood.name = HeldFood.EatingRoot;
        originalMesh = body.sharedMesh;
        body.sharedMesh = nibbleMesh;
        meal.SampleAnimation(gameObject, 0);
    }

    void EndMeal()
    {
        IsEating = false;
        if (!meal) return;
        if (HeldFood)
        {
            // Interrupted before the last bite. Restore the whole item for carrying.
            meal.SampleAnimation(gameObject, 0);
            HeldFood.name = foodName;
        }
        if (body) body.sharedMesh = originalMesh;
        meal = null;
        if (!HeldFood && animator.isActiveAndEnabled)
            animator.CrossFadeInFixedTime(Lower, .16f, 0, 0f);
    }

    void UpdateScouting(bool moving, bool sprinting, float dt)
    {
        var state = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        int id = state.fullPathHash;
        bool standing = id == Rise || id == Look || id == Lower || id == HoldFood;
        bool available = motor.isGrounded && !moving && !airborne;
        bool held = available && !HeldFood && orbit && orbit.MouseLookActive && scout.IsPressed();
        bool released = manualScout && !held;
        manualScout = held;
        idleTime = available && id == Idle && !held ? idleTime + dt : 0f;

        if (orbit)
        {
            float goal = held && (standing || id == Idle) ? 1f : 0f;
            orbit.ScoutAmount = Mathf.MoveTowards(orbit.ScoutAmount, goal,
                dt * (available ? 1.2f : 6f));
        }

        if (!available)
        {
            if (moving && standing) animator.CrossFadeInFixedTime(sprinting ? Run : Walk, 0.1f, 0, 0f);
            return;
        }

        if (HeldFood)
        {
            idleTime = 0;
            if ((id == Rise && state.normalizedTime >= .75f) || id == Look)
                animator.CrossFadeInFixedTime(HoldFood, .2f, 0, 0f);
            else if (id != HoldFood && id != Rise && id != Land)
                animator.CrossFadeInFixedTime(Rise, .1f, 0, 0f);
            return;
        }
        if (id == HoldFood)
        {
            animator.CrossFadeInFixedTime(Lower, .16f, 0, 0f);
            return;
        }
        if (id == Idle && (held || idleTime >= idleLookDelay))
        {
            idleTime = 0;
            animator.CrossFadeInFixedTime(Rise, 0.06f, 0, 0f);
        }
        else if ((id == Rise && released) || (id == Lower && held))
        {
            // Mirror partial poses, but never start beyond the 0.96 exit time.
            float offset = 1f - Mathf.Clamp01(state.normalizedTime);
            int next = id == Rise ? Lower : Rise;
            if (offset > 0.85f)
                animator.CrossFadeInFixedTime(id == Rise ? Idle : Look, 0.08f, 0, 0f);
            else
                animator.CrossFade(next, 0.04f, 0, offset);
        }
        else if (id == Look && !held && (released || state.normalizedTime >= 1f))
            animator.CrossFadeInFixedTime(Lower, 0.12f, 0, 0f);
    }
}
