using System;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using Unity.Collections;
using Unity.Netcode;
using Unity.Netcode.Transports.UTP;
using UnityEngine;

public sealed class LocalMarmotPair : MonoBehaviour
{
    const string Message = "Marmot.Pose.9";
    const float Interval = 1f / 30;
    NetworkManager network;
    PairFood food;
    Animator local, remote;
    MarmotMovement localActor, remoteActor;
    bool host, connected, received;
    ulong peer;
    string status;
    float nextSend, arrival;
    Vector3 from, displayedStroke;
    Quaternion rotation;
    MarmotPose latest;
    Camera view;

#if MARMOT_LOCAL_PAIR
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Launch()
    {
        var args = Environment.GetCommandLineArgs();
        bool isHost = Array.IndexOf(args, "-marmotHost") >= 0;
        if (!isHost && Array.IndexOf(args, "-marmotGuest") < 0) return;
        var player = FindAnyObjectByType<MarmotMovement>();
        var session = new GameObject("Local Marmot Pair").AddComponent<LocalMarmotPair>();
        bool foodCheck = Array.IndexOf(args, "-foodSmoke") >= 0;
        bool smoke = foodCheck || Array.IndexOf(args, "-marmotSmoke") >= 0;
        var transport = session.gameObject.AddComponent<UnityTransport>();
        transport.SetConnectionData("127.0.0.1", 17777, "127.0.0.1");
        session.Begin(player, isHost, transport, smoke);
        if (foodCheck) session.gameObject.AddComponent<PairFoodCheck>().Run(session, player, isHost);
        else if (smoke) session.StartCoroutine(session.Smoke());
    }
#endif

    internal bool ConnectedToPeer => connected;
    internal bool HasPose => received;
    internal bool Begin(MarmotMovement player, bool isHost, NetworkTransport transport, bool smoke = false)
    {
        host = isHost;
        Application.runInBackground = true;
        QualitySettings.vSyncCount = 0;
        Application.targetFrameRate = 60;
        view = Camera.main;
        if (transport is UnityTransport && !Application.isBatchMode)
        {
            var display = Screen.mainWindowDisplayInfo;
            int x = host ? 10 : Mathf.Max(10, display.width - Screen.width - 10);
            Screen.MoveMainWindowTo(display, new Vector2Int(x, (display.height - Screen.height) / 2));
        }

        player.StartPair(player.transform.position + view.transform.right * (host ? -.65f : .65f), smoke);
        local = player.GetComponent<Animator>();
        var copy = Instantiate(player);
        localActor = player;
        remoteActor = copy;
        copy.name = host ? "Guest" : "Host";
        copy.enabled = false;
        copy.GetComponent<CharacterController>().enabled = false;
        remote = copy.GetComponent<Animator>();
        copy.gameObject.SetActive(false);

        network = gameObject.AddComponent<NetworkManager>();
        network.NetworkConfig = new NetworkConfig
        {
            NetworkTransport = transport,
            EnableSceneManagement = false,
            ConnectionApproval = true
        };
        if (host) network.ConnectionApprovalCallback = (request, response) =>
        {
            response.Approved = network.ConnectedClientsIds.Count < 2;
            response.CreatePlayerObject = false;
        };
        network.OnClientConnectedCallback += Connected;
        network.OnClientDisconnectCallback += Disconnected;
        status = host ? "Waiting for guest" : "Joining host";
        if (!(host ? network.StartHost() : network.StartClient()))
        {
            status = "Start failed - check log";
            return false;
        }
        network.CustomMessagingManager.RegisterNamedMessageHandler(Message, Receive);
        food = new PairFood(network, host, player, copy);
        return true;
    }

    void Connected(ulong id)
    {
        if (host && id == NetworkManager.ServerClientId) return;
        peer = host ? id : NetworkManager.ServerClientId;
        connected = true;
        food.Connect(peer);
        status = "Syncing";
        Debug.Log("Pair connected");
    }

    void Disconnected(ulong id)
    {
        if (host && id != peer) return;
        connected = received = false;
        food?.Disconnect();
        if (remote) remote.gameObject.SetActive(false);
        status = host ? "Waiting for guest" : "Disconnected";
        Debug.Log("Pair disconnected");
    }

    void LateUpdate()
    {
        if (!network.IsListening) return;
        if (connected) SyncPose();
        food?.Tick();
        // Sample both players after the shared food animation, including the input-disabled peer.
        localActor.AnimateAccessories();
        if (received) remoteActor.AnimateAccessories();
    }

