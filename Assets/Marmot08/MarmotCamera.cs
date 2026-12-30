using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(Camera)), DisallowMultipleComponent]
public sealed class MarmotCamera : MonoBehaviour
{
    [SerializeField] Transform target;
    [SerializeField, Min(0.5f)] float distance = 3.4f;
    [SerializeField, Min(0.5f)] float minDistance = 1.2f;
    [SerializeField, Min(0.5f)] float maxDistance = 7f;
    [SerializeField, Min(0)] float zoomStep = 0.4f;
    [SerializeField] float focusHeight = 0.38f;
    [SerializeField, Min(0)] float scoutLift = 0.3f;
    [SerializeField, Min(0)] float mouseSensitivity = 0.16f;
    [SerializeField, Min(0)] float stickSpeed = 130f;
    InputAction look, scroll;
    float zoomDistance;
    float yaw, pitch;
    Vector3 focus;
    bool mouseLook;
    public bool MouseLookActive => mouseLook && isActiveAndEnabled;
    public float ScoutAmount { get; set; }
    internal Transform RideView { get; set; }
    internal bool WatchingLesson { get; set; }

    void OnEnable()
    {
        look = InputSystem.actions.FindAction("Player/Look", true);
        scroll = InputSystem.actions.FindAction("UI/ScrollWheel", true);
        zoomDistance = distance;
        yaw = transform.eulerAngles.y;
        pitch = Mathf.DeltaAngle(0, transform.eulerAngles.x);
        focus = target.position + Vector3.up * focusHeight;
        SetMouseLook(true);
    }

    void SetMouseLook(bool active)
    {
        mouseLook = active;
        Cursor.lockState = active ? CursorLockMode.Locked : CursorLockMode.None;
        Cursor.visible = !active;
    }

    void OnDisable() => SetMouseLook(false);

    void OnApplicationFocus(bool focused)
    {
        if (!focused && mouseLook) SetMouseLook(false);
    }

    Vector2 ReadLook()
    {
        if (Keyboard.current?.escapeKey.wasPressedThisFrame == true)
        {
            SetMouseLook(false);
            return Vector2.zero;
        }
        if (!mouseLook && Mouse.current?.leftButton.wasPressedThisFrame == true)
        {
            SetMouseLook(true);
            return Vector2.zero;
        }

        Vector2 delta = look.ReadValue<Vector2>();
        if (look.activeControl?.device is Mouse)
            return mouseLook ? delta * mouseSensitivity : Vector2.zero;
        return delta * (stickSpeed * Time.deltaTime);
    }

    void LateUpdate()
    {
        if (WatchingLesson) return;
        if (RideView)
        {
            var center = RideView.TransformPoint(new Vector3(0, 1.11f, 0));
            var eye = RideView.TransformPoint(new Vector3(1.03f, 1.75f, -3.52f));
            float blend = 1 - Mathf.Exp(-8 * Time.deltaTime);
            transform.SetPositionAndRotation(Vector3.Lerp(transform.position, eye, blend),
                Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(center - eye), blend));
            focus = target.position + Vector3.up * focusHeight;
            return;
        }
        Vector2 delta = ReadLook();
        if (!target || Time.deltaTime <= 0) return;

        yaw += delta.x;
        pitch = Mathf.Clamp(pitch - delta.y, 5f, 70f);
        Quaternion rotation = Quaternion.Euler(pitch, yaw, 0);
        // Keep the paws in frame even at the closest zoom.
        float lift = Mathf.Min(scoutLift, zoomDistance * 0.15f) * ScoutAmount;
        Vector3 desired = target.position + Vector3.up * (focusHeight + lift);
        focus = (desired - focus).sqrMagnitude > 9f ? desired :
            Vector3.Lerp(focus, desired, 1f - Mathf.Exp(-14f * Time.deltaTime));

        if (mouseLook)
        {
            float ticks = scroll.ReadValue<Vector2>().y;
            distance = Mathf.Clamp(distance - ticks * zoomStep, minDistance, Mathf.Max(minDistance, maxDistance));
        }
        zoomDistance = Mathf.Lerp(zoomDistance, distance, 1f - Mathf.Exp(-16f * Time.deltaTime));

        Vector3 back = rotation * Vector3.back;
        float length = zoomDistance;
        if (Physics.SphereCast(focus, 0.1f, back, out var hit, zoomDistance,
            Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
            length = Mathf.Max(0.05f, hit.distance - 0.03f);
        transform.SetPositionAndRotation(focus + back * length, rotation);
    }
}
