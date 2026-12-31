using UnityEngine;

public sealed class GluttonyLesson : MarmotLesson
{
    [SerializeField] GameObject hungry;
    [SerializeField] GameObject satisfied;
    float messageUntil;
    string message;

    protected override string Movie => "GluttonyLesson.mp4";
    protected override bool Learned => player.HasGluttony;
    protected override bool Ready => hungry && satisfied;

    protected override void Start()
    {
        base.Start();
        if (enabled) player.GluttonyTeacher = this;
    }

    protected override void Complete()
    {
        player.HasGluttony = true;
        hungry.SetActive(false);
        satisfied.SetActive(true);
        Show("폭식 습득!  바게트나 쿠키를 먹으면 살이 쪄요.");
    }

    internal void Hint() => Show("식탁 앞의 마른 아저씨에게 폭식을 배워 보세요.");

    void Show(string text)
    {
        message = text;
        messageUntil = Time.unscaledTime + 4f;
    }

    protected override void OnGUI()
    {
        base.OnGUI();
        if (!player || player.WatchingLesson || Time.unscaledTime >= messageUntil) return;
        GUI.Box(new Rect(Screen.width * .5f - 160, Screen.height - 96, 320, 32), message);
    }
}
