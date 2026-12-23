using UnityEngine;

// The Generic NPC rigs share Head and Neck bones. Keep body rotation under AI control.
internal sealed class NpcGaze
{
    readonly Transform root, neck, head;
    readonly Vector3 faceAxis;
    Quaternion neckPose, headPose;
    Quaternion correction = Quaternion.identity;
    bool applied;

    public NpcGaze(Transform root)
    {
        this.root = root;
        foreach (var bone in root.GetComponentsInChildren<Transform>(true))
        {
            if (bone.name == "Head") head = bone;
            if (bone.name == "Neck") neck = bone;
        }
        if (head) faceAxis = head.InverseTransformDirection(root.forward);
    }

    // Remove last frame's offsets before Animator evaluation, including culled frames.
    public void Restore()
    {
        if (!applied) return;
        if (neck) neck.localRotation = neckPose;
        if (head) head.localRotation = headPose;
        applied = false;
    }

    public void Apply(Transform target, float targetHeight, float eyeHeight)
    {
        if (!head || !neck) return;
        Quaternion goal = Quaternion.identity;
        if (target)
        {
            Vector3 eye = root.TransformPoint(Vector3.up * eyeHeight);
            Vector3 offset = target.position + Vector3.up * targetHeight - eye;
            Vector3 local = root.InverseTransformDirection(offset);
            float yaw = Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg;
            float pitch = -Mathf.Atan2(local.y, new Vector2(local.x, local.z).magnitude) * Mathf.Rad2Deg;
            Vector3 aim = Quaternion.Euler(Mathf.Clamp(pitch, -25f, 40f),
                Mathf.Clamp(yaw, -55f, 55f), 0f) * Vector3.forward;
            Vector3 facing = root.InverseTransformDirection(head.TransformDirection(faceAxis));
            goal = Quaternion.FromToRotation(facing, aim);
        }

        correction = Quaternion.Slerp(correction, goal, 1f - Mathf.Exp(-10f * Time.deltaTime));
        if (!target && Quaternion.Angle(correction, Quaternion.identity) < 0.1f)
        {
            correction = Quaternion.identity;
            return;
        }

        neckPose = neck.localRotation;
        headPose = head.localRotation;
        var world = root.rotation * correction * Quaternion.Inverse(root.rotation);
        var desiredHead = world * head.rotation;
        neck.rotation = Quaternion.Slerp(Quaternion.identity, world, 0.35f) * neck.rotation;
        head.rotation = desiredHead;
        applied = true;
    }
}
