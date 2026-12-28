#if UNITY_STANDALONE_WIN || UNITY_EDITOR_WIN
using System;
using System.Runtime.InteropServices;
using Steamworks;
using Unity.Netcode;
using UnityEngine;
using Sockets = Steamworks.SteamNetworkingSockets;
using State = Steamworks.ESteamNetworkingConnectionState;

// One authenticated Steam connection. NGO assigns its own client IDs above these transport IDs.
public sealed class SteamPairTransport : NetworkTransport
{
    const int Port = 371;
    public override ulong ServerClientId => 0;
    internal CSteamID Lobby, Owner;
    internal CSteamID Peer { get; private set; }
    HSteamListenSocket listener;
    HSteamNetConnection socket;
    Callback<SteamNetConnectionStatusChangedCallback_t> changes;
    readonly IntPtr[] messages = new IntPtr[1];
    byte[] buffer = new byte[2048];
    NetworkEvent pending;
    bool server, open, accepting;
    float acceptUntil;
    long lastUnreliable;
    ulong Remote => server ? 1UL : ServerClientId;

    public override void Initialize(NetworkManager networkManager = null)
    {
        pending = NetworkEvent.Nothing;
        changes = Callback<SteamNetConnectionStatusChangedCallback_t>.Create(OnStatus);
    }

    public override bool StartServer()
    {
        server = true;
        listener = Sockets.CreateListenSocketP2P(Port, 0, null);
        return listener != HSteamListenSocket.Invalid;
    }

    public override bool StartClient()
    {
        server = false;
        Peer = Owner;
        var identity = new SteamNetworkingIdentity();
        identity.SetSteamID(Owner);
        socket = Sockets.ConnectP2P(ref identity, Port, 0, null);
        return socket != HSteamNetConnection.Invalid;
    }

    internal static bool IsMember(CSteamID lobby, CSteamID user)
    {
        int count = SteamMatchmaking.GetNumLobbyMembers(lobby);
        for (int i = 0; i < count; ++i)
            if (SteamMatchmaking.GetLobbyMemberByIndex(lobby, i) == user) return true;
        return false;
    }

    void OnStatus(SteamNetConnectionStatusChangedCallback_t change)
    {
        var info = change.m_info;
        if (server && info.m_eState == State.k_ESteamNetworkingConnectionState_Connecting &&
            info.m_hListenSocket == listener)
        {
            var user = info.m_identityRemote.GetSteamID();
            if (socket != HSteamNetConnection.Invalid || pending != NetworkEvent.Nothing ||
                !user.IsValid() || SteamFriends.GetFriendRelationship(user) != EFriendRelationship.k_EFriendRelationshipFriend)
            {
                Sockets.CloseConnection(change.m_hConn, 1000, "Unavailable", false);
                return;
            }
            socket = change.m_hConn;
            Peer = user;
            // Lobby member notifications may arrive just after the P2P request.
            accepting = true;
            acceptUntil = Time.realtimeSinceStartup + 2;
        }
        if (change.m_hConn != socket) return;
        switch (info.m_eState)
        {
            case State.k_ESteamNetworkingConnectionState_Connected:
                if (info.m_identityRemote.GetSteamID() != Peer || !IsMember(Lobby, Peer))
                {
                    Drop();
                    return;
                }
                open = true;
                lastUnreliable = -1;
                pending = NetworkEvent.Connect;
                break;
            case State.k_ESteamNetworkingConnectionState_ClosedByPeer:
            case State.k_ESteamNetworkingConnectionState_ProblemDetectedLocally:
                Debug.Log("Steam connection ended (" + info.m_eEndReason + ")");
                Drop();
                break;
        }
    }

    public override NetworkEvent PollEvent(out ulong clientId, out ArraySegment<byte> payload, out float receiveTime)
    {
        clientId = Remote;
        receiveTime = Time.realtimeSinceStartup;
        payload = default;
        if (accepting)
        {
            if (IsMember(Lobby, Peer))
            {
                accepting = false;
                if (Sockets.AcceptConnection(socket) != EResult.k_EResultOK) Drop();
            }
            else if (receiveTime > acceptUntil) Drop();
        }
        if (pending != NetworkEvent.Nothing)
        {
            var result = pending;
            pending = NetworkEvent.Nothing;
            return result;
        }
        if (!open || Sockets.ReceiveMessagesOnConnection(socket, messages, 1) <= 0)
            return NetworkEvent.Nothing;
        try
        {
            var message = SteamNetworkingMessage_t.FromIntPtr(messages[0]);
            if (message.m_cbSize <= 0 || message.m_cbSize > 65536) return NetworkEvent.Nothing;
            if ((message.m_nFlags & Constants.k_nSteamNetworkingSend_Reliable) == 0)
            {
                if (message.m_nMessageNumber <= lastUnreliable) return NetworkEvent.Nothing;
                lastUnreliable = message.m_nMessageNumber;
            }
            if (buffer.Length < message.m_cbSize) buffer = new byte[message.m_cbSize];
            Marshal.Copy(message.m_pData, buffer, 0, message.m_cbSize);
            payload = new ArraySegment<byte>(buffer, 0, message.m_cbSize);
            return NetworkEvent.Data;
        }
        finally { SteamNetworkingMessage_t.Release(messages[0]); }
    }

    public override void Send(ulong clientId, ArraySegment<byte> payload, NetworkDelivery networkDelivery)
    {
        if (!open || clientId != Remote) return;
        bool reliable = networkDelivery != NetworkDelivery.Unreliable && networkDelivery != NetworkDelivery.UnreliableSequenced;
        int flags = reliable ? Constants.k_nSteamNetworkingSend_ReliableNoNagle : Constants.k_nSteamNetworkingSend_UnreliableNoNagle;
        var pin = GCHandle.Alloc(payload.Array, GCHandleType.Pinned);
        try
        {
            var result = Sockets.SendMessageToConnection(socket, pin.AddrOfPinnedObject() + payload.Offset,
                (uint)payload.Count, flags, out _);
            if (reliable && result != EResult.k_EResultOK) Drop();
        }
        finally { pin.Free(); }
    }

    public override ulong GetCurrentRtt(ulong clientId)
    {
        if (!open || clientId != Remote) return 0;
        var status = new SteamNetConnectionRealTimeStatus_t();
        var lane = new SteamNetConnectionRealTimeLaneStatus_t();
        Sockets.GetConnectionRealTimeStatus(socket, ref status, 0, ref lane);
        return (ulong)Math.Max(0, status.m_nPing);
    }

    internal void Drop()
    {
        if (socket == HSteamNetConnection.Invalid) return;
        if (open || !server) pending = NetworkEvent.Disconnect;
        Sockets.CloseConnection(socket, 1000, "Session ended", false);
        socket = HSteamNetConnection.Invalid;
        Peer = default;
        accepting = open = false;
    }

    public override void DisconnectLocalClient() => Drop();
    public override void DisconnectRemoteClient(ulong clientId)
    {
        if (clientId == Remote) Drop();
    }

    public override void Shutdown()
    {
        changes?.Dispose();
        changes = null;
        Drop();
        if (listener != HSteamListenSocket.Invalid) Sockets.CloseListenSocket(listener);
        listener = HSteamListenSocket.Invalid;
        pending = NetworkEvent.Nothing;
    }
}
#endif
