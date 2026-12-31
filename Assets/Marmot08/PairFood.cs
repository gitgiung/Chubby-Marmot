using System;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

// Only the host mutates the food ledger. Replicas receive reliable changes and a full
// snapshot on entry. A revision prevents delayed input from acting on a re-dropped item.
public sealed class PairFood
{
    internal enum Action { Take, Drop, Eat, Ride }
    enum Phase { Ground, Held, Eating, Chewing, Gone }

    struct RequestData : INetworkSerializeByMemcpy
    {
        public int id, revision;
        public Action action;
    }

    struct State : INetworkSerializeByMemcpy
    {
        public double start;
        public Vector3 position;
        public int id, revision, owner;
        public Phase phase;
    }

    const string RequestMessage = "Food.Request.1";
    const string StateMessage = "Food.State.1";
    const string SeedMessage = "Wheat.State.1";
    struct SeedSnapshot : INetworkSerializeByMemcpy
    {
        public uint taken, guest;
    }
    readonly WheatSeeds seeds;
    internal MarmotMovement Replica => actors[host ? 1 : 0];
    readonly NetworkManager network;
    readonly bool host;
    readonly MarmotMovement[] actors;
    readonly FoodPickup[] foods;
    readonly State[] states;
    readonly Vector3[] homes;
    ulong peer;
    bool connected;
    MarmotPose guestPose;
    bool hasGuestPose;
    int initialized;
    internal double Now => network.ServerTime.Time;
    const string RideMessage = "Marmot.Wheel.1";
    struct Ride : INetworkSerializeByMemcpy
    {
        public int actor;
        public double start;
    }
    CatWheel Wheel => actors[0].Wheel;

    internal PairFood(NetworkManager network, bool host, MarmotMovement local, MarmotMovement remote)
    {
        this.network = network;
        this.host = host;
        actors = host ? new[] { local, remote } : new[] { remote, local };
        local.FoodSession = remote.FoodSession = this;
        seeds = local.Seeds;
        if (seeds) seeds.Apply(0, 0);
        foods = UnityEngine.Object.FindObjectsByType<FoodPickup>();
        // SampleScene has one uniquely named instance per food. Cache IDs before reparenting
        // and before the eating clips temporarily rename their targets.
        Array.Sort(foods, (a,b) => string.CompareOrdinal(a.name, b.name));
        states = new State[foods.Length];
        homes = new Vector3[foods.Length];
        for (int i = 0; i < foods.Length; i++)
        {
            if (i > 0 && foods[i-1].name == foods[i].name)
                throw new InvalidOperationException("Duplicate network food name: " + foods[i].name);
            homes[i] = foods[i].transform.position;
            states[i] = new State { id = i, owner = -1, position = homes[i], revision = host ? 1 : 0 };
        }
        if (host) network.CustomMessagingManager.RegisterNamedMessageHandler(RequestMessage, ReceiveRequest);
        else
        {
            network.CustomMessagingManager.RegisterNamedMessageHandler(StateMessage, ReceiveState);
            network.CustomMessagingManager.RegisterNamedMessageHandler(RideMessage, ReceiveRide);
            network.CustomMessagingManager.RegisterNamedMessageHandler(SeedMessage, ReceiveSeeds);
        }
    }

    internal void Connect(ulong id)
    {
        connected = true;
        peer = id;
        if (host) foreach (var item in states) Send(StateMessage, item);
        if (host && seeds) SendSeeds();
        if (host && Wheel && Wheel.Busy)
            Send(RideMessage, new Ride { actor = 0, start = Wheel.StartTime });
    }

    void SendSeeds() => Send(SeedMessage, new SeedSnapshot { taken = seeds.Taken, guest = seeds.PeerSeeds });

    void ReceiveSeeds(ulong sender, FastBufferReader reader)
    {
        if (!connected || sender != peer || !seeds ||
            reader.Length - reader.Position != FastBufferWriter.GetWriteSize<SeedSnapshot>()) return;
        reader.ReadValueSafe(out SeedSnapshot state);
        seeds.Apply(state.taken, state.guest);
    }

