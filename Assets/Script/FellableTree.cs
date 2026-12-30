using System.Collections;
using UnityEngine;

// The bare tree on the river bank outside the village: the bridge of the tutorial.
// Its BreakableWall counts the headbutts, shares them with the other player and hands them on to Show.
// Standing, "standing" closes the way over the river. Felled, the tree lies across it and "fallen" is the floor along the trunk.
// shortcut: no sound, dust or camera shake, and a marmot under the falling trunk is not pushed away; add them when the tutorial is tuned.
[RequireComponent(typeof(BreakableWall))]
public sealed class FellableTree : MonoBehaviour
{
    public Vector3 fallenPosition; // local pose in which the trunk rests on both banks
    public Quaternion fallenRotation = Quaternion.identity;
    public GameObject standing, fallen;
    public Vector3 hinge; // local point on the stump's rim that the trunk tips over, so it does not swing through the stump
    public Transform stump; // stays where it is: the trunk snaps off above it
    public GameObject[] cracks; // the foot after one headbutt, after two: only the last is shown
    const float FallTime = 1.5f;
    Vector3 foot;
    Quaternion upright;

    void Awake()
    {
        if (fallen.activeSelf) Preview(false); // the scene was saved while it was shown fallen
        transform.GetLocalPositionAndRotation(out foot, out upright);
    }

    // To look at the fallen tree in the editor without playing: right-click this component.
    [ContextMenu("Show Fallen")] void ShowFallen() => Preview(true);
    [ContextMenu("Show Standing")] void ShowStanding() => Preview(false);

    void Preview(bool lying)
    {
        stump.GetPositionAndRotation(out Vector3 at, out Quaternion turned);
        transform.SetLocalPositionAndRotation(lying ? fallenPosition : Vector3.zero, lying ? fallenRotation : Quaternion.identity);
        stump.SetPositionAndRotation(at, turned); // it is the trunk's child until the game cuts it loose
        foreach (var part in GetComponentsInChildren<Collider>()) part.enabled = !lying || part.transform == stump;
        standing.SetActive(!lying);
        fallen.SetActive(lying);
    }

    // moving false: for someone who joined later the tree is shown as it is, without the motion
    public void Show(int hits, bool felled, bool moving)
    {
        StopAllCoroutines();
        for (int i = 0; i < cracks.Length; i++) cracks[i].SetActive(!felled && i == hits - 1); // gone once it snaps: the break itself shows
        if (felled)
        {
            stump.SetParent(transform.parent, true); // before the colliders go: the stump keeps its own
            foreach (var part in GetComponentsInChildren<Collider>()) part.enabled = false; // the branches would bar the way along the trunk
            StartCoroutine(Fall(moving ? FallTime : 0));
        }
        else if (moving) StartCoroutine(Shake());
    }

    IEnumerator Shake()
    {
        for (float t = 0; t < 1; t += Time.deltaTime / .5f)
        {
            transform.localRotation = Quaternion.SlerpUnclamped(upright, fallenRotation, .025f * Mathf.Sin(t * Mathf.PI * 4) * (1 - t));
            yield return null;
        }
        transform.localRotation = upright;
    }

    // 0 upright, 1 lying on the stump's rim, 2 slipped off it onto the ground: the pose the floor along the trunk was built for
    void Lean(float lean)
    {
        Quaternion turn = Quaternion.Slerp(upright, fallenRotation, lean);
        transform.SetLocalPositionAndRotation(Vector3.Lerp(foot + upright * hinge - turn * hinge, fallenPosition, lean - 1), turn);
    }

    IEnumerator Fall(float time)
    {
        for (float t = 0; t < 1 && time > 0; t += Time.deltaTime / time)
        {
            Lean(t * t * t); // slow at first, like a tree
            yield return null;
        }
        for (float t = 0; t < 1 && time > 0; t += Time.deltaTime / .25f)
        {
            Lean(1 + t * t);
            yield return null;
        }
        Lean(2);
        standing.SetActive(false); // only now: nobody runs across under a falling tree
        fallen.SetActive(true);
    }
}
