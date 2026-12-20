// v1.0.3 CrouchHolder, PC 0x3150f0..0x316e80. Keep every serialized field.
using System.Collections;
using UnityEngine;

public class CrouchHolder : MonoBehaviour
{
	public CharacterController controller;

	public MobileFPS FPS2;

	public FallingHolder HolderF;

	public FootStep StepsHold;

	public KeyCode CrouchKey;

	public Transform checkGround;

	public Animation Cam;

	public Animation Anim;

	public AnimationClip ResetAnimation;

	public AudioClip C;

	public AudioClip S;

	public AudioSource Hold;

	public bool On1;

	public bool On2;

	public bool isCrouching;

	public bool IsCrouched;

	public bool Starter = true;

	public bool Disabled;

	public Transform UpCheck;

	public float RadiusSphere = 0.5f;

	public float RadiusSphere2 = 0.5f;

	public float RadiusSphere3 = 2f;

	public bool IsBelow;

	public LayerMask MasksCrouch;

	public Vector3 originalCenter;

	public float originalHeight;

	public Vector3 originalPosition;

    public bool CanStandUp() // 0x3150f0
    {
        float radius = controller.radius;
        Vector3 center = transform.position + controller.center;
        return !Physics.CheckCapsule(center + Vector3.up * radius,
            center + Vector3.up * (originalHeight - radius), radius, MasksCrouch, QueryTriggerInteraction.Ignore);
    }

    public void CheckForObstaclesAbove() // 0x315550; the PC code issues both casts.
    {
        bool first = Physics.SphereCast(UpCheck.position, RadiusSphere, Vector3.up, out _, 1f);
        bool second = Physics.SphereCast(UpCheck.position, RadiusSphere2 * 1.5f, Vector3.up, out _, 1f);
        IsBelow = first || second;
    }

    private IEnumerator Crouch() // MoveNext 0x316b60
    {
        yield return new WaitForSeconds(Anim.GetClip("PlayerHukarSig").length);
        Starter = true;
    }

    private IEnumerator Stand() // MoveNext 0x316d10
    {
        yield return new WaitForSeconds(Anim.GetClip("PlayerReserSig").length);
        Starter = true;
    }

    private void Start() // 0x315c20
    {
        originalCenter = controller.center;
        originalHeight = controller.height;
        if (PlayerPrefs.GetInt("GlitchesAndShit", 0) == 1) {
            Anim.RemoveClip("PlayerReserSig");
            Anim.AddClip(ResetAnimation, "PlayerReserSig");
        }
    }

    public void StartCrouch() // 0x315e70
    {
        if (!Starter) return;
        Starter = false;
        Hold.PlayOneShot(C);
        isCrouching = true;
        Anim.Play("PlayerHukarSig");
        StartCoroutine(Crouch());
        FPS2.IsCrouched = true;
    }

    private void BeginStand(float speed)
    {
        IsCrouched = false;
        Hold.PlayOneShot(S);
        Starter = false;
        On2 = true;
        isCrouching = false;
        Anim["PlayerReserSig"].speed = speed;
        Anim.Play("PlayerReserSig");
        StartCoroutine(Stand());
        FPS2.IsCrouched = false;
    }

    public void CrouchStopJumpscare() { BeginStand(1.5f); } // 0x3159d0: does not check Starter.
    public void StopCrouch() { if (Starter) BeginStand(1f); } // 0x315fa0

    private void RequestPosture(bool crouch)
    {
        // 0x316120: both keyboard and the added Android edge obey this gate.
        if (IsCrouched == crouch || !HolderF || HolderF.isLanding || HolderF.isFalling || Disabled || Paused.IsPaused || !Starter) return;
        if (crouch) { StartCrouch(); IsCrouched = true; }
        else if (PlayerPrefs.GetInt("GlitchesAndShit", 0) == 0 ? CanStandUp() : !IsBelow) StopCrouch();
    }

#if UNITY_ANDROID
    [System.NonSerialized] internal GameObject mobileCrouch, mobileStand;
    internal void MobilePostureDown(bool crouch) { if (isActiveAndEnabled) { RequestPosture(crouch); SyncMobileButtons(); } }
    private void SyncMobileButtons()
    {
        // The two original objects display the current stance, not newly drawn icons.
        if (mobileCrouch && mobileCrouch.activeSelf == IsCrouched) mobileCrouch.SetActive(!IsCrouched);
        if (mobileStand && mobileStand.activeSelf != IsCrouched) mobileStand.SetActive(IsCrouched);
    }
#endif

    private void Update()
    {
        if (Input.GetKeyDown(CrouchKey)) RequestPosture(!IsCrouched);
        CheckForObstaclesAbove();
#if UNITY_ANDROID
        SyncMobileButtons();
#endif
        if (!Physics.Raycast(checkGround.position, Vector3.down, out RaycastHit ground, 1f)) return;
        Debug.DrawRay(checkGround.position, Vector3.down, Color.yellow);
        Collider hit = ground.collider;
        if (hit.CompareTag("grus")) WhichFloor(true, false, false);
        else if (hit.CompareTag("golv") || hit.CompareTag("Noice")) WhichFloor(false, true, false);
        else if (hit.CompareTag("water")) WhichFloor(false, false, true);
    }

    public void WhichFloor(bool outside, bool house, bool water) // 0x316ab0
    {
        StepsHold.Outside = outside; StepsHold.House = house; StepsHold.Water = water;
    }
}