    void Send<T>(string message, T value) where T : unmanaged, INetworkSerializeByMemcpy
    {
        using var writer = new FastBufferWriter(FastBufferWriter.GetWriteSize<T>(), Allocator.Temp);
        writer.WriteValueSafe(value);
        network.CustomMessagingManager.SendNamedMessage(message, peer, writer, NetworkDelivery.ReliableSequenced);
    }

    internal void RequestRide()
    {
        var request = new RequestData { action = Action.Ride };
        if (host) Decide(0, request);
        else if (connected) Send(RequestMessage, request);
    }

    void ReceiveRide(ulong sender, FastBufferReader reader)
    {
        if (!connected || sender != peer || !Wheel || reader.Length - reader.Position != FastBufferWriter.GetWriteSize<Ride>()) return;
        reader.ReadValueSafe(out Ride ride);
        if ((uint)ride.actor <= 1 && Math.Abs(ride.start - Now) < 14)
            Wheel.Begin(actors[ride.actor], ride.start);
    }

    internal void Request(FoodPickup food, Action action)
    {
        int id = Array.IndexOf(foods, food);
        if (id < 0) return;
        var request = new RequestData { id = id, action = action, revision = states[id].revision };
        if (host) Decide(0, request);
        else if (connected && initialized == foods.Length) Send(RequestMessage, request);
    }

    void ReceiveRequest(ulong sender, FastBufferReader reader)
    {
        if (!connected || sender != peer || reader.Length - reader.Position != FastBufferWriter.GetWriteSize<RequestData>()) return;
        reader.ReadValueSafe(out RequestData request);
        Decide(1, request);
    }

    internal void ObservePose(MarmotPose pose)
    {
        guestPose = pose;
        hasGuestPose = true;
    }