    void SyncPose()
    {
        float now = Time.unscaledTime;
        if (now >= nextSend)
        {
            nextSend = nextSend < now - Interval ? now + Interval : nextSend + Interval;
            using var writer = new FastBufferWriter(FastBufferWriter.GetWriteSize<MarmotPose>(), Allocator.Temp);
            writer.WriteValueSafe(new MarmotPose(local));
            network.CustomMessagingManager.SendNamedMessage(Message, peer, writer, NetworkDelivery.UnreliableSequenced);
        }
        if (!received) return;
        float t = (now - arrival) / Interval;
        displayedStroke = latest.StrokeOffset(remote);
        remote.transform.SetPositionAndRotation(Vector3.Lerp(from, latest.BasePosition, t) + displayedStroke,
            Quaternion.Slerp(rotation, Quaternion.Euler(0, latest.yaw, 0), t));
    }

    void Receive(ulong sender, FastBufferReader reader)
    {
        if (!connected || sender != peer || reader.Length - reader.Position != FastBufferWriter.GetWriteSize<MarmotPose>()) return;
        reader.ReadValueSafe(out MarmotPose pose);
        if (!received) remote.gameObject.SetActive(true);
        if (!pose.ValidFor(remote))
        {
            if (!received) remote.gameObject.SetActive(false);
            return;
        }
        arrival = Time.unscaledTime;
        bool snap = !received || (remote.transform.position - pose.position).sqrMagnitude > 4;
        from = snap ? pose.BasePosition : remote.transform.position - displayedStroke;
        rotation = snap ? Quaternion.Euler(0, pose.yaw, 0) : remote.transform.rotation;
        if (snap) remote.transform.SetPositionAndRotation(from, rotation);
        latest = pose;
        if (host) food?.ObservePose(pose);
        pose.ApplyAnimation(remote, !received);
        received = true;
        status = "Connected";
    }

    void OnGUI()
    {
        GUI.Box(new Rect(12, 12, 205, 26), (host ? "P1  HOST" : "P2  GUEST") + "   |   " + status);
        if (!received) return;
        var point = view.WorldToScreenPoint(remote.transform.position + Vector3.up * .85f);
        if (point.z > 0)
            GUI.Box(new Rect(point.x - 26, Screen.height - point.y - 22, 52, 22), host ? "P2" : "P1");
    }

    internal void ResetFood()
    {
        food?.Reset();
        food = null;
    }

