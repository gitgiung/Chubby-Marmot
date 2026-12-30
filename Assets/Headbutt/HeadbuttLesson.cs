using System.IO;
using UnityEngine;
using UnityEngine.Video;

// A local cutscene, even in a pair: the other player's simulation keeps running.
[DisallowMultipleComponent]
public sealed class HeadbuttLesson : MonoBehaviour
{
    [SerializeField] MarmotMovement player;
    [SerializeField] Animator trainer;
    [SerializeField] GameObject stones;
    [SerializeField] GameObject rubble;
    [SerializeField, Min(.5f)] float radius = 1.8f;

    VideoPlayer video;
    bool watching, waitForExit;
    double deadline;
    long lastFrame;

    void Start()
    {
        if (!player || !trainer || !stones || !rubble)
        {
            Debug.LogError("Headbutt lesson is missing scene references.", this);
            enabled = false;
            return;
        }
        if (player.HasHeadbutt) ShowAftermath();
    }

    void Update()
    {
        if (watching)
        {
            if (!player || !player.isActiveAndEnabled)
            {
                Finish(false);
                return;
            }
            if (video.frame != lastFrame)
            {
                lastFrame = video.frame;
                deadline = Time.realtimeSinceStartupAsDouble + 10;
            }
            else if (Time.realtimeSinceStartupAsDouble > deadline)
                Failed(video, "Playback timed out.");
            return;
        }

        if (!player || !player.isActiveAndEnabled || player.HasHeadbutt) return;
        float distance = (player.transform.position - transform.position).sqrMagnitude;
        if (distance > radius * radius)
        {
            waitForExit = false;
            return;
        }
        if (waitForExit || !player.OnGround || player.Riding || player.IsEating || player.WatchingLesson) return;

        waitForExit = true;
        video = gameObject.AddComponent<VideoPlayer>();
        video.playOnAwake = false;
        video.isLooping = false;
        video.renderMode = VideoRenderMode.APIOnly;
        video.audioOutputMode = VideoAudioOutputMode.Direct;
        video.source = VideoSource.Url;
        video.url = Path.Combine(Application.streamingAssetsPath, "HeadbuttLesson.mp4");
        video.loopPointReached += Completed;
        video.errorReceived += Failed;
        deadline = Time.realtimeSinceStartupAsDouble + 15;
        lastFrame = -1;
        watching = true;
        player.SetWatchingLesson(true);
        video.Play();
    }

    void OnGUI()
    {
        if (!watching || Event.current.type != EventType.Repaint || !video.texture) return;
        var screen = new Rect(0, 0, Screen.width, Screen.height);
        int depth = GUI.depth;
        GUI.depth = -1000;
        GUI.DrawTexture(screen, Texture2D.blackTexture);
        GUI.DrawTexture(screen, video.texture, ScaleMode.ScaleToFit, false);
        GUI.depth = depth;
    }

    void Completed(VideoPlayer source) => Finish(true);

    void Failed(VideoPlayer source, string reason)
    {
        Debug.LogWarning($"Headbutt lesson stopped: {reason} Leave and approach again to retry.", this);
        Finish(false);
    }

    void OnDisable() => Finish(false);

    void Finish(bool completed)
    {
        if (!watching) return;
        watching = false;
        if (player) player.SetWatchingLesson(false);
        if (video)
        {
            video.loopPointReached -= Completed;
            video.errorReceived -= Failed;
            video.Stop();
            Destroy(video);
        }
        if (!completed || !player) return;
        player.HasHeadbutt = true;
        ShowAftermath();
    }

    void ShowAftermath()
    {
        stones.SetActive(false);
        rubble.SetActive(true);
        trainer.Play("Base Layer.Train", 0, 0);
        trainer.speed = 0;
    }
}

