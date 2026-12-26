// Restored from the v1.0.3 MobileFPS method windows and player-operands.json.gz.
// Original field names, types and serialized references; constructor constants at 0x3b9050.
using System.Collections;
using UnityEngine;

public class MobileFPS : MonoBehaviour
{
    public Transform playerCamera;

    public CharacterController characterController;

    public Camera playerCamera2;

    public Transform CamPivot;

    public float moveSpeed = 5f;

    public float SpeedMove = 6f;

    public float SpeedMoveCrouch = 6f;

    public float FallSpeed = 9.81f;

    public bool isMoving;

    private Vector3 moveDirection;

    public float cameraRotationSpeed = 2f;

    public float maxXRotation = 80f;

    public float minXRotation = -80f;

    public Animation CameraAnim;

    public bool RotateXReser;

    public float rotationX;

    public float SpeedFade;

    public bool IsCrouched;

    public bool isAllowedToMove = true;

    public bool AbleToMove = true;

    public bool CanFade;

    public bool CamK = true;

    public bool InWeb;

    public Transform groundCheck;

    public float groundCheckRadius = 0.1f;

    public LayerMask groundLayerMask;

    public FallingHolder FallingHolder;

    public PlayerStatus PS;

    public Days SystemDay;

    public AtticSpider AtticSpider;

    public GameObject PlayerStuff;

    public bool InElev;

    public float ElevatorYAxis;

    public Vector3 LastElevPos;

    public GameObject ElevatorObj;

    public bool WasOnPlatform;

    private int _groundMask;

    private bool _smoothMove;

    private bool _limping;

    private int _lastCrouchState = -1;

    private AnimationState _bob1;

    private AnimationState _bob2;

    private AnimationState _bob3;

    private RayRemoveTraps _trapRemoval;

    // v1.0.3 GameAssembly 0x3b6420 / 0x3b6670 / 0x3b6720.
    public void AdjustSpeed(float newSpeed) { cameraRotationSpeed = newSpeed; }

    private void OnEnable()
    {
        AdjustSpeed(PlayerViewSettings.Sensitivity);
        PlayerViewSettings.SensitivityChanged += AdjustSpeed;
    }

    private void OnDisable() { PlayerViewSettings.SensitivityChanged -= AdjustSpeed; }

    // Android supplies axes to the same controller; it doesn't move the player itself.
#if UNITY_ANDROID
    [System.NonSerialized] internal LegacyPlayerPad mobilePad;
#endif

    private void Awake() // 0x3b67c0
    {
        _trapRemoval = playerCamera ? playerCamera.GetComponentInChildren<RayRemoveTraps>(true) : null;
        _smoothMove = PlayerPrefs.GetInt("SmoothM", 0) == 1;
        _limping = PlayerPrefs.GetInt("Limping", 0) == 1;
        int a = LayerMask.NameToLayer("Default"), b = LayerMask.NameToLayer("Noisy");
        _groundMask = (a < 0 ? 0 : 1 << a) | (b < 0 ? 0 : 1 << b);
        if (CameraAnim)
        {
            _bob1 = CameraAnim["HeadBobAnimation"];
            _bob2 = CameraAnim["HeadBobAnimation2"];
            _bob3 = CameraAnim["HeadBobAnimation3"];
        }
#if !UNITY_ANDROID
        Cursor.lockState = CursorLockMode.Locked;
        Cursor.visible = false;
#endif
    }

    private void Start() // 0x3b82b0
    {
#if !UNITY_ANDROID
        Cursor.visible = false;
#endif
    }

    public void DragHead() { StartCoroutine(DragHeadTimer()); } // 0x3b6e70

    // Factory 0x3b6f20, state machine MoveNext 0x3b90f0. Use a real Unity
    // coroutine rather than editing the compiler-generated iterator skeleton.
    private IEnumerator DragHeadTimer()
    {
        CamK = false;
        yield return new WaitForSeconds(0.35f);
        rotationX = SignedPitch(playerCamera.localEulerAngles.x);
        playerCamera.localRotation = Quaternion.Euler(rotationX, 0f, 0f);
        CamK = true;
    }

    private static float SignedPitch(float angle) { return angle > 180f ? angle - 360f : angle; } // 0x3b8300
    public void ReserRotation() { CanFade = true; } // original spelling, 0x3b7c40

    public void ResetRotation() // 0x3b7c50
    {
        if (CameraAnim) CameraAnim.enabled = false;
        rotationX = 0f;
        playerCamera.localRotation = Quaternion.Euler(0f, 0f, 0f);
        if (CameraAnim) CameraAnim.enabled = true;
    }

    public void ResetRotationSlendrina() // 0x3b7f30
    {
        if (CameraAnim) CameraAnim.enabled = false;
        rotationX = SignedPitch(playerCamera.localEulerAngles.x);
        playerCamera.localRotation = Quaternion.Euler(rotationX, 0f, 0f);
        if (CameraAnim) CameraAnim.enabled = true;
    }

