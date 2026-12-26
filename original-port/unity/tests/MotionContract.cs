using System;
using System.Reflection;
using UnityEngine;
using UnityEngine.EventSystems;

static class MotionContract
{
    static void Call(object o, string m, params object[] a) => o.GetType().GetMethod(m, BindingFlags.Instance|BindingFlags.NonPublic).Invoke(o,a);
    static void Check(bool ok, string message) { if (!ok) throw new Exception(message); }
    static bool Near(float a,float b) => Math.Abs(a-b)<0.00002f;
    static Touch Finger(int id,TouchPhase phase,float x,float dx=0,float dy=0)=> new Touch{fingerId=id,phase=phase,position=new Vector2(x,500),deltaPosition=new Vector2(dx,dy)};
    static void Frame(LegacyPlayerPad pad,MobileFPS fps,params Touch[] fingers){Input.samples=fingers;Call(pad,"Update");Call(fps,"Update");}
    static int Main()
    {
        var ring=new RectTransform{rect=new Rect{width=100,height=100},child=new RectTransform()};
        var pad=new LegacyPlayerPad{transform=ring}; Call(pad,"Awake");
        var controller=new CharacterController{isGrounded=true}; var fps=new MobileFPS{mobilePad=pad,characterController=controller,transform=new Transform(),playerCamera=new Transform(),CameraAnim=new Animation(),FallingHolder=new FallingHolder(),SystemDay=new Days{CurrentDay=3},groundCheck=new Transform()};
        Time.deltaTime=0.1f;PlayerPrefs.ints["Limping"]=1;Call(fps,"Awake");Call(fps,"OnEnable");
        Check(Near(fps.cameraRotationSpeed,1f),"default sensitivity"); PlayerViewSettings.SetSensitivity(2f); Check(Near(fps.cameraRotationSpeed,2f),"settings subscription");
        var contact=new PointerEventData(EventSystem.current){pointerId=4,position=new Vector2(0,25)};
        pad.OnInitializePotentialDrag(contact);pad.OnPointerDown(contact);Check(!contact.useDragThreshold && Near(pad.Move.y,0.5f),"DOWN must drive the authored ring immediately");
        var stranger=new PointerEventData(EventSystem.current){pointerId=6,position=new Vector2(-100,0)};
        pad.OnPointerDown(stranger);pad.OnDrag(stranger);pad.OnPointerUp(stranger);
        Frame(pad,fps,Finger(4,TouchPhase.Stationary,300),Finger(6,TouchPhase.Began,1800)); // over an action Button
        Check(Near(controller.steps[^1].z,0.3f) && fps.CameraAnim.last=="HeadBobAnimation2","half stick with before-release walking and day-3 bob");
        Frame(pad,fps,Finger(6,TouchPhase.Moved,1500,50,100));Check(Near(fps.rotationX,0),"button touch leaked into look");
        Frame(pad,fps,Finger(9,TouchPhase.Began,1350));
        Frame(pad,fps,Finger(9,TouchPhase.Moved,1360,10,30));
        Check(Near(fps.rotationX,-6f) && Near(controller.steps[^1].z,0.3f),"independent simultaneous walk/look");
        fps.InWeb=true;fps.IsCrouched=true;Frame(pad,fps,Finger(9,TouchPhase.Stationary,1360));
        Check(Near(fps.moveSpeed,0.3f) && Near(fps.CameraAnim["HeadBobAnimation"].speed,0.7f),"web/crouch rates");
        fps.FallingHolder.isFalling=true;controller.isGrounded=false;controller.steps.Clear();Frame(pad,fps);
        Check(!fps.isMoving && controller.steps.Count==2 && Near(controller.steps[1].y,-fps.FallSpeed*Time.deltaTime),"falling horizontal and gravity moves");
        fps.InElev=true;fps.ElevatorObj=new GameObject{transform=new Transform{position=new Vector3(0,4,0)}};
        Frame(pad,fps);fps.ElevatorObj.transform.position=new Vector3(0,5,0);Frame(pad,fps);Check(Near(controller.steps[^1].y,1f),"ride moving elevator without a gravity step");
        fps.AbleToMove=false;MotionEngine.Trap.Trapped=true;Frame(pad,fps,Finger(9,TouchPhase.Began,1200));Frame(pad,fps,Finger(9,TouchPhase.Moved,1200,0,5000));Check(Near(fps.rotationX,fps.minXRotation),"trapped player may look, clamped to original bound");
        int count=controller.steps.Count;Paused.IsPaused=true;Frame(pad,fps);Check(count==controller.steps.Count && Near(pad.Move.y,0f),"paused motion or stuck finger");
        Paused.IsPaused=false;pad.OnPointerDown(contact);pad.OnPointerUp(contact);Check(Near(pad.Move.y,0) && Near(((RectTransform)ring.child).anchoredPosition.y,0),"stick did not recenter");
        var stance=new CrouchHolder{controller=controller,transform=fps.transform,HolderF=fps.FallingHolder,FPS2=fps,Anim=new Animation(),Hold=new AudioSource(),StepsHold=new FootStep(),checkGround=new Transform(),UpCheck=new Transform(),mobileCrouch=new GameObject(),mobileStand=new GameObject()};
        Call(stance,"Start");fps.FallingHolder.isFalling=false;stance.MobilePostureDown(true);
        Check(stance.IsCrouched && fps.IsCrouched && stance.Hold.sounds==1 && stance.Anim.last=="PlayerHukarSig" && stance.mobileStand.activeSelf,"crouch not applied at DOWN");
        stance.MobilePostureDown(true);stance.MobilePostureDown(false);Check(stance.IsCrouched && stance.Hold.sounds==1,"duplicated crouch or interrupted clip gate");
        stance.routine.MoveNext();Physics.blocked=true;stance.MobilePostureDown(false);Check(stance.IsCrouched && Physics.capsuleCalls==1,"stood through ceiling");
        Physics.blocked=false;stance.MobilePostureDown(false);Check(!stance.IsCrouched && !fps.IsCrouched && stance.Hold.sounds==2 && stance.mobileCrouch.activeSelf,"clear stand input at DOWN");
        stance.routine.MoveNext();Call(stance,"Update");Check(Physics.sphereCalls==2,"lost second obstacle sphere");
        stance.WhichFloor(false,false,true);Check(stance.StepsHold.Water && !stance.StepsHold.Outside && !stance.StepsHold.House,"footstep surface flags");
        Call(fps,"OnDisable"); PlayerViewSettings.SetSensitivity(4);Check(Near(fps.cameraRotationSpeed,2f),"disabled controller still subscribed");
        Console.WriteLine("ORIGINAL_CONTROLLER_CONTRACT_OK: compiled Android input + MobileFPS; simultaneous walk/look, action finger exclusion, web/fall/lift, crouch/stand on down, animation/ceiling gates and release. Host engine-call fixture, not Unity physics or a device.");return 0;
    }
}