    void Decide(int actor, RequestData request)
    {
        var player = actors[actor];
        if (player.Riding || player.IsEating || !player.gameObject.activeInHierarchy) return;
        if (request.action == Action.Ride)
        {
            var pos = actor == 0 ? player.transform.position : guestPose.position;
            if (!Wheel || Wheel.Busy || player.HeldFood || player.Weight < 1 || !Wheel.InReach(pos) ||
                (actor == 0 ? !player.OnGround : !hasGuestPose || !Ground(pos, .08f, out _))) return;
            double start = Now;
            Wheel.Begin(player, start);
            if (connected) Send(RideMessage, new Ride { actor = actor, start = start });
            return;
        }
        if ((uint)request.id >= states.Length) return;
        var item = states[request.id];
        if (item.revision != request.revision) return;
        // Presentation is interpolated one tick behind the latest known guest position.
        Vector3 position = actor == 0 ? player.transform.position : guestPose.position;
        var right = actor == 0 ? player.transform.right : Quaternion.Euler(0, guestPose.yaw, 0) * Vector3.right;
        if (actor == 0 ? !player.OnGround : !hasGuestPose || !Ground(position, .08f, out _)) return;
        var food = foods[item.id];
        if (request.action == Action.Take)
        {
            if (item.phase != Phase.Ground || player.HeldFood) return;
            Vector3 origin = position + Vector3.up * .16f;
            float reach = player.PickupReach;
            if ((food.Center - origin).sqrMagnitude >= reach * reach || !FoodCarry.InFront(-right, food.Center - origin) ||
                Physics.Linecast(origin, food.Center, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) return;
            item.phase = Phase.Held;
            item.owner = actor;
        }
        else
        {
            if (item.phase != Phase.Held || item.owner != actor || player.HeldFood != food) return;
            switch (request.action)
            {
                case Action.Drop:
                    if (!FoodCarry.TryDropPoint(position, right, out item.position)) return;
                    item.phase = Phase.Ground;
                    item.owner = -1;
                    break;
                case Action.Eat:
                    if (!food.EatingClip) return;
                    item.phase = Phase.Eating;
                    // Allow time to rise and transfer food from mouth to paws when moving.
                    item.start = Now + (player.HoldingPose ? .1 : 1.1);
                    break;
                default: return;
            }
        }
        Commit(item);
    }

    static bool Ground(Vector3 position, float below, out Vector3 point)
    {
        point = default;
        if (!Physics.Raycast(position + Vector3.up * .16f, Vector3.down, out var hit, below + .16f,
            Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore) || hit.normal.y <= .7f) return false;
        point = hit.point;
        return true;
    }

    void Commit(State item)
    {
        item.revision++;
        Apply(item);
        if (connected) Send(StateMessage, item);
    }

    void ReceiveState(ulong sender, FastBufferReader reader)
    {
        if (!connected || sender != peer || reader.Length - reader.Position != FastBufferWriter.GetWriteSize<State>()) return;
        reader.ReadValueSafe(out State item);
        if ((uint)item.id >= states.Length || item.revision <= states[item.id].revision ||
            (uint)item.phase > (uint)Phase.Gone || !(item.position.sqrMagnitude < 1e8f) ||
            !(Math.Abs(item.start) < 1e9) || (item.owner != -1 && (uint)item.owner > 1)) return;
        if ((item.phase == Phase.Ground || item.phase == Phase.Gone) != (item.owner == -1)) return;
        if (states[item.id].revision == 0) initialized++;
        Apply(item);
    }

    void Apply(State item)
    {
        var previous = states[item.id];
        var food = foods[item.id];
        // Only the eater knows which lessons they completed. Replicas receive weight via MarmotPose.
        if (item.phase == Phase.Gone && previous.owner == (host ? 0 : 1) && food.HumanFood)
            actors[previous.owner].GainWeight();
        if (previous.owner != item.owner)
        {
            if (previous.owner >= 0) actors[previous.owner].ReleaseFood(item.position);
            if (item.owner >= 0) actors[item.owner].TakeFood(food);
        }
        if (item.phase == Phase.Ground) food.transform.position = item.position;
        if (item.phase == Phase.Gone) food.gameObject.SetActive(false);
        if (item.phase == Phase.Eating || item.phase == Phase.Chewing)
            actors[item.owner].PrepareMeal();
        states[item.id] = item;
    }

    internal void Tick()
    {
        if (host && seeds)
        {
            Vector3? local = actors[0].Riding ? null : actors[0].transform.position;
            Vector3? guest = connected && hasGuestPose && !actors[1].Riding ? guestPose.position : null;
            if (seeds.Collect(local, guest) && connected) SendSeeds();
        }
        double now = Now;
        for (int i = 0; i < states.Length; ++i)
        {
            var item = states[i];
            if (item.owner < 0) continue;
            float elapsed = (float)(now - item.start);
            if (host && item.phase != Phase.Held)
            {
                var clip = foods[i].EatingClip;
                if (elapsed >= clip.length)
                {
                    item.owner = -1;
                    item.phase = Phase.Gone;
                    Commit(item);
                    continue;
                }
                if (item.phase == Phase.Eating && elapsed >= 112f / clip.frameRate)
                {
                    item.phase = Phase.Chewing;
                    Commit(item);
                }
            }
            actors[item.owner].ShowFood(elapsed, item.phase == Phase.Chewing);
        }
    }

    internal void Disconnect()
    {
        connected = false;
        if (Wheel && Wheel.Busy && (!host || Wheel.Rider == actors[1])) Wheel.Finish(false);
        if (!host) return;
        if (seeds) seeds.ReleaseGuest();
        foreach (var state in states)
        {
            if (state.owner != 1) continue;
            var item = state;
            item.owner = -1;
            item.phase = state.phase == Phase.Chewing ? Phase.Gone : Phase.Ground;
            if (!Ground(guestPose.position, 10, out item.position))
                item.position = state.position;
            Commit(item);
        }
        hasGuestPose = false;
    }

    internal void Reset()
    {
        if (Wheel && Wheel.Busy) Wheel.Finish(false);
        connected = false;
        network.CustomMessagingManager?.UnregisterNamedMessageHandler(host ? RequestMessage : StateMessage);
        if (!host) network.CustomMessagingManager?.UnregisterNamedMessageHandler(RideMessage);
        if (!host) network.CustomMessagingManager?.UnregisterNamedMessageHandler(SeedMessage);
        if (seeds) seeds.Apply(0, 0);
        for (int i = 0; i < foods.Length; i++)
        {
            if (!foods[i]) continue;
            int owner = states[i].owner;
            if (owner >= 0 && actors[owner]) actors[owner].ReleaseFood(homes[i]);
            foods[i].transform.position = homes[i];
            foods[i].gameObject.SetActive(true);
            foods[i].Highlight(false);
        }
        foreach (var actor in actors) if (actor) actor.FoodSession = null;
    }
}
