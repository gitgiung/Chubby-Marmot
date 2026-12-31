#if UNITY_STANDALONE_WIN || UNITY_EDITOR_WIN
using System;
using System.Collections.Generic;
using Steamworks;
using UnityEngine;
using UnityEngine.InputSystem;
using Match = Steamworks.SteamMatchmaking;

public sealed class SteamPairLobby : MonoBehaviour
{
    const string Protocol = "Chubby-Marmot/headbutt-1";
    const string Key = "chubby_marmot_protocol";
    const EFriendFlags Friends = EFriendFlags.k_EFriendFlagImmediate;
    enum Stage { Offline, Menu, Creating, Joining, Host, Guest, Closing }
    Stage stage;
    CSteamID lobby, invited, inviter, owner;
    bool initialized, choosing, overlay;
    string notice;
    float deadline, nextCheck;
    MarmotMovement player;
    MarmotCamera orbit;
    Vector3 spawn;
    Quaternion facing;
    LocalMarmotPair pair;
    SteamPairTransport transport;
    CallResult<LobbyCreated_t> created;
    CallResult<LobbyEnter_t> entered;
    Callback<GameLobbyJoinRequested_t> requested;
    Callback<LobbyInvite_t> invitation;
    Callback<GameOverlayActivated_t> overlayChange;
    readonly List<CSteamID> friends = new();
    Vector2 scroll;

#if MARMOT_STEAM_PAIR
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Launch()
    {
        var args = Environment.GetCommandLineArgs();
        if (Array.IndexOf(args, "-marmotHost") >= 0 || Array.IndexOf(args, "-marmotGuest") >= 0) return;
        new GameObject("Steam Pair Lobby").AddComponent<SteamPairLobby>();
    }
#endif

    void Start()
    {
        Application.runInBackground = true;
        player = FindAnyObjectByType<MarmotMovement>();
        orbit = Camera.main.GetComponent<MarmotCamera>();
        spawn = player.transform.position;
        facing = player.transform.rotation;
        player.enabled = orbit.enabled = false;
        InitializeSteam();
    }

    void InitializeSteam()
    {
        try
        {
            var result = SteamAPI.InitEx(out var error);
            if (result != ESteamAPIInitResult.k_ESteamAPIInitResult_OK)
            {
                Debug.LogWarning("Steam init: " + result + " " + error);
                notice = "Start Steam, sign in and retry.  " + result;
                return;
            }
        }
        catch (Exception ex) when (ex is DllNotFoundException || ex is EntryPointNotFoundException || ex is BadImageFormatException)
        {
            notice = "Steam library missing or incompatible. Extract the entire build.";
            Debug.LogException(ex);
            return;
        }
        initialized = true;
        if (SteamUtils.GetAppID().m_AppId != 480)
        {
            notice = "Wrong Steam App ID. Check steam_appid.txt and relaunch.";
            SteamAPI.Shutdown();
            initialized = false;
            return;
        }
        created = CallResult<LobbyCreated_t>.Create(Created);
        entered = CallResult<LobbyEnter_t>.Create(Entered);
        requested = Callback<GameLobbyJoinRequested_t>.Create(r => Join(r.m_steamIDLobby));
        invitation = Callback<LobbyInvite_t>.Create(Invited);
        overlayChange = Callback<GameOverlayActivated_t>.Create(e =>
        {
            overlay = e.m_bActive != 0;
            UpdateControls();
        });
        SteamNetworkingUtils.InitRelayNetworkAccess();
        stage = Stage.Menu;
        notice = "Host a game or wait here for an invitation.";
        var args = Environment.GetCommandLineArgs();
        int index = Array.IndexOf(args, "+connect_lobby");
        if (index >= 0 && index + 1 < args.Length && ulong.TryParse(args[index + 1], out ulong id))
            Join(new CSteamID(id));
    }

    static bool Friend(CSteamID user) => user.IsValid() &&
        SteamFriends.GetFriendRelationship(user) == EFriendRelationship.k_EFriendRelationshipFriend;

    void Invited(LobbyInvite_t e)
    {
        if (stage != Stage.Menu || e.m_ulGameID != 480) return;
        var sender = new CSteamID(e.m_ulSteamIDUser);
        if (!Friend(sender)) return;
        inviter = sender;
        invited = new CSteamID(e.m_ulSteamIDLobby);
    }

