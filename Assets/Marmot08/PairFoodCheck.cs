#if MARMOT_LOCAL_PAIR
using System;
using System.Collections;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;

// Runs against a second Windows player. Only positioning is scripted; interactions use
// the actual Input System bindings, network handlers, carry anchors and meal clips.
public sealed class PairFoodCheck : MonoBehaviour
{
    LocalMarmotPair pair;
    MarmotMovement player;
    Keyboard keyboard;
    bool host;
    string step;
    float deadline;

#if !MARMOT_STEAM_PAIR
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void LaunchWheatCheck()
    {
        if (Array.IndexOf(Environment.GetCommandLineArgs(), "-wheatSmoke") < 0) return;
        var check = new GameObject("Wheat Check").AddComponent<PairFoodCheck>();
        check.player = FindAnyObjectByType<MarmotMovement>();
        check.StartCoroutine(check.CheckWheat());
    }

    IEnumerator CheckWheat()
    {
        Mark("wheat solo");
        yield return new WaitForSeconds(.5f);
        var wheat = player.Seeds;
        if (!wheat || wheat.transform.childCount != 18 || wheat.Taken != 0) yield break;
        Vector3 GroundPoint(int i)
        {
            var p = wheat.transform.GetChild(i).position;
            p.y = wheat.transform.position.y + .03f;
            return p;
        }

        // Move into overlapping radii, then stay there to check duplicate prevention.
        player.StartPair((GroundPoint(1) + GroundPoint(2)) * .5f, true);
        yield return new WaitForSeconds(.3f);
        if (wheat.Taken != 6 || player.SeedCount != 2) yield break;
        for (int i = 0; i < 18; ++i)
        {
            player.StartPair(GroundPoint(i), true);
            yield return null;
            if (wheat.transform.GetChild(i).gameObject.activeSelf) yield break;
        }
        if (player.SeedCount != 18 || wheat.PeerCount != 0) yield break;

        // Exercise the host's same-tick decision independently of transport timing.
        wheat.Apply(0, 0);
        var at = GroundPoint(0);
        var near = at + Vector3.right * .1f;
        if (!wheat.Collect(near, at) || wheat.PeerSeeds != 1 || wheat.Collect(at, at)) yield break;
        wheat.ReleaseGuest();
        if (!wheat.Collect(at, at) || wheat.Count != 1 || wheat.PeerCount != 0) yield break;
        wheat.Apply(0, 0);
        if (wheat.Taken != 0 || wheat.Count != 0 || !wheat.transform.GetChild(0).gameObject.activeSelf) yield break;
        Debug.Log("Wheat passed: solo, overlap, all 18, contention and reset");
        Application.Quit();
    }
#endif

    internal void Run(LocalMarmotPair session, MarmotMovement local, bool isHost)
    {
        pair = session;
        player = local;
        host = isHost;
        InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
        keyboard = InputSystem.AddDevice<Keyboard>();
        StartCoroutine(Check());
    }

    void Update()
    {
        if (Time.realtimeSinceStartup > deadline)
        {
            Debug.LogError($"Food timeout: {step} position={player.transform.position} ground={player.OnGround} held={player.HeldFood} nearby={player.NearbyFood}");
            Application.Quit(2);
        }
    }

    void Mark(string label, float seconds = 12)
    {
        step = label;
        deadline = Time.realtimeSinceStartup + seconds;
        Debug.Log("Food check: " + label);
    }

    void Keys(params Key[] keys) => InputSystem.QueueStateEvent(keyboard, new KeyboardState(keys));

    IEnumerator Press(Key key)
    {
        Keys(key);
        yield return null;
        Keys();
    }

    IEnumerator Approach(FoodPickup food)
    {
        var camera = Camera.main.transform;
        player.transform.rotation = Quaternion.Euler(0, camera.eulerAngles.y + (host ? 215 : 325), 0);
        var point = food.Center + player.transform.right * .19f;
        point.y = food.transform.position.y + .03f;
        player.StartPair(point, true);
        yield return new WaitForSeconds(.45f);
        yield return new WaitUntil(() => player.NearbyFood == food || food.Carried);
    }

