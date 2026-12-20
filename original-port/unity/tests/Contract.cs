using System;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

internal static class Contract
{
    static void Check(bool ok,string message) { if (!ok) throw new Exception(message); }
    static int Main()
    {
        var press = new PickRay.InteractionPress();
        var door = new PickRay.InteractionPress();
        var go = new GameObject(); var button = go.AddComponent<Button>();
        var hook = LegacyGameplayTouch.Bind(button, () => press.TouchDown());
        var hit = new Collider(); var other = new Collider();
        var finger = new PointerEventData { pointerId=7 };
        var previous = new ItemDefs { itemName="previous", itemInt=17, handObject=new GameObject(), dropPoint=new Transform { position=new Vector3 { x=1.5f }, rotation=new Quaternion { w=1f } } };
        var next = new ItemDefs { itemName="vase", handObject=new GameObject(), pickAudioClip=new AudioClip() };
        var inventory = new Inventory { Audio=new AudioSource(), ItemsPrefab=new GameObject() };
        inventory.ItemDefs.Add(null); inventory.ItemDefs.Add(previous); inventory.ItemDefs.Add(next);
        previous.handObject.SetActive(true);
        Check(inventory.GetItem("VASE")==null && inventory.GetItem("vase")==next,"original case-sensitive lookup");
        inventory.PickupItem("absent"); Check(previous.handObject.activeSelf,"unknown pickup mutated hand");
        Time.frameCount=10; Time.unscaledTime=12;
        hook.OnPointerDown(finger);
        Check(!door.Read(hit,KeyCode.E,true),"pickup crossed to the door ray");
        // Fixture supplies a ready hit, as PickRay.Update does at its Read call.
        // Do NOT substitute this line for the game's raycast/interaction switch.
        Check(press.Read(hit,KeyCode.E,true),"finger down was not accepted on the first ready read");
        inventory.PickupItem("vase");
        Check(next.handObject.activeSelf && !previous.handObject.activeSelf && inventory.Audio.sounds==1,"before UP: inventory hand + original pickup audio");
        var dropped=GameObject.drops[0];
        Check(dropped.GetComponent<ItemSpawn>().CountItem==17 && dropped.pose.Item1.x==1.5f && dropped.pose.Item2.w==1f,"old item spawn, id and pose");
        for (int i=0;i<20;i++) { ++Time.frameCount; Time.unscaledTime+=0.016f; hook.OnPointerDown(finger); Check(!press.Read(hit,KeyCode.E,true),"held contact repeated"); }
        hook.OnPointerUp(finger);
        if (finger.eligibleForClick) button.onClick.Invoke(); // the StandaloneInputModule release gate
        Check(button.onClick.count==0 && !press.Read(hit,KeyCode.E,true),"UP fired a second action");

        finger.eligibleForClick=true; hook.OnPointerDown(finger); hook.OnPointerUp(finger); ++Time.frameCount;
        Check(press.Read(hit,KeyCode.E,true),"short tap lost when EventSystem ran after the ray");
        press.TouchDown(); Time.frameCount+=2; Check(!press.Read(hit,KeyCode.E,true),"stale edge after a pause");
        press.TouchDown(); Check(!press.Read(null,KeyCode.E,true) && !press.Read(hit,KeyCode.E,true),"touch without hit retargeted");
        press.TouchDown(); Check(!press.Read(hit,KeyCode.E,false),"ignored original readiness");
        Time.unscaledTime+=0.05f; Check(press.Read(hit,KeyCode.E,true),"lost original same-target buffer");
        press.TouchDown(); Check(!press.Read(hit,KeyCode.E,false) && !press.Read(other,KeyCode.E,true),"buffer crossed targets");
        press.TouchDown(); press.Read(hit,KeyCode.E,false); Time.unscaledTime+=0.13f;
        Check(!press.Read(hit,KeyCode.E,true),"expired press accepted");
        Input.keyDown=true; Check(press.Read(hit,KeyCode.E,true),"lost original keyboard path");Input.keyDown=false;
        button.interactable=false;hook.OnPointerDown(finger);Check(!press.Read(hit,KeyCode.E,true),"disabled button accepted touch");
        button.interactable=true;LegacyGameplayTouch.Bind(button,null); hook.OnPointerDown(finger);
        Check(button.onClick.count==1,"existing event did not dispatch on DOWN");hook.OnPointerUp(finger);
        Check(GameObject.drops.Count==1 && inventory.Audio.sounds==1,"duplicate equip/drop");
        Console.WriteLine("HELD_PICKUP_CONTRACT_OK: original Inventory changed hand before UP; no action on hold or release. Host method fixture, not a running Unity scene."); return 0;
    }
}