    void Host()
    {
        if (stage != Stage.Menu) return;
        stage = Stage.Creating;
        notice = "Creating a private lobby...";
        deadline = Time.unscaledTime + 25;
        created.Set(Match.CreateLobby(ELobbyType.k_ELobbyTypePrivate, 2));
    }

    void Created(LobbyCreated_t result, bool failed)
    {
        if (stage != Stage.Creating || failed || result.m_eResult != EResult.k_EResultOK)
        {
            if (result.m_ulSteamIDLobby != 0) Match.LeaveLobby(new CSteamID(result.m_ulSteamIDLobby));
            End("Could not create lobby. " + result.m_eResult);
            return;
        }
        lobby = new CSteamID(result.m_ulSteamIDLobby);
        owner = SteamUser.GetSteamID();
        if (!Match.SetLobbyData(lobby, Key, Protocol) || !Match.SetLobbyData(lobby, "marmot_host", owner.ToString()))
        {
            End("Could not publish lobby settings.");
            return;
        }
        Begin(true);
    }

    void Join(CSteamID target)
    {
        if (stage != Stage.Menu || !target.IsValid() || !target.IsLobby()) return;
        stage = Stage.Joining;
        notice = "Joining Steam lobby...";
        deadline = Time.unscaledTime + 25;
        entered.Set(Match.JoinLobby(target));
    }

    void Entered(LobbyEnter_t e, bool failed)
    {
        if (failed || e.m_EChatRoomEnterResponse != (uint)EChatRoomEnterResponse.k_EChatRoomEnterResponseSuccess)
        {
            End("Cannot join. Ask the host for a new invitation.");
            return;
        }
        lobby = new CSteamID(e.m_ulSteamIDLobby);
        owner = Match.GetLobbyOwner(lobby);
        if (stage != Stage.Joining || Match.GetLobbyData(lobby, Key) != Protocol ||
            Match.GetLobbyData(lobby, "marmot_host") != owner.ToString() ||
            Match.GetLobbyMemberLimit(lobby) != 2 || !Friend(owner))
        {
            End("Not a compatible Marmot lobby. Check the build and host.");
            return;
        }
        Begin(false);
    }

    void Begin(bool host)
    {
        var session = new GameObject("Steam Marmot Pair");
        transport = session.AddComponent<SteamPairTransport>();
        transport.Lobby = lobby;
        transport.Owner = owner;
        pair = session.AddComponent<LocalMarmotPair>();
        stage = host ? Stage.Host : Stage.Guest;
        deadline = Time.unscaledTime + 35;
        player.transform.SetPositionAndRotation(spawn, facing);
        if (!pair.Begin(player, host, transport))
        {
            End("Could not start the Steam connection.");
            return;
        }
        notice = null;
        UpdateControls();
    }

    void UpdateControls()
    {
        bool playing = (stage == Stage.Host || stage == Stage.Guest) && !choosing && !overlay;
        if (player) player.enabled = playing;
        if (orbit) orbit.enabled = playing;
    }

    void Update()
    {
        if (!initialized) return;
        SteamAPI.RunCallbacks();
        var keys = Keyboard.current;
        float now = Time.unscaledTime;
        if (stage == Stage.Closing)
        {
            if (!pair) stage = Stage.Menu;
            return;
        }
        if (stage == Stage.Creating || stage == Stage.Joining)
        {
            if (now > deadline) End("Steam timed out. Please retry.");
            return;
        }
        if (stage != Stage.Host && stage != Stage.Guest) return;
        if (now >= nextCheck)
        {
            nextCheck = now + .5f;
            if (!SteamUser.BLoggedOn() || Match.GetLobbyOwner(lobby) != owner ||
                !SteamPairTransport.IsMember(lobby, SteamUser.GetSteamID()))
            {
                End("Steam lobby closed.");
                return;
            }
            if (stage == Stage.Host && transport.Peer.IsValid() && !SteamPairTransport.IsMember(lobby, transport.Peer))
                transport.Drop();
            if (stage == Stage.Guest)
            {
                if (pair.HasPose) deadline = now + 5;
                if (now > deadline || !pair.GetComponent<Unity.Netcode.NetworkManager>().IsListening)
                {
                    End("Host disconnected. Ask for a new invitation.");
                    return;
                }
            }
        }
        if (overlay || keys == null) return;
        if (keys.f10Key.wasPressedThisFrame) { End("Left the lobby."); return; }
        if (stage != Stage.Host) return;
        if (pair.ConnectedToPeer || (choosing && keys.escapeKey.wasPressedThisFrame))
        {
            if (choosing) ToggleFriends();
            return;
        }
        if (keys.f7Key.wasPressedThisFrame) ToggleFriends();
        if (keys.f6Key.wasPressedThisFrame)
        {
            if (SteamUtils.IsOverlayEnabled()) SteamFriends.ActivateGameOverlayInviteDialog(lobby);
            else if (!choosing) ToggleFriends();
        }
    }

