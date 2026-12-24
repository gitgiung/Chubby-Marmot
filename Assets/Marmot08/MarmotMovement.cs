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
    [SerializeField, Min(0)] float climbSpeed = 1.2f;
    [Tooltip("how hard it pushes doors; lower = the door gives way more slowly")]
    [SerializeField, Range(0.05f, 1)] float push = 0.2f;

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
    bool grounded;
    Vector3 walk;
    float ladderFrom; // no holding on before this time, so a jump gets off the ladder
    static readonly Collider[] near = new Collider[16];
    Rigidbody pushed;
    Vector3 pushPoint, pushDirection;
    Vector3 slip; // away from a ledge too narrow to stand on
    Vector3 ground = Vector3.up; // normal of what it stands on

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
        if (!IsEating && HeldFood && grounded && HeldFood.EatingClip &&
            body && nibbleMesh && eat.WasPressedThisFrame() &&
            (eat.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            IsEating = true;
            jumpUntil = -1f;
        }
        Vector2 input = IsEating ? Vector2.zero : Vector2.ClampMagnitude(move.ReadValue<Vector2>(), 1f);
        Vector3 direction = Quaternion.Euler(0, view.eulerAngles.y, 0) *
            new Vector3(input.x, 0, input.y);
        Ladder ladder = FindLadder();
        // Walking away from its foot is plain walking (leaning ladders also count as ground, so the height decides).
        if (ladder && grounded && transform.position.y < ladder.Bottom + 0.5f &&
            Vector3.Dot(direction, ladder.transform.forward) < 0.5f) ladder = null;
        Vector3 facing = ladder ? Vector3.ProjectOnPlane(ladder.transform.forward, Vector3.up) : direction;
        // The imported Marmot08 faces local -X.
        if (facing.sqrMagnitude > 0.001f)
            transform.rotation = Quaternion.RotateTowards(transform.rotation,
                Quaternion.LookRotation(facing) * Quaternion.Euler(0, 90, 0), turnSpeed * dt);

        if (!IsEating && jump.WasPressedThisFrame()) jumpUntil = Time.time + 0.12f;
        if (grounded || ladder)
        {
            verticalSpeed = -1f;
            if (Time.time <= jumpUntil)
            {
                verticalSpeed = Mathf.Sqrt(2f * gravity * jumpHeight);
                jumpUntil = -1f;
                ladder = null;
                ladderFrom = Time.time + 0.4f;
            }
        }

        float rise = (verticalSpeed - gravity * dt * 0.5f) * dt;
        verticalSpeed -= gravity * dt;
        bool sprinting = sprint.IsPressed();
        float moveSpeed = sprinting ? runSpeed : speed;
        walk = moveSpeed * direction;
        // As fast along a slope as on the flat, or steep stairs are climbed nearly twice as fast.
        if (grounded) walk *= Mathf.Cos(Mathf.Atan(Vector3.Dot(ground, walk.normalized) / ground.y));
        if (slip != Vector3.zero) walk = Vector3.ProjectOnPlane(walk, slip) + slip;
        walk = KeepHeadOut(walk);
        slip = Vector3.zero;
        if (ladder)
        {
            // Towards the ladder is up, away is down, sideways is sideways. Without input it holds on.
            Vector3 climb = climbSpeed * (ladder.transform.up * Vector3.Dot(direction, facing.normalized) +
                ladder.transform.right * Vector3.Dot(direction, ladder.transform.right));
            walk = Vector3.ProjectOnPlane(climb, Vector3.up);
            rise = climb.y * dt;
            verticalSpeed = 0;
        }
        // An open door pressed against the marmot lifts it a little every frame, up to the top of the door.
        // So it may only go up as far as a jump or real ground takes it, and a door is not ground.
        bool walking = grounded && !ladder && verticalSpeed < 0;
        float highest = transform.position.y + Mathf.Max(0, rise);
        var flags = motor.Move(walk * dt + Vector3.up * rise);
        if (transform.position.y > highest + 0.001f &&
            transform.position.y > (highest = Mathf.Max(highest, GroundHeight(0.96f))) + 0.001f)
        {
            motor.enabled = false; // a CharacterController overrides position changes while enabled
            transform.position = new Vector3(transform.position.x, highest, transform.position.z);
            motor.enabled = true; // this clears isGrounded, so grounded keeps its last value
        }
        else grounded = motor.isGrounded;
        // Down a stair it follows the steps instead of falling along them.
        if (walking && !grounded && GroundHeight(0.7f) > transform.position.y - 0.2f)
        {
            motor.Move(Vector3.down * 0.2f);
            grounded = motor.isGrounded;
        }
        // Stones stick out of the walls a little: touching one is not standing on it, or the marmot hangs there and jumps up the wall.
        if (GroundHeight(0.7f) < transform.position.y - 0.06f) grounded = false;
        else slip = Vector3.zero;
        if ((flags & CollisionFlags.Above) != 0) verticalSpeed = Mathf.Min(0, verticalSpeed);
        bool moving = (grounded || ladder) && direction.sqrMagnitude > 0.001f;
        animator.SetBool(Moving, moving);
        animator.SetBool(Running, moving && sprinting);
        if (!IsEating)
        {
            bool wasCarrying = HeldFood;
            carry.Update(grounded, pickupReach);
            if (wasCarrying && !HeldFood) manualScout = true;
        }
        if (!meal) UpdateScouting(moving, sprinting, dt);

        // Sample the in-place pose by vertical speed. The motor owns all travel.
        if (!grounded && !ladder)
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

    Ladder FindLadder()
    {
        if (Time.time < ladderFrom) return null;
        float radius = motor.radius * transform.lossyScale.y;
        Vector3 foot = transform.TransformPoint(motor.center) + Vector3.down * (motor.height * transform.lossyScale.y * 0.5f - radius);
        int count = Physics.OverlapSphereNonAlloc(foot, radius + 0.1f, near, Physics.IgnoreRaycastLayer);
        for (int i = 0; i < count; i++)
            if (near[i].TryGetComponent(out Ladder ladder) && ladder.Holds(foot, radius)) return ladder;
        return null;
    }

    // How high the feet stand on whatever is below, doors not counted.
    float GroundHeight(float slim)
    {
        float ground = float.NegativeInfinity;
        float radius = motor.radius * transform.lossyScale.y * slim; // slimmer, so walls beside it do not count
        Vector3 middle = transform.TransformPoint(motor.center);
        foreach (var hit in Physics.SphereCastAll(middle, radius, Vector3.down, motor.height, ~0, QueryTriggerInteraction.Ignore))
            if (hit.distance > 0 && hit.collider != motor && !hit.collider.TryGetComponent(out PhysicsDoor _))
                ground = Mathf.Max(ground, middle.y - hit.distance - radius + motor.skinWidth + 0.01f);
        return ground;
    }

    // The head reaches further forward than the round collider, so walls stop it separately. Doors are pushed and ladders climbed, so they do not.
    Vector3 KeepHeadOut(Vector3 wanted)
    {
        const float Size = 0.1f, Reach = 0.42f; // from the middle of the marmot to its nose
        Vector3 nose = -transform.right, middle = transform.TransformPoint(motor.center);
        if (!Physics.SphereCast(middle, Size, nose, out var hit, Reach - Size, ~0, QueryTriggerInteraction.Ignore) ||
            hit.rigidbody || hit.collider.TryGetComponent(out Ladder _) || Mathf.Abs(hit.normal.y) > 0.5f ||
            !Physics.Raycast(transform.position + Vector3.up * 0.15f, nose, Reach + 0.1f, ~0, QueryTriggerInteraction.Ignore)) return wanted; // nothing lower down: the edge of a ceiling over a stair
        Vector3 away = Vector3.ProjectOnPlane(hit.normal, Vector3.up).normalized;
        if (Vector3.Dot(wanted, away) < 0) wanted = Vector3.ProjectOnPlane(wanted, away);
        return wanted + away * Mathf.Min(1f, (Reach - Size - hit.distance) * 10f);
    }

    // A CharacterController does not push Rigidbodies by itself, so it pushes what it walks into (PhysicsDoor).
    void OnControllerColliderHit(ControllerColliderHit hit)
    {
        if (hit.normal.y > 0.5f) ground = hit.normal;
        if (hit.normal.y > 0.01f && hit.point.y < transform.position.y + motor.radius)
            slip = Vector3.ProjectOnPlane(transform.position - hit.point, Vector3.up).normalized;
        Vector3 into = Vector3.ProjectOnPlane(-hit.normal, Vector3.up);
        if (!hit.rigidbody || hit.rigidbody.isKinematic || into.sqrMagnitude < 0.01f) return;
        pushed = hit.rigidbody;
        pushPoint = hit.point;
        pushDirection = into.normalized;
    }

    // Once per physics step, not per frame, so the push is the same at every frame rate.
    void FixedUpdate()
    {
        if (!pushed) return;
        float missing = Vector3.Dot(walk - pushed.GetPointVelocity(pushPoint), pushDirection);
        if (missing > 0) pushed.AddForceAtPosition(pushDirection * missing * push * pushed.mass, pushPoint, ForceMode.Impulse);
        pushed = null;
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
        bool available = grounded && !moving && !airborne;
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
