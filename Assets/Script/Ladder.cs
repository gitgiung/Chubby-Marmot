using UnityEngine;

// Marks a ladder's box collider as climbable (MarmotMovement does the climbing).
// VillageImport.cs adds it to the village ladders. Box axes: Y up along the ladder, Z into it, so -Z is the side to climb.
[DisallowMultipleComponent, RequireComponent(typeof(BoxCollider))]
public sealed class Ladder : MonoBehaviour
{
    public float Bottom => GetComponent<BoxCollider>().bounds.min.y;

    // foot: centre of the climber's lowest sphere
    public bool Holds(Vector3 foot, float radius)
    {
        Vector3 half = GetComponent<BoxCollider>().size * 0.5f, p = transform.InverseTransformPoint(foot);
        float gap = -half.z - p.z; // from the climbing face
        return Mathf.Abs(p.x) < half.x && p.y < half.y + radius && gap > 0 && gap < radius + 0.08f;
    }
}
