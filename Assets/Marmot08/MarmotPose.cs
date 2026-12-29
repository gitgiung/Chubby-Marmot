using Unity.Netcode;
using UnityEngine;

// A complete pose also works as the first packet after joining or losing updates.
internal struct MarmotPose : INetworkSerializeByMemcpy
{
    static readonly int Moving = Animator.StringToHash("Moving");
    static readonly int Running = Animator.StringToHash("Running");
    static readonly int JumpPhase = Animator.StringToHash("JumpPhase");

    public Vector3 position;
    public float yaw;
    public float weight;
    int state;
    float time, jump;
    int gait, pickup;

    public MarmotPose(Animator source)
    {
        position = source.transform.position;
        yaw = source.transform.eulerAngles.y;
        weight = source.GetComponent<MarmotMovement>().Weight;
        var info = State(source);
        state = info.fullPathHash;
        time = info.normalizedTime;
        jump = source.GetFloat(JumpPhase);
        gait = source.GetBool(Running) ? 2 : source.GetBool(Moving) ? 1 : 0;
        pickup = source.speed == FoodCarry.PickupSpeed ? 1 : 0;
    }

    static AnimatorStateInfo State(Animator animator) => animator.IsInTransition(0)
        ? animator.GetNextAnimatorStateInfo(0) : animator.GetCurrentAnimatorStateInfo(0);

    public bool ValidFor(Animator target) => position.sqrMagnitude < 1e8f &&
        yaw >= 0 && yaw <= 360 && weight >= 0 && weight <= 1 && jump >= 0 && jump <= 1 &&
        gait >= 0 && gait <= 2 && (uint)pickup <= 1 && Mathf.Abs(time) < 1e6f && target.HasState(0, state);

    public void ApplyAnimation(Animator target, bool first)
    {
        var actor = target.GetComponent<MarmotMovement>();
        if (actor.Riding) return;
        actor.SetWeight(weight);
        target.speed = pickup == 1 ? FoodCarry.PickupSpeed : 1f;
        target.SetBool(Moving, gait != 0);
        target.SetBool(Running, gait == 2);
        target.SetFloat(JumpPhase, jump);
        var current = State(target);
        if (first) target.Play(state, 0, time);
        else if (current.fullPathHash != state) target.CrossFade(state, .06f, 0, time);
        else if (!target.IsInTransition(0) && Mathf.Abs(current.normalizedTime - time) > .12f)
            target.Play(state, 0, time);
    }
}