    void OnDestroy()
    {
        if (network) ResetFood();
        if (remote) Destroy(remote.gameObject);
        if (!network) return;
        network.OnClientConnectedCallback -= Connected;
        network.OnClientDisconnectCallback -= Disconnected;
        network.CustomMessagingManager?.UnregisterNamedMessageHandler(Message);
        if (network.IsListening) network.Shutdown();
    }

#if MARMOT_LOCAL_PAIR
    System.Collections.IEnumerator Smoke()
    {
        InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;
        var keyboard = UnityEngine.InputSystem.InputSystem.AddDevice<UnityEngine.InputSystem.Keyboard>();
        float deadline = Time.realtimeSinceStartup + 45;
        while (!received && Time.realtimeSinceStartup < deadline) yield return null;
        float start = Time.time;
        int last = 0;
        var seen = new System.Collections.Generic.HashSet<string>();
        Vector3 startPosition = remote.transform.position;
        float height = 0;
        bool captured = false;
        bool pressedDown = false, pressedUp = false;
        bool flat = false, reset = false;
        var motor = local.GetComponent<CharacterController>();
        float heightBefore = motor.height, radiusBefore = motor.radius;
        Vector3 centerBefore = motor.center;
        bool lowered = false, blocked = false, restored = false;
        BoxCollider ceiling = null;
        bool triedStand = false;
        bool crawledUnder = false, crawledOpen = false, rested = false;
        Vector3 crawlStart = default;
        var skin = remote.GetComponentInChildren<SkinnedMeshRenderer>();
        int rounded = skin.sharedMesh.GetBlendShapeIndex("Rounded");
        while (received && Time.time - start < 18)
        {
            float t = Time.time - start;
            if (!captured && t > .65f && SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Null)
            {
                captured = true;
                CaptureView();
            }
            var direction = host ? Key.A : Key.D;
            if (!lowered && t > 12.2f && motor.height < .26f && motor.radius <= .13f &&
                Mathf.Abs(motor.center.y - motor.height * .5f) < .001f)
            {
                lowered = true;
                crawlStart = motor.transform.position;
                ceiling = new GameObject("Smoke low ceiling").AddComponent<BoxCollider>();
                ceiling.size = new Vector3(1, .04f, 1);
                ceiling.transform.position = motor.transform.position + Vector3.up * .25f;
                Physics.SyncTransforms();
            }
            if (ceiling && t > 13.5f)
            {
                blocked = motor.height < .26f && local.GetCurrentAnimatorStateInfo(0).IsName("Base Layer.Crawl");
                crawledUnder = Vector3.Distance(crawlStart, motor.transform.position) > .18f;
                crawlStart = motor.transform.position;
                Destroy(ceiling.gameObject);
            }
            if (t > 14.25f && t < 14.55f && motor.height < .26f &&
                local.GetCurrentAnimatorStateInfo(0).IsName("Base Layer.Crawl"))
                crawledOpen |= Vector3.Distance(crawlStart, motor.transform.position) > .18f;
            if (t > 14.9f && t < 15.5f && motor.height < .26f &&
                local.GetCurrentAnimatorStateInfo(0).IsName("Base Layer.Sploot")) rested = true;
            if (pressedUp && t > 16.8f)
                restored = Mathf.Approximately(motor.height, heightBefore) &&
                    Mathf.Approximately(motor.radius, radiusBefore) && motor.center == centerBefore;
            bool toggle = (!pressedDown && t >= 11) || (!triedStand && t >= 12.9f) || (!pressedUp && t >= 15.5f);
            if (toggle && !pressedDown) pressedDown = true;
            else if (toggle && !triedStand) triedStand = true;
            else if (toggle) pressedUp = true;
            var keys = t < 1 ? new KeyboardState() :
                t < 1.6f ? new KeyboardState(direction) :
                t < 2 ? new KeyboardState(direction, Key.LeftShift) :
                t < 2.2f ? new KeyboardState(Key.Space) :
                t >= 12.4f && t < 14.6f ? (toggle ? new KeyboardState(direction, Key.C) : new KeyboardState(direction, Key.LeftShift)) :
                toggle ? new KeyboardState(Key.C) : new KeyboardState();
            UnityEngine.InputSystem.InputSystem.QueueStateEvent(keyboard, keys);
            height = Mathf.Max(height, remote.transform.position.y - startPosition.y);
            var state = remote.GetCurrentAnimatorStateInfo(0);
            if (rounded >= 0 && !remote.IsInTransition(0))
            {
                if (state.IsName("Base Layer.Sploot") && skin.GetBlendShapeWeight(rounded) > 99) flat = true;
                if (flat && state.IsName("Base Layer.Idle") && skin.GetBlendShapeWeight(rounded) < .01f) reset = true;
            }
            if (state.fullPathHash != last)
            {
                last = state.fullPathHash;
                foreach (var name in new[] { "Idle", "Walk", "Run", "Jump", "Land", "Rise", "Look", "Lower",
                    "SplootDown", "Sploot", "Crawl", "SplootUp" })
                    if (state.IsName("Base Layer." + name))
                    {
                        seen.Add(name);
                        Debug.Log($"Observed {name} at {remote.transform.position:F3} phase {remote.GetFloat("JumpPhase")}");
                    }
            }
            yield return null;
        }
        float travel = Vector3.Dot(remote.transform.position - startPosition, view.transform.right);
        Debug.Log($"Capsule lowered={lowered} blocked={blocked} restored={restored}");
        Debug.Log($"Crawl under={crawledUnder} open={crawledOpen} rested={rested}");
        bool passed = seen.Count == 12 && crawledUnder && crawledOpen && rested &&
            flat && reset && lowered && blocked && restored &&
            height > .4f && (host ? travel : -travel) > 2;
        Debug.Log($"Smoke passed={passed} states={seen.Count} height={height} travel={travel}");
        Application.Quit(passed ? 0 : 1);
    }

    internal void CaptureView(string suffix = "")
    {
        var buffer = RenderTexture.GetTemporary(800, 500, 24);
        view.targetTexture = buffer;
        view.Render();
        view.targetTexture = null;
        var previous = RenderTexture.active;
        RenderTexture.active = buffer;
        var image = new Texture2D(800, 500, TextureFormat.RGB24, false);
        image.ReadPixels(new Rect(0, 0, 800, 500), 0, 0);
        RenderTexture.active = previous;
        RenderTexture.ReleaseTemporary(buffer);
        System.IO.File.WriteAllBytes((host ? "pair-host" : "pair-guest") + suffix + ".png", image.EncodeToPNG());
        Destroy(image);
    }
#endif
}
