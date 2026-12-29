using UnityEngine;

[DisallowMultipleComponent, RequireComponent(typeof(SphereCollider))]
public sealed class FoodPickup : MonoBehaviour
{
    [SerializeField] Renderer outline;
    [SerializeField] Vector3 handRotation;
    [SerializeField] Vector3 mouthRotation;
    [SerializeField] float handScale = 1;
    [SerializeField] float muzzleOffset = .06f;
    [SerializeField] AnimationClip eatingClip;
    [SerializeField] string eatingRoot;
    [SerializeField] bool humanFood;
    public bool HumanFood => humanFood;

    public AnimationClip EatingClip => eatingClip;
    public string EatingRoot => eatingRoot;

    public bool Carried { get; private set; }
    public Vector3 Center => transform.TransformPoint(trigger.center);
    public bool Highlighted => outline.enabled;

    SphereCollider trigger;
    Vector3 worldScale;
    Quaternion worldRotation;
    Transform originalParent;

    void Awake() => trigger = GetComponent<SphereCollider>();

    public void Highlight(bool visible) => outline.enabled = visible && !Carried;

    public void PickUp(Transform player)
    {
        Highlight(false);
        Carried = true;
        trigger.enabled = false;
        originalParent = transform.parent;
        worldScale = transform.localScale;
        worldRotation = transform.rotation;
        transform.SetParent(player, true);
        transform.localScale = Vector3.one * handScale;
    }

    public void Pose(Vector3 paws, Vector3 mouth, Quaternion facing, float handWeight, float pickup)
    {
        var angle = Quaternion.Slerp(Quaternion.Euler(mouthRotation), Quaternion.Euler(handRotation), handWeight);
        var target = Vector3.Lerp(mouth + facing * Vector3.left * muzzleOffset, paws, handWeight);
        transform.rotation = Quaternion.Slerp(worldRotation, facing * angle, pickup);
        transform.position += (target - Center) * pickup;
    }

    public void Drop(Vector3 ground)
    {
        transform.SetParent(originalParent, false);
        transform.localScale = worldScale;
        transform.SetPositionAndRotation(ground, worldRotation);
        trigger.enabled = true;
        Carried = false;
    }
}
