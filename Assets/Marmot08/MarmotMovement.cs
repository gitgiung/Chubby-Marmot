using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(CharacterController), typeof(Animator))]
[DisallowMultipleComponent]
public sealed class MarmotMovement : MonoBehaviour
{
    [SerializeField] Transform view;
    [SerializeField, Min(0)] float speed = 2.2f;
    [SerializeField, Min(0)] float runSpeed = 3.6f;
    // 0.256 model units per 16-frame stroke at 30 fps, scaled by 0.67.
    [SerializeField, Min(0)] float crawlSpeed = .322f;
    [SerializeField, Min(0)] float turnSpeed = 720f;
    [SerializeField, Min(0)] float jumpHeight = 0.7f;
    [SerializeField, Min(0.1f)] float gravity = 15f;
    [SerializeField, Min(0.5f)] float idleLookDelay = 4f;
    [SerializeField, Min(0)] float climbSpeed = 1.2f;
    [Tooltip("how hard it pushes doors; lower = the door gives way more slowly")]
    [SerializeField, Range(0.05f, 1)] float push = 0.2f;

    [SerializeField, Min(.1f)] float pickupReach = .76f;
    [SerializeField] CatWheel wheel;
    [SerializeField] WheatSeeds seeds;
    internal WheatSeeds Seeds => seeds;
    public int SeedCount => !seeds ? 0 : FoodSession?.Replica == this ? seeds.PeerCount : seeds.Count;
    internal CatWheel Wheel => wheel;
    internal double Clock => FoodSession?.Now ?? Time.timeAsDouble;
    public float Weight { get; private set; }
    public bool Riding { get; private set; }
    public bool HasHeadbutt { get; internal set; }
    public bool HasGluttony { get; internal set; }
    internal GluttonyLesson GluttonyTeacher { private get; set; }
    internal MarmotHeadbutt HeadbuttMotor { get; set; }
    internal bool WatchingLesson { get; private set; }

    internal void SetWatchingLesson(bool watching)
    {
        WatchingLesson = watching;
        if (orbit) orbit.WatchingLesson = watching;
        if (!watching) return;
        jumpUntil = -1f;
        pushed = null;
    }
    bool gaining, humanMeal, restoreMotor;
    InputAction interact;
    int obese, nibble;
    SkinnedMeshRenderer body;
    internal MarmotBackwear Backwear { get; private set; }
    internal MarmotFacewear Facewear { get; private set; }
    internal MarmotHeadwear Headwear { get; private set; }
    AnimationClip meal;
    string foodName;
    float mealTime;
    public bool IsEating { get; private set; }
    static readonly int HoldFood = Animator.StringToHash("Base Layer.HoldFood");
    FoodCarry carry;
    public FoodPickup HeldFood => chewing ? null : carry?.Held;
    public FoodPickup NearbyFood => carry?.Focus;

    static readonly int Moving = Animator.StringToHash("Moving");
    static readonly int Running = Animator.StringToHash("Running");
    static readonly int Run = Animator.StringToHash("Base Layer.Run");
    static readonly int Jump = Animator.StringToHash("Base Layer.Jump");
    static readonly int Land = Animator.StringToHash("Base Layer.Land");
    static readonly int JumpPhase = Animator.StringToHash("JumpPhase");
    static readonly int Idle = Animator.StringToHash("Base Layer.Idle");
    static readonly int Headbutt = Animator.StringToHash("Base Layer.Headbutt");
    static readonly int Walk = Animator.StringToHash("Base Layer.Walk");
    static readonly int Rise = Animator.StringToHash("Base Layer.Rise");
    static readonly int Look = Animator.StringToHash("Base Layer.Look");
    static readonly int Lower = Animator.StringToHash("Base Layer.Lower");
    static readonly int SplootDown = Animator.StringToHash("Base Layer.SplootDown");
    static readonly int Sploot = Animator.StringToHash("Base Layer.Sploot");
    static readonly int Crawl = Animator.StringToHash("Base Layer.Crawl");
    static readonly int SplootUp = Animator.StringToHash("Base Layer.SplootUp");
    MarmotCamera orbit;
    float idleTime;
    bool manualScout;
    bool airborne;
    CharacterController motor;
    // Local height of the rounded pose before the scene's uniform scale.
    const float SplootHeight = .254f;
    float normalHeight, normalRadius;
    Vector3 normalCenter;
    int rounded;
    Animator animator;
    InputAction move, jump, scout, sprint, eat, crouch;
    Vector3 spawn;
    internal PairFood FoodSession { get; set; }
    internal float PickupReach => pickupReach;
    internal bool OnGround => grounded;
    internal bool HoldingPose => animator.isActiveAndEnabled && !animator.IsInTransition(0)
        && animator.GetCurrentAnimatorStateInfo(0).fullPathHash == HoldFood;
    bool chewing;
    bool simulatedInput;
    bool AcceptInput => !WatchingLesson && (FoodSession == null || Application.isFocused || simulatedInput);

