using UnityEngine;

// The Blender take drives the skeleton, drum, rollers and weight on one clock.
// Sample after the animator and after remote pose interpolation.
[DefaultExecutionOrder(150)]
public sealed class CatWheel : MonoBehaviour
{
    [System.Serializable]
    public struct Frame
    {
        public Vector3 position;
        public float yaw, pitch, spin, weight;
    }

    public Transform drum, leftRollers, rightRollers;
    public AnimationClip ride;
    public Frame[] frames;
    const float Mount = .48f;
    MarmotMovement rider;
    Vector3 origin;
    Quaternion facing;
    double start;
    float offset;
    public bool Busy => rider;
    internal bool InReach(Vector3 point)
    {
        var p = transform.InverseTransformPoint(point);
        return Mathf.Abs(p.x) < 1.05f && Mathf.Abs(p.y) < .28f && p.z < -.32f && p.z > -1.72f;
    }

    internal void Begin(MarmotMovement player, double time)
    {
        if (rider) return;
        rider = player;
        origin = player.transform.position;
        facing = player.transform.rotation;
        start = time;
        player.SetRiding(true);
    }

    internal double StartTime => start;
    internal MarmotMovement Rider => rider;

    void LateUpdate()
    {
        if (!rider) return;
        // On a late join the ride snapshot can arrive before the first avatar pose.
        if (!rider.gameObject.activeInHierarchy) return;
        float elapsed = (float)(rider.Clock - start);
        float u = Mathf.Clamp01(elapsed / Mount);
        float sample = Mathf.Clamp((elapsed - Mount) * 30, 0, frames.Length - 1);
        int i = Mathf.Min((int)sample, frames.Length - 2);
        float t = sample - i;
        var a = frames[i];
        var b = frames[i + 1];
        var point = transform.TransformPoint(Vector3.Lerp(a.position, b.position, t));
        var rotation = transform.rotation * Quaternion.Euler(0, 180 + Mathf.Lerp(a.yaw, b.yaw, t), 0)
            * Quaternion.AngleAxis(Mathf.Lerp(a.pitch, b.pitch, t), Vector3.forward);
        float spin = offset - Mathf.Lerp(a.spin, b.spin, t);
        drum.localRotation = Quaternion.AngleAxis(spin, Vector3.forward);
        leftRollers.localRotation = rightRollers.localRotation =
            Quaternion.AngleAxis(-spin * (110f / 13f), Vector3.forward);
        ride.SampleAnimation(rider.gameObject, sample / 30f);
        rider.transform.SetPositionAndRotation(Vector3.Lerp(origin, point, u) + Vector3.up * (.75f * u * (1-u)),
            Quaternion.Slerp(facing, rotation, u));
        rider.SetWeight(Mathf.Lerp(a.weight, b.weight, t));
        rider.Backwear.Animate((float)(rider.Clock % 5400), Time.deltaTime, 1, false, rider.Weight);
        if (sample >= frames.Length - 1)
        {
            offset = spin % 4680f;
            Finish(true);
        }
    }

    void OnDisable() => Finish(false);

    internal void Finish(bool completed)
    {
        if (!rider) return;
        if (!completed)
        {
            rider.transform.SetPositionAndRotation(origin, facing);
            rider.SetWeight(1);
        }
        rider.SetRiding(false);
        rider = null;
    }
}