    private void GetTouchInput() // 0x3b6fc0. The shipped "touch" method reads mouse axes on PC.
    {
        Vector2 delta;
#if UNITY_ANDROID
        delta = mobilePad && mobilePad.isActiveAndEnabled ? mobilePad.Look : Vector2.zero;
#else
        delta = new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y"));
#endif
        rotationX = Mathf.Clamp(rotationX - delta.y * cameraRotationSpeed, minXRotation, maxXRotation);
        playerCamera.localRotation = Quaternion.Euler(rotationX, 0f, 0f);
        transform.rotation *= Quaternion.Euler(0f, delta.x * cameraRotationSpeed, 0f);
    }

    private void HandlePlayerMovement() // 0x3b74c0
    {
        Vector2 axis;
#if UNITY_ANDROID
        axis = mobilePad && mobilePad.isActiveAndEnabled ? mobilePad.Move : Vector2.zero;
#else
        axis = _smoothMove
            ? new Vector2(Input.GetAxis("Horizontal"), Input.GetAxis("Vertical"))
            : new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
#endif
        Vector3 local = new Vector3(axis.x, 0f, axis.y);
        if (local.sqrMagnitude > 1f) local.Normalize();
        Vector3 world = transform.TransformDirection(local * moveSpeed);
        moveDirection.x = world.x;
        moveDirection.z = world.z;
        isMoving = world.sqrMagnitude > 0f;
    }

    public void ApplyFinalMovements() // 0x3b6430 (public path also used by neighbouring scripts)
    {
        if (!isMoving || !isAllowedToMove || !AbleToMove || (FallingHolder && FallingHolder.isFalling))
            moveDirection.x = moveDirection.z = 0f;
        characterController.Move(new Vector3(moveDirection.x, 0f, moveDirection.z) * Time.deltaTime);
    }

    public void HandleVerticalMovement() // 0x3b7820: a second Move, not accumulated gravitational acceleration
    {
        if (!characterController.isGrounded)
            characterController.Move(Vector3.down * FallSpeed * Time.deltaTime);
    }

    public void OnControllerColliderHit(ControllerColliderHit OBJ) // 0x3b79d0
    {
        if (!OBJ.collider || OBJ.moveDirection.y < -0.2f) return;
        Rigidbody body = OBJ.collider.attachedRigidbody;
        if (body && !body.isKinematic)
            body.velocity = new Vector3(OBJ.moveDirection.x, 0f, OBJ.moveDirection.z) * 3.6f;
    }

    private void UpdateHeadBob() // 0x3b8320
    {
        if (!CameraAnim) return;
        if (!isMoving) { CameraAnim.CrossFade("idle"); return; }
        int day = _limping && SystemDay ? (int)SystemDay.CurrentDay : 0;
        CameraAnim.CrossFade(day == 3 ? "HeadBobAnimation2" : day == 4 || day == 5 ? "HeadBobAnimation3" : "HeadBobAnimation");
    }

    private void Update() // 0x3b8560. Preserve the original order of Move, look, lift and gravity.
    {
        SpeedMove = InWeb ? 1f : 6f;
        SpeedMoveCrouch = InWeb ? 0.3f : 2.8f;
        if (Paused.IsPaused) return;
        bool ground = groundCheck && Physics.CheckSphere(groundCheck.position, groundCheckRadius, _groundMask);
        if (CanFade && playerCamera)
        {
            Vector3 a = playerCamera.localEulerAngles;
            a.x = Mathf.Lerp(SignedPitch(a.x), 0f, SpeedFade * Time.deltaTime);
            playerCamera.localEulerAngles = a;
        }
        bool falling = FallingHolder && FallingHolder.isFalling;
        int crouch = IsCrouched ? 1 : 0;
        if (_lastCrouchState != crouch)
        {
            _lastCrouchState = crouch;
            float rate = IsCrouched ? 0.7f : 1f;
            if (_bob1) _bob1.speed = rate;
            if (_bob2) _bob2.speed = rate;
            if (_bob3) _bob3.speed = rate;
        }
        moveSpeed = falling ? 0f : IsCrouched ? SpeedMoveCrouch : SpeedMove;
        if (isAllowedToMove && AbleToMove)
        {
            HandlePlayerMovement();
            characterController.Move(new Vector3(moveDirection.x, 0f, moveDirection.z) * Time.deltaTime);
        }
        else
        {
            isMoving = false;
            moveDirection.x = moveDirection.z = 0f;
        }
        UpdateHeadBob();
        if (CamK && isAllowedToMove && (AbleToMove || (_trapRemoval && _trapRemoval.Trapped))) GetTouchInput();
        if (InElev && ElevatorObj)
        {
            if (!WasOnPlatform) { LastElevPos = ElevatorObj.transform.position; WasOnPlatform = true; }
            characterController.Move(ElevatorObj.transform.position - LastElevPos);
            moveDirection.y = 0f;
            LastElevPos = ElevatorObj.transform.position;
            return;
        }
        if (!ground) HandleVerticalMovement();
    }
}