    internal void StartPair(Vector3 start, bool simulate)
    {
        simulatedInput = simulate;
        motor.enabled = false;
        transform.position = spawn = start;
        motor.enabled = true;
    }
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
        normalHeight = motor.height;
        normalRadius = motor.radius;
        normalCenter = motor.center;
        animator = GetComponent<Animator>();
        // Carry anchors must be evaluated even if the body is outside the camera frustum.
        animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
        carry = new FoodCarry(transform);
        body = GetComponentInChildren<SkinnedMeshRenderer>();
        Backwear = new MarmotBackwear(body);
        Facewear = new MarmotFacewear(body);
        Headwear = new MarmotHeadwear(body);
        rounded = body && body.sharedMesh ? body.sharedMesh.GetBlendShapeIndex("Rounded") : -1;
        obese = body && body.sharedMesh ? body.sharedMesh.GetBlendShapeIndex("Obese") : -1;
        nibble = body && body.sharedMesh ? body.sharedMesh.GetBlendShapeIndex("Nibble") : -1;
        interact = InputSystem.actions.FindAction("Player/Interact", true);
        eat = InputSystem.actions.FindAction("Player/Attack", true);
        spawn = transform.position;
        move = InputSystem.actions.FindAction("Player/Move", true);
        sprint = InputSystem.actions.FindAction("Player/Sprint", true);
        jump = InputSystem.actions.FindAction("Player/Jump", true);
        scout = InputSystem.actions.FindAction("UI/RightClick", true);
        crouch = InputSystem.actions.FindAction("Player/Crouch", true);
        orbit = view.GetComponent<MarmotCamera>();
    }

    Vector2 ReadMovement()
    {
        Vector2 input = move.ReadValue<Vector2>();
#if UNITY_EDITOR
        // Keep SampleScene controllable if the editor loses the Move action.
        if (input == Vector2.zero && Application.isFocused && Keyboard.current is Keyboard keys)
        {
            input.x = keys.dKey.ReadValue() - keys.aKey.ReadValue();
            input.y = keys.wKey.ReadValue() - keys.sKey.ReadValue();
        }
#endif
        return Vector2.ClampMagnitude(input, 1f);
    }

    void Update()
    {
        if (AcceptInput && Keyboard.current is Keyboard keys)
        {
            if (keys.hKey.wasPressedThisFrame) Headwear.Cycle(keys.shiftKey.isPressed, Weight);
            if (keys.bKey.wasPressedThisFrame) Backwear.Cycle(keys.shiftKey.isPressed, Weight);
            if (keys.fKey.wasPressedThisFrame) Facewear.Cycle(keys.shiftKey.isPressed, Weight);
        }
        float dt = Time.deltaTime;
        if (dt <= 0 || Riding || !motor.enabled) return;
        if (gaining)
        {
            SetWeight(Mathf.MoveTowards(Weight, 1, dt * 2));
            gaining = Weight < 1;
        }
        if (AcceptInput && !IsEating && HeldFood && grounded && HeldFood.EatingClip &&
            body && nibble >= 0 && eat.WasPressedThisFrame() &&
            (eat.activeControl?.device is not Mouse || (orbit && orbit.MouseLookActive)))
        {
            if (FoodSession != null) FoodSession.Request(HeldFood, PairFood.Action.Eat);
            else PrepareMeal();
        }
        Vector2 input = IsEating || !AcceptInput ? Vector2.zero : ReadMovement();
        Vector3 direction = Quaternion.Euler(0, view.eulerAngles.y, 0) *
            new Vector3(input.x, 0, input.y);
        bool blocked = motor.height < normalHeight && !CanRestoreCapsule();
        var pose = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        int id = pose.fullPathHash;
        bool low = blocked || id == SplootDown || id == Sploot || id == Crawl || id == SplootUp;
        if (!low && CanRide && AcceptInput && interact.WasPressedThisFrame())
        {
            if (FoodSession != null) FoodSession.RequestRide();
            else wheel.Begin(this, Clock);
            return;
        }
        Ladder ladder = low ? null : FindLadder();
        // Walking away from its foot is plain walking (leaning ladders also count as ground, so the height decides).
        if (ladder && grounded && transform.position.y < ladder.Bottom + 0.5f &&
            Vector3.Dot(direction, ladder.transform.forward) < 0.5f) ladder = null;
        Vector3 facing = ladder ? Vector3.ProjectOnPlane(ladder.transform.forward, Vector3.up) : direction;
        // The imported Marmot08 faces local -X.
        if (facing.sqrMagnitude > 0.001f)
            transform.rotation = Quaternion.RotateTowards(transform.rotation,
                Quaternion.LookRotation(facing) * Quaternion.Euler(0, 90, 0), turnSpeed * dt);

        bool obeseNow = Weight > 0f;
        float mobility = obeseNow ? .5f : 1f;
        // Height is proportional to the square of takeoff speed.
        float launchSpeed = Mathf.Sqrt(2f * gravity * jumpHeight * mobility);
        if (blocked) jumpUntil = -1f;
        else if (AcceptInput && !IsEating && jump.WasPressedThisFrame()) jumpUntil = Time.time + 0.12f;
        if (grounded || ladder)
        {
            verticalSpeed = -1f;
            if (Time.time <= jumpUntil)
            {
                verticalSpeed = launchSpeed;
                jumpUntil = -1f;
                ladder = null;
                ladderFrom = Time.time + 0.4f;
            }
        }

        float rise = (verticalSpeed - gravity * dt * 0.5f) * dt;
        verticalSpeed -= gravity * dt;
        bool sprinting = !obeseNow && !low && sprint.IsPressed();
        float moveSpeed = (low ? crawlSpeed : sprinting ? runSpeed : speed) * mobility;
        if (id == SplootDown || id == SplootUp) moveSpeed = 0f;
        walk = moveSpeed * direction;
        // As fast along a slope as on the flat, or steep stairs are climbed nearly twice as fast.
        if (grounded) walk *= Mathf.Cos(Mathf.Atan(Vector3.Dot(ground, walk.normalized) / ground.y));
        if (slip != Vector3.zero) walk = Vector3.ProjectOnPlane(walk, slip) + slip;
        walk = KeepHeadOut(walk);
        slip = Vector3.zero;
        if (ladder)
        {
            // Towards the ladder is up, away is down, sideways is sideways. Without input it holds on.
            Vector3 climb = climbSpeed * mobility * (ladder.transform.up * Vector3.Dot(direction, facing.normalized) +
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
        bool moving = !low && (grounded || ladder) && direction.sqrMagnitude > 0.001f;
        animator.SetBool(Moving, moving);
        animator.SetBool(Running, moving && sprinting);
        if (!IsEating && AcceptInput)
        {
            bool wasCarrying = HeldFood;
            carry.Update(grounded && !blocked, pickupReach, FoodSession);
            if (wasCarrying && !HeldFood) manualScout = true;
        }
        if (low && grounded && (!HeldFood || blocked))
        {
            UpdateCrawl(pose, direction.sqrMagnitude > .001f, blocked);
            return;
        }
        if (!meal) UpdateScouting(moving, sprinting, ladder, dt);

        // Sample the in-place pose by vertical speed. The motor owns all travel.
        if (!grounded && !ladder)
        {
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

    bool CanRestoreCapsule()
    {
        float scale = transform.lossyScale.y;
        Vector3 center = transform.TransformPoint(normalCenter);
        Vector3 axis = Vector3.up * ((normalHeight * .5f - normalRadius) * scale);
        float radius = normalRadius * scale;
        int count = Physics.OverlapCapsuleNonAlloc(center - axis, center + axis, radius - .002f,
            near, ~0, QueryTriggerInteraction.Ignore);
        if (count == near.Length) return false;
        for (int i = 0; i < count; i++)
        {
            var other = near[i];
            if (other == motor || other.transform.IsChildOf(transform) ||
                Physics.GetIgnoreLayerCollision(gameObject.layer, other.gameObject.layer) ||
                Physics.GetIgnoreCollision(motor, other)) continue;
            return false;
        }
        return true;
    }

    void FitCapsule(float depth)
    {
        float height = Mathf.Lerp(normalHeight, SplootHeight, depth);
        if (Mathf.Approximately(motor.height, height)) return;
        // A vertical capsule cannot be shorter than its diameter. Shrink the radius first.
        float radius = Mathf.Min(normalRadius, height * .5f);
        if (radius < motor.radius) motor.radius = radius;
        motor.height = height;
        if (radius > motor.radius) motor.radius = radius;
        motor.center = normalCenter + Vector3.up * ((height - normalHeight) * .5f);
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
        const float Size = 0.1f;
        // The tucked head is shorter. Do not push the motor back during its own stroke.
        float reach = HeadbuttMotor && HeadbuttMotor.Fraction > 0 ? MarmotHeadbutt.Reach : .42f;
        Vector3 nose = -transform.right, middle = transform.TransformPoint(motor.center);
        if (!Physics.SphereCast(middle, Size, nose, out var hit, reach - Size, ~0, QueryTriggerInteraction.Ignore) ||
            hit.rigidbody || hit.collider.TryGetComponent(out Ladder _) || Mathf.Abs(hit.normal.y) > 0.5f ||
            !Physics.Raycast(transform.position + Vector3.up * 0.15f, nose, reach + 0.1f, ~0, QueryTriggerInteraction.Ignore)) return wanted; // nothing lower down: the edge of a ceiling over a stair
        Vector3 away = Vector3.ProjectOnPlane(hit.normal, Vector3.up).normalized;
        if (Vector3.Dot(wanted, away) < 0) wanted = Vector3.ProjectOnPlane(wanted, away);
        return wanted + away * Mathf.Min(1f, (reach - Size - hit.distance) * 10f);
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

    internal void MoveHeadbutt(Vector3 step)
    {
        // A second, horizontal Move also reports floor contacts. Only the main
        // movement pass checks for ground and can decide whether a ledge slips.
        var ledgeSlip = slip;
        motor.Move(step);
        slip = ledgeSlip;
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
        if (Riding && !gameObject.activeInHierarchy && wheel && wheel.Rider == this) wheel.Finish(false);
        if (motor && normalHeight > 0) FitCapsule(0);
        if (animator) animator.speed = 1f;
        carry?.ClearFocus();
        if (IsEating && FoodSession == null) EndMeal();
    }

    internal void PrepareMeal()
    {
        IsEating = true;
        jumpUntil = -1f;
    }

    internal void TakeFood(FoodPickup food) => carry.Take(food);

    internal void ReleaseFood(Vector3 point)
    {
        bool finished = chewing;
        chewing = false;
        if (finished) carry.Held.gameObject.SetActive(true);
        if (IsEating) EndMeal();
        carry.Drop(point);
        if (finished && animator.isActiveAndEnabled) animator.CrossFadeInFixedTime(Lower, .16f, 0, 0f);
    }

    // Called for both the owner and the input-disabled replica, even with the Steam overlay open.
    internal void ShowFood(float elapsed, bool consumed)
    {
        if (!gameObject.activeInHierarchy) return;
        if (!IsEating || elapsed < 0)
        {
            PoseFood();
            return;
        }
        if (!meal) StartMeal();
        chewing = consumed;
        mealTime = Mathf.Clamp(elapsed, 0, meal.length - .001f);
        meal.SampleAnimation(gameObject, mealTime);
        if (consumed) carry.Held.gameObject.SetActive(false);
    }

    void PoseFood()
    {
        var state = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        carry.LateUpdate(state.fullPathHash == HoldFood, animator.GetBool(Moving));
        if (HoldingPose) carry.FinishPickup();
    }

    void LateUpdate()
    {
        UpdateBody();
        if (FoodSession == null && seeds && !Riding) seeds.Collect(transform.position, null);
        if (FoodSession == null) AnimateAccessories();
    }

    internal void AnimateAccessories()
    {
        if ((Headwear.Selected == 0 && Facewear.Selected == 0 && Backwear.Selected == 0) || !animator.isActiveAndEnabled) return;
        var state = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        int pose = state.fullPathHash;
        float speed = Riding || pose == Run ? 1f : pose == Walk ? .55f : pose == Crawl ? .3f : 0;
        float bite = IsEating && nibble >= 0 ? Mathf.Clamp01(body.GetBlendShapeWeight(nibble) * .01f) : 0;
        float time = (float)(Clock % 5400);
        if (!Riding) Backwear.Animate(time, Time.deltaTime, speed, pose == Jump, Weight);
        Facewear.Animate(time, bite);
        Headwear.Animate(time, Time.deltaTime, speed, !Riding && pose == Jump, bite);
    }

    void UpdateBody()
    {
        if (Riding) return;
        SetWeight(Weight);
        // Sample the blended pose, including interrupted transitions, before the pair early return.
        if (motor.enabled && rounded >= 0)
            FitCapsule(meal ? 0f : body.GetBlendShapeWeight(rounded) * .01f);
        if (FoodSession != null) return;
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
        PoseFood();
        // A request while running first uses the normal mouth-to-paws transition.
        if (!IsEating || !HoldingPose) return;
        StartMeal();
    }

    void StartMeal()
    {
        humanMeal = HeldFood.HumanFood;
        animator.speed = 1f;
        meal = HeldFood.EatingClip;
        mealTime = 0;
        foodName = HeldFood.name;
        HeldFood.name = HeldFood.EatingRoot;
        SetWeight(Weight);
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
        if (nibble >= 0) body.SetBlendShapeWeight(nibble, 0);
        if (!HeldFood && humanMeal && FoodSession == null) GainWeight();
        meal = null;
        SetWeight(Weight);
        if (!HeldFood && animator.isActiveAndEnabled)
            animator.CrossFadeInFixedTime(Lower, .16f, 0, 0f);
    }

    internal void GainWeight()
    {
        if (GluttonyTeacher && !HasGluttony) GluttonyTeacher.Hint();
        else gaining = HasGluttony && !HasHeadbutt; // only a marmot that learned gluttony gets obese, and never one with the headbutt
    }

    internal void SetWeight(float value)
    {
        float previous = Weight;
        Weight = Mathf.Clamp01(value);
        if (previous != Weight)
        {
            Headwear.Fit(Weight);
            Facewear.Fit(Weight);
        }
        if (obese >= 0) body.SetBlendShapeWeight(obese, Weight * 100);
    }

    bool CanRide => wheel && !wheel.Busy && Weight >= 1 && grounded && !HeldFood &&
        !IsEating && motor.height >= normalHeight && wheel.InReach(transform.position);

    internal void SetRiding(bool value)
    {
        Riding = value;
        gaining = false;
        // The Steam overlay can temporarily disable local input during the ride.
        if (value) restoreMotor = motor.enabled;
        if (!restoreMotor) return;
        motor.enabled = !value;
        carry.ClearFocus();
        idleTime = verticalSpeed = 0;
        walk = slip = Vector3.zero;
        jumpUntil = -1f;
        manualScout = airborne = grounded = false;
        animator.speed = 1;
        animator.SetBool(Moving, false);
        animator.SetBool(Running, false);
        if (animator.isActiveAndEnabled) animator.Play(Idle, 0, 0);
        if (orbit) orbit.RideView = value ? wheel.transform : null;
    }

    void OnGUI()
    {
        if (WatchingLesson) return;
        if (seeds) seeds.DrawCounter();
        if (!wheel || Weight <= 0 || Riding) return;
        if (CanRide)
        {
            GUI.Box(new Rect(Screen.width * .5f - 80, Screen.height - 88, 160, 30), "E / Y   캣 휠 타기");
            return;
        }
        Vector3 screen = view.GetComponent<Camera>().WorldToScreenPoint(wheel.transform.TransformPoint(Vector3.up * 2.55f));
        if (screen.z > 0)
            GUI.Box(new Rect(screen.x - 68, Screen.height - screen.y - 30, 136, 26),
                wheel.Busy ? "캣 휠 사용 중" : "캣 휠");
    }

    internal void PlayHeadbutt()
    {
        // Keep the low pose and its reduced collision capsule under obstacles.
        var state = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        int id = state.fullPathHash;
        if (motor.height < normalHeight || id == SplootDown || id == Sploot || id == Crawl || id == SplootUp) return;
        animator.CrossFadeInFixedTime(Headbutt, .035f, 0, 0f);
    }

    void UpdateCrawl(AnimatorStateInfo pose, bool moving, bool blocked)
    {
        idleTime = 0;
        manualScout = false;
        animator.speed = 1f;
        if (orbit) orbit.ScoutAmount = Mathf.MoveTowards(orbit.ScoutAmount, 0f, Time.deltaTime * 6f);
        int id = pose.fullPathHash;
        if (id == SplootUp && !blocked)
        {
            if (pose.normalizedTime >= 1f) animator.Play(Idle, 0, 0f);
            return;
        }
        if (!blocked && AcceptInput && (crouch.WasPressedThisFrame() ||
            (!moving && orbit && orbit.MouseLookActive && scout.IsPressed())))
        {
            // Reverse a partial descent from its current depth.
            float offset = id == SplootDown ? 1f - Mathf.Pow(Mathf.Clamp01(pose.normalizedTime), 1.15f) : 0f;
            animator.CrossFade(SplootUp, .05f, 0, offset);
            return;
        }
        if (id == SplootDown && pose.normalizedTime < 1f) return;
        int target = moving ? Crawl : Sploot;
        if (id != target) animator.CrossFadeInFixedTime(target, .1f, 0, 0f);
    }

    void UpdateScouting(bool moving, bool sprinting, bool climbing, float dt)
    {
        var state = animator.IsInTransition(0) ? animator.GetNextAnimatorStateInfo(0)
            : animator.GetCurrentAnimatorStateInfo(0);
        int id = state.fullPathHash;
        bool standing = id == Rise || id == Look || id == Lower || id == HoldFood;
        bool available = grounded && !moving && !airborne;
        animator.speed = available && carry.PickingUp && HeldFood && id != Land
            ? FoodCarry.PickupSpeed : 1f;
        bool held = AcceptInput && available && !HeldFood && orbit && orbit.MouseLookActive && scout.IsPressed();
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
        bool toggle = AcceptInput && !climbing && !IsEating && crouch.WasPressedThisFrame();
        if (toggle && !held && (id == Idle || id == Look || id == Rise || id == Lower))
        {
            idleTime = 0;
            animator.CrossFadeInFixedTime(SplootDown, standing ? .25f : .06f, 0, 0f);
        }
        else if (id == Idle && (held || idleTime >= idleLookDelay))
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