    void ToggleFriends()
    {
        choosing = !choosing;
        UpdateControls();
        if (!choosing) return;
        notice = null;
        friends.Clear();
        int count = SteamFriends.GetFriendCount(Friends);
        for (int i = 0; i < count; i++)
        {
            var user = SteamFriends.GetFriendByIndex(i, Friends);
            if (SteamFriends.GetFriendPersonaState(user) != EPersonaState.k_EPersonaStateOffline)
                friends.Add(user);
        }
    }

    void End(string reason)
    {
        notice = reason;
        Debug.Log("Steam pair: " + reason);
        choosing = false;
        stage = Stage.Closing;
        UpdateControls();
        if (pair)
        {
            pair.ResetFood();
            pair.GetComponent<Unity.Netcode.NetworkManager>().Shutdown(true);
            transport.Shutdown();
            Destroy(pair.gameObject);
        }
        if (lobby.IsValid()) Match.LeaveLobby(lobby);
        lobby = invited = default;
    }

    void OnGUI()
    {
        if (stage == Stage.Host || stage == Stage.Guest)
        {
            GUI.Box(new Rect(12, 42, 320, 25), stage == Stage.Host && !pair.ConnectedToPeer
                ? "F6   Steam invite     F7   Friends     F10   Leave" : "Steam co-op     |     F10   Leave");
            if (!choosing) return;
        }
        float width = Mathf.Min(Screen.width - 24, 420);
        float height = Mathf.Min(Screen.height - 24, choosing ? 360 : 206);
        GUILayout.BeginArea(new Rect((Screen.width - width) / 2, (Screen.height - height) / 2, width, height), GUI.skin.box);
        GUILayout.Space(10);
        GUILayout.Label("CHUBBY MARMOT     /     STEAM CO-OP     /     2 PLAYERS");
        GUILayout.Space(6);
        if (!string.IsNullOrEmpty(notice)) GUILayout.Label(notice);
        if (stage == Stage.Offline && GUILayout.Button("Retry Steam", GUILayout.Height(36))) InitializeSteam();
        else if (stage == Stage.Menu)
        {
            if (!SteamUser.BLoggedOn()) GUILayout.Label("Sign in to Steam to play.");
            else
            {
                if (GUILayout.Button("Host private game", GUILayout.Height(38))) Host();
                if (invited.IsValid() && GUILayout.Button("Join " + SteamFriends.GetFriendPersonaName(inviter), GUILayout.Height(36)))
                    Join(invited);
            }
        }
        else if (choosing)
        {
            scroll = GUILayout.BeginScrollView(scroll);
            if (friends.Count == 0) GUILayout.Label("No online friends. Reopen this list to refresh.");
            foreach (var user in friends)
                if (GUILayout.Button("Invite     " + SteamFriends.GetFriendPersonaName(user), GUILayout.Height(30)))
                    notice = Match.InviteUserToLobby(lobby, user) ? "Invitation sent." : "Could not send invitation.";
            GUILayout.EndScrollView();
            if (GUILayout.Button("Back", GUILayout.Height(30))) ToggleFriends();
        }
        if (!choosing && GUILayout.Button("Quit", GUILayout.Height(28))) Application.Quit();
        GUILayout.EndArea();
    }

    void OnDestroy()
    {
        if (!initialized) return;
        if (transport) transport.Shutdown();
        if (lobby.IsValid()) Match.LeaveLobby(lobby);
        requested.Dispose();
        invitation.Dispose();
        overlayChange.Dispose();
        created.Dispose();
        entered.Dispose();
        SteamAPI.Shutdown();
    }
}
#endif
