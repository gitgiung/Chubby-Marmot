using System.Collections;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

// A headbutt against a tree of the terrain: it only shakes and drops a few leaves (the tree that falls over is FellableTree).
// The terrain cannot move one of its trees, so for the shake the tree is hidden and this copy of its prefab stands in.
// The other player sees it too: the place and the way of the headbutt are sent, as BreakableWall does (it registers Receive).
// shortcut: the leaves are the tree's whole leaf card shown small, a tuft each; draw a single leaf when that reads badly.
public sealed class TreeShake : MonoBehaviour
{
    public const string Message = "Tree.Shake.1";
    const float Near = .6f; // head to the middle of the trunk; the trunk's own collider keeps the head about .3 away
    Terrain terrain;
    TerrainData data;
    int index;
    TreeInstance tree;
    Vector3 axis;

    // Called by MarmotHeadbutt with the place of the head and the way the marmot faces.
    public static void Headbutt(Vector3 head, Vector3 nose)
    {
        var manager = NetworkManager.Singleton;
        if (!Shake(head, nose) || !manager || !manager.IsListening) return;
        using var writer = new FastBufferWriter(2 * FastBufferWriter.GetWriteSize<Vector3>(), Allocator.Temp);
        writer.WriteValueSafe(head);
        writer.WriteValueSafe(nose);
        if (!manager.IsServer) manager.CustomMessagingManager.SendNamedMessage(Message, NetworkManager.ServerClientId, writer);
        else foreach (ulong client in manager.ConnectedClientsIds)
            if (client != NetworkManager.ServerClientId) manager.CustomMessagingManager.SendNamedMessage(Message, client, writer);
    }

    public static void Receive(ulong sender, FastBufferReader reader)
    {
        if (reader.Length - reader.Position != 2 * FastBufferWriter.GetWriteSize<Vector3>()) return;
        reader.ReadValueSafe(out Vector3 head);
        reader.ReadValueSafe(out Vector3 nose);
        Shake(head, nose);
    }

    static bool Shake(Vector3 head, Vector3 nose)
    {
        foreach (var terrain in Terrain.activeTerrains)
        {
            var data = terrain.terrainData;
            var trees = data.treeInstances;
            for (int i = 0; i < trees.Length; i++)
            {
                Vector3 at = Vector3.Scale(trees[i].position, data.size) + terrain.transform.position;
                Vector3 off = at - head;
                // Scale 0: that tree is already shaking.
                if (!(off.x * off.x + off.z * off.z <= Near * Near) || trees[i].widthScale <= 0) continue;
                if (!data.treePrototypes[trees[i].prototypeIndex].prefab.name.Contains("Village")) continue; // the forest outside the wall stays still
                var copy = Instantiate(data.treePrototypes[trees[i].prototypeIndex].prefab, at, Quaternion.AngleAxis(trees[i].rotation * Mathf.Rad2Deg, Vector3.up));
                copy.transform.localScale = new Vector3(trees[i].widthScale, trees[i].heightScale, trees[i].widthScale);
                foreach (var part in copy.GetComponentsInChildren<Collider>()) Destroy(part); // the terrain keeps the tree's collider
                var shake = copy.AddComponent<TreeShake>();
                (shake.terrain, shake.data, shake.index, shake.tree, shake.axis) = (terrain, data, i, trees[i], Vector3.Cross(Vector3.up, nose));
                var hidden = trees[i];
                hidden.widthScale = hidden.heightScale = 0;
                data.SetTreeInstance(i, hidden);
                return true;
            }
        }
        return false;
    }

    IEnumerator Start()
    {
        Leaves();
        Quaternion upright = transform.rotation;
        for (float t = 0; t < 1; t += Time.deltaTime / .7f)
        {
            transform.rotation = Quaternion.AngleAxis(3 * Mathf.Sin(t * Mathf.PI * 6) * (1 - t), axis) * upright;
            yield return null;
        }
        Destroy(gameObject);
    }

    // Also when play stops in the middle of a shake: in the editor the terrain asset keeps what the game does to it.
    void OnDestroy()
    {
        data.SetTreeInstance(index, tree);
        if (terrain) terrain.Flush(); // without it the terrain draws the tree lying on its side: SetTreeInstance drops the turn of the model inside the prefab
    }

    void Leaves()
    {
        var model = GetComponentInChildren<MeshRenderer>();
        Bounds crown = model.bounds;
        var fall = new GameObject("TreeShake_Leaves");
        fall.SetActive(false); // a particle system cannot be set up while it plays
        fall.transform.position = crown.center + Vector3.up * (crown.extents.y * .3f);
        var leaves = fall.AddComponent<ParticleSystem>();
        var main = leaves.main;
        main.duration = 1;
        main.loop = false;
        main.startLifetime = new ParticleSystem.MinMaxCurve(2.5f, 4);
        main.startSpeed = 0;
        main.startSize = new ParticleSystem.MinMaxCurve(.14f, .26f);
        main.startRotation = new ParticleSystem.MinMaxCurve(0, Mathf.PI * 2);
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        main.stopAction = ParticleSystemStopAction.Destroy;
        var emission = leaves.emission;
        emission.rateOverTime = 0;
        emission.SetBursts(new[] { new ParticleSystem.Burst(0, 8), new ParticleSystem.Burst(.25f, 6) });
        var shape = leaves.shape;
        shape.shapeType = ParticleSystemShapeType.Box;
        shape.scale = new Vector3(crown.size.x * .6f, crown.size.y * .4f, crown.size.z * .6f);
        // A leaf drifts down at its own steady speed, it does not drop like a stone.
        var drift = leaves.velocityOverLifetime;
        drift.enabled = true;
        drift.space = ParticleSystemSimulationSpace.World;
        drift.x = drift.z = new ParticleSystem.MinMaxCurve(-.4f, .4f);
        drift.y = new ParticleSystem.MinMaxCurve(-1.4f, -.8f);
        var spin = leaves.rotationOverLifetime;
        spin.enabled = true;
        spin.z = new ParticleSystem.MinMaxCurve(-2f, 2f);
        var size = leaves.sizeOverLifetime;
        size.enabled = true;
        size.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, 1), new Keyframe(.85f, 1), new Keyframe(1, 0)));
        fall.GetComponent<ParticleSystemRenderer>().sharedMaterial = model.sharedMaterials[^1]; // the leaf card comes after the bark
        fall.SetActive(true);
    }
}