    IEnumerator Check()
    {
        Mark("connect", 45);
        // The headless food/ride test starts after training; it cannot play lesson videos.
        player.HasGluttony = true;
        var items = FindObjectsByType<FoodPickup>();
        Array.Sort(items, (a,b) => string.CompareOrdinal(a.name, b.name));
        yield return new WaitUntil(() => pair.HasPose);
        yield return new WaitForSeconds(.6f);
        bool rejoin = Array.IndexOf(Environment.GetCommandLineArgs(), "-foodRejoin") >= 0;
        if (items.Length != 6 || (rejoin && items[0].gameObject.activeSelf)) yield break;
        var wheat = player.Seeds;
        var peer = player.FoodSession.Replica;
        const uint hostGrain = 1u << 8, guestGrain = 1u << 17;
        Mark("wheat ownership");
        if (!wheat || wheat.transform.childCount != 18) yield break;
        var left = wheat.transform.GetChild(8);
        var right = wheat.transform.GetChild(17);
        if (!rejoin)
        {
            var point = (host ? left : right).position;
            point.y = wheat.transform.position.y + .03f;
            player.StartPair(point, true);
            yield return new WaitUntil(() => wheat.Taken == (hostGrain | guestGrain));
            yield return new WaitForSeconds(.35f);
            if (player.SeedCount != 1 || peer.SeedCount != 1 ||
                wheat.PeerSeeds != (host ? guestGrain : hostGrain) ||
                left.gameObject.activeSelf || right.gameObject.activeSelf) yield break;
            Debug.Log("Wheat passed: separate owners");
        }
        else
        {
            yield return new WaitUntil(() => (wheat.Taken & hostGrain) != 0);
            if (player.SeedCount != 0 || peer.SeedCount == 0 ||
                left.gameObject.activeSelf || !right.gameObject.activeSelf) yield break;
            Debug.Log("Wheat passed: rejoin");
        }
        if (!rejoin)
        {
            Mark("120 degree cone");
            foreach (float angle in new[] { -180f, -90f, -60.1f, -60f, -59f, 0f, 59f, 60f, 60.1f, 90f, 180f })
            {
                var offset = Quaternion.Euler(0, angle, 0) * Vector3.left + Vector3.up;
                if (FoodCarry.InFront(Vector3.left, offset) != (Mathf.Abs(angle) <= 60)) yield break;
            }
            var apple = items[0];
            player.transform.rotation = Quaternion.Euler(0, Camera.main.transform.eulerAngles.y + 90, 0);
            var point = apple.Center - player.transform.right * .25f;
            point.y = apple.transform.position.y + .03f;
            player.StartPair(point, true);
            yield return new WaitForSeconds(.5f);
            if (player.NearbyFood == apple || apple.Highlighted) yield break;
            player.FoodSession.Request(apple, PairFood.Action.Take);
            yield return new WaitForSeconds(.3f);
            if (apple.Carried) yield break;
            Debug.Log("Cone passed: rear not highlighted, request rejected");
        }
        for (int i = rejoin ? 1 : 0; i < items.Length; i++)
        {
            var item = items[i];
            string label = item.name;
            var mesh = item.transform.Find("SM_" + label).GetComponent<MeshFilter>();
            var whole = mesh.sharedMesh;
            if (i == 1 && !rejoin)
            {
                Mark("guest takes " + label + " before disconnect");
                yield return Approach(item);
                if (!host) yield return Press(Key.E);
                yield return new WaitUntil(() => item.Carried);
                yield return new WaitForSeconds(.4f);
                if (!host)
                {
                    Debug.Log("Food guest disconnect ready");
                    Application.Quit();
                    yield break;
                }
                Mark("disconnect drop and reconnect", 45);
                yield return new WaitUntil(() => !pair.ConnectedToPeer && !item.Carried);
                if ((wheat.Taken & hostGrain) == 0 || wheat.PeerSeeds != 0 ||
                    !right.gameObject.activeSelf || left.gameObject.activeSelf) yield break;
                Debug.Log("Wheat passed: guest released");
                Debug.Log("Food disconnect drop " + item.transform.position.ToString("F3"));
                yield return new WaitUntil(() => pair.HasPose);
                yield return new WaitForSeconds(.6f);
            }
            Mark(label + " pickup");
            // Split the two rides between the host and the guest after transfer.
            bool takeFirst = host == (i % 2 == 0 || label == "Cookie");
            if (i == 0 || takeFirst) yield return Approach(item);
            else player.StartPair(item.transform.position + Camera.main.transform.right * (host ? -1.2f : 1.2f), true);
            // Pin both contenders to the same ID. With staggered frames, E can instead
            // select a neighbouring pickup after the first peer already owns this one.
            if (i == 0) player.FoodSession.Request(item, PairFood.Action.Take);
            else if (takeFirst) yield return Press(Key.E);
            yield return new WaitUntil(() => item.Carried);
            var first = item.transform.parent.GetComponent<MarmotMovement>();
            bool mine = first == player;
            Debug.Log("Food first " + label + " local=" + mine);
            float started = Time.time;
            var animator = first.GetComponent<Animator>();
            bool doubled = false;
            while (!first.HoldingPose)
            {
                doubled |= animator.speed == 2f;
                yield return null;
            }
            Debug.Log($"Pickup {label} duration={Time.time-started:F3} doubled={doubled}");
            yield return new WaitForSeconds(.35f);
            if (!doubled || animator.speed != 1f) yield break;
            if (first.HeldFood != item || (mine ? player.HeldFood != item : player.HeldFood != null)) yield break;
            if (i == 2 && SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null)
                pair.CaptureView("-carry");
            Mark(label + " run and drop");
            if (mine) Keys(Key.S, Key.LeftShift);
            yield return new WaitUntil(() => first.GetComponent<Animator>().GetCurrentAnimatorStateInfo(0).IsName("Base Layer.Run"));
            yield return new WaitForSeconds(.45f);
            if (mine)
            {
                Keys();
                yield return new WaitForSeconds(.25f);
                yield return Press(Key.E);
            }
            yield return new WaitUntil(() => !item.Carried);
            Debug.Log("Food dropped " + label + " " + item.transform.position.ToString("F3"));
            Mark(label + " transfer");
            if (!mine)
            {
                yield return Approach(item);
                yield return Press(Key.E);
            }
            yield return new WaitUntil(() => item.Carried && item.transform.parent != first.transform);
            var second = item.transform.parent.GetComponent<MarmotMovement>();
            if ((second == player) == mine || second.HeldFood != item || first.HeldFood) yield break;
            if (!mine)
            {
                if (i % 2 == 0) yield return new WaitUntil(() => second.HoldingPose);
                else { Keys(Key.S); yield return new WaitForSeconds(.3f); }
                yield return Press(Key.Enter);
            }
            Mark(label + " eat");
            yield return new WaitUntil(() => second.IsEating);
            yield return new WaitUntil(() => mesh.sharedMesh != whole);
            var twoThirds = mesh.sharedMesh;
            if (!item.gameObject.activeSelf) yield break;
            if (i == 2 && SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null)
                pair.CaptureView("-bite");
            if (!mine) { Keys(Key.W, Key.Space, Key.E, Key.Enter); yield return null; Keys(); }
            yield return new WaitUntil(() => mesh.sharedMesh != twoThirds && mesh.sharedMesh != whole);
            if (!item.gameObject.activeSelf) yield break;
            yield return new WaitUntil(() => !item.gameObject.activeSelf && second.IsEating && !second.HeldFood);
            yield return new WaitUntil(() => !second.IsEating);
            if (item.Carried || item.gameObject.activeSelf || item.name != label) yield break;
            Debug.Log("Food consumed " + label + " byLocal=" + !mine);
            if (label != "Baguette" && label != "Cookie")
            {
                yield return new WaitForSeconds(.65f);
                if (second.Weight != 0 || item.HumanFood) yield break;
                continue;
            }
            Mark(label + " weight and wheel", 28);
            yield return new WaitUntil(() => second.Weight == 1);
            var skin = second.GetComponentInChildren<SkinnedMeshRenderer>();
            int shape = skin.sharedMesh.GetBlendShapeIndex("Obese");
            if (shape < 0 || skin.GetBlendShapeWeight(shape) < 99) yield break;
            var wheel = player.Wheel;
            if (!mine)
            {
                // Test the owning motor on open ground, away from the wheel and pickups.
                player.StartPair(new Vector3(0, .03f, -11), true);
                yield return new WaitForSeconds(.35f);
                Keys(Key.D, Key.LeftShift);
                yield return new WaitForSeconds(.12f);
                Vector3 start = player.transform.position;
                float time = Time.time;
                yield return new WaitForSeconds(.4f);
                float speed = Vector3.Distance(start, player.transform.position) / (Time.time - time);
                bool sprinting = player.GetComponent<Animator>().GetBool("Running");
                Keys();
                yield return null;
                float floor = player.transform.position.y;
                yield return Press(Key.Space);
                float height = 0;
                do
                {
                    height = Mathf.Max(height, player.transform.position.y - floor);
                    yield return null;
                } while (!player.OnGround);
                Debug.Log($"Obese mobility speed={speed:F3} height={height:F3} sprinting={sprinting}");
                if (sprinting || Mathf.Abs(speed - 1.1f) > .06f || Mathf.Abs(height - .35f) > .03f) yield break;
                player.StartPair(wheel.transform.TransformPoint(0, .04f, -1.15f), true);
                yield return new WaitForSeconds(.55f);
                yield return Press(Key.E);
            }
            yield return new WaitUntil(() => second.Riding);
            var initial = wheel.drum.localRotation;
            yield return new WaitUntil(() => second.Weight < .6f);
            if (!second.Riding || second.Weight < .4f || wheel.Rider != second ||
                Quaternion.Angle(initial, wheel.drum.localRotation) < 1) yield break;
            yield return new WaitUntil(() => !second.Riding);
            yield return new WaitForSeconds(.45f);
            if (second.Weight != 0 || skin.GetBlendShapeWeight(shape) != 0 || wheel.Busy ||
                (!mine && !player.OnGround)) yield break;
            Debug.Log("Wheel passed " + label);
        }
        foreach (var item in items) if (item.gameObject.activeSelf) yield break;
        Debug.Log("Food passed=True");
        yield return new WaitForSeconds(host ? 1 : .4f);
        Application.Quit();
    }
}
#endif
