using UnityEngine;
using UnityEngine.InputSystem;

// Marmot08 faces local -X. The grip follows the animated rig after the Animator updates.
public sealed class FoodCarry
{
    internal const float PickupSpeed = 2f;
    readonly Transform player, head, left, right;
    readonly InputAction interact;
    readonly Collider[] hits = new Collider[24];
    FoodPickup focus;
    float handWeight, pickupTime;
    internal bool PickingUp { get; private set; }

    public FoodPickup Held { get; private set; }
    public FoodPickup Focus => focus;

    public void Consume()
    {
        if (!Held) return;
        Object.Destroy(Held.gameObject);
        Held = null;
    }

    public FoodCarry(Transform player)
    {
        this.player = player;
        interact = InputSystem.actions.FindAction("Player/Interact", true);
        foreach (var bone in player.GetComponentsInChildren<Transform>())
        {
            if (bone.name == "Head") head = bone;
            if (bone.name == "FrontPaw.L") left = bone;
            if (bone.name == "FrontPaw.R") right = bone;
        }
    }

    public void ClearFocus()
    {
        if (focus) focus.Highlight(false);
        focus = null;
    }

    // Marmot08 looks along local -X. Ignore the item's height for the 120-degree cone.
    internal static bool InFront(Vector3 facing, Vector3 offset)
    {
        facing.y = offset.y = 0;
        // cos(60°) = 0.5. Include both boundary rays despite float rounding.
        return Vector3.Dot(facing.normalized, offset.normalized) >= .5f - 1e-6f;
    }

    public static bool TryDropPoint(Vector3 position, Vector3 right, out Vector3 point)
    {
        var origin = position + Vector3.up * .16f;
        var ahead = origin - right * .55f;
        point = default;
        if (Physics.Linecast(origin, ahead, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
            || !Physics.Raycast(ahead + Vector3.up * .15f, Vector3.down, out var hit, .65f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore) || hit.normal.y <= .7f) return false;
        point = hit.point;
        return true;
    }

    public void Drop(Vector3 point)
    {
        PickingUp = false;
        Held.Drop(point);
        Held = null;
    }

    public void Update(bool grounded, float reach, PairFood session = null)
    {
        // Interact has a Hold interaction. A pickup uses the initial press only.
        bool pressed = interact.WasPressedThisFrame();
        var origin = player.position + Vector3.up * .16f;
        if (Held)
        {
            if (grounded && pressed)
            {
                if (session != null) session.Request(Held, PairFood.Action.Drop);
                else if (TryDropPoint(player.position, player.right, out var point)) Drop(point);
            }
            return;
        }

        FoodPickup nearest = null;
        float best = reach * reach;
        if (grounded)
        {
            int count = Physics.OverlapSphereNonAlloc(origin, reach, hits, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Collide);
            for (int i = 0; i < count; i++)
            {
                if (!hits[i].TryGetComponent<FoodPickup>(out var food) || food.Carried) continue;
                var center = food.Center;
                float distance = (center - origin).sqrMagnitude;
                if (distance >= best || !InFront(-player.right, center - origin) ||
                    Physics.Linecast(origin, center, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) continue;
                nearest = food;
                best = distance;
            }
        }
        // A peer can take the outlined item just before this frame's input.
        // Don't redirect that press to an adjacent food the player hasn't seen selected.
        if (session != null && focus && focus.Carried) pressed = false;
        if (nearest != focus)
        {
            ClearFocus();
            focus = nearest;
            if (focus) focus.Highlight(true);
        }
        if (!pressed || !focus) return;
        if (session != null) session.Request(focus, PairFood.Action.Take);
        else Take(focus);
    }

    public void Take(FoodPickup food)
    {
        Held = food;
        ClearFocus();
        Held.PickUp(player);
        PickingUp = true;
        handWeight = pickupTime = 0;
    }

    public void LateUpdate(bool standing, bool playerMoving)
    {
        if (!Held) return;
        float dt = Time.deltaTime * (PickingUp ? PickupSpeed : 1f);
        handWeight = Mathf.MoveTowards(handWeight, standing ? 1 : 0, dt * 6);
        pickupTime += dt;
        if (pickupTime >= .21f && playerMoving) PickingUp = false;
        var paws = (left.position + right.position) * .5f + player.TransformVector(new Vector3(-.046f, .026f, 0));
        var mouth = head.TransformPoint(new Vector3(0, .16f, 0)) - Vector3.up * .055f;
        Held.Pose(paws, mouth, player.rotation, handWeight, Mathf.SmoothStep(0, 1, pickupTime / .21f));
    }

    internal void FinishPickup() => PickingUp = false;
}
