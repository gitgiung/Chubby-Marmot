using UnityEngine;
using UnityEngine.InputSystem;

// Marmot08 faces local -X. The grip follows the animated rig after the Animator updates.
public sealed class FoodCarry
{
    readonly Transform player, head, left, right;
    readonly InputAction interact;
    readonly Collider[] hits = new Collider[24];
    FoodPickup focus;
    float handWeight, pickupTime;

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

    public void Update(bool grounded, float reach)
    {
        // Interact has a Hold interaction. A pickup uses the initial press only.
        bool pressed = interact.WasPressedThisFrame();
        var origin = player.position + Vector3.up * .16f;
        if (Held)
        {
            if (grounded && pressed)
            {
                var ahead = origin - player.right * .55f;
                if (!Physics.Linecast(origin, ahead, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                    && Physics.Raycast(ahead + Vector3.up * .15f, Vector3.down, out var hit, .65f,
                        Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore) && hit.normal.y > .7f)
                {
                    Held.Drop(hit.point);
                    Held = null;
                }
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
                if (distance >= best || Physics.Linecast(origin, center, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) continue;
                nearest = food;
                best = distance;
            }
        }
        if (nearest != focus)
        {
            ClearFocus();
            focus = nearest;
            if (focus) focus.Highlight(true);
        }
        if (!pressed || !focus) return;
        Held = focus;
        ClearFocus();
        Held.PickUp(player);
        handWeight = pickupTime = 0;
    }

    public void LateUpdate(bool standing)
    {
        if (!Held) return;
        handWeight = Mathf.MoveTowards(handWeight, standing ? 1 : 0, Time.deltaTime * 6);
        pickupTime += Time.deltaTime;
        var paws = (left.position + right.position) * .5f + player.TransformVector(new Vector3(-.046f, .026f, 0));
        var mouth = head.TransformPoint(new Vector3(0, .16f, 0)) - Vector3.up * .055f;
        Held.Pose(paws, mouth, player.rotation, handWeight, Mathf.SmoothStep(0, 1, pickupTime / .21f));
    }
}
