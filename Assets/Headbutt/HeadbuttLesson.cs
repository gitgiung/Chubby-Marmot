using UnityEngine;

public sealed class HeadbuttLesson : MarmotLesson
{
    [SerializeField] Animator trainer;
    [SerializeField] GameObject stones;
    [SerializeField] GameObject rubble;

    protected override string Movie => "HeadbuttLesson.mp4";
    protected override bool Learned => player.HasHeadbutt;
    protected override bool Ready => trainer && stones && rubble;

    protected override void Complete()
    {
        player.HasHeadbutt = true;
        stones.SetActive(false);
        rubble.SetActive(true);
        trainer.Play("Base Layer.Train", 0, 0);
        trainer.speed = 0;
    }
}
