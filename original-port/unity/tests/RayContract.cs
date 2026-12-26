using System;
using System.Reflection;
using System.IO;
using System.Text.Json;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

static class RayContract {
    static void Call(Component script,string method)=>script.GetType().GetMethod(method,BindingFlags.Instance|BindingFlags.NonPublic).Invoke(script,null);
    static void Check(bool ok,string message){if(!ok)throw new Exception(message);}
    static GameObject Go(string name,bool active=true)=>new GameObject{name=name,activeSelf=active};
    static void Frame(PickRay ray){++Time.frameCount;Time.unscaledTime+=0.016f;Call(ray,"Update");}
    static ItemDefs Item(JsonElement rows,string name,bool equipped){
        var row=rows.GetProperty(name);
        return new ItemDefs{itemName=row.GetProperty("itemName").GetString(),itemInt=row.GetProperty("itemInt").GetInt32(),
            textHighlighted=row.GetProperty("textHighlighted").GetString(),handObject=Go(row.GetProperty("handObject").ToString(),equipped),
            dropPoint=Go(row.GetProperty("dropPoint").ToString()).transform,
            pickAudioClip=row.GetProperty("pickAudioClip").GetProperty("m_PathID").GetInt32()!=0 ? new AudioClip() : null};
    }
    static void VerifySpawn(GameObject wrapper,bool safe){
        var spawn=wrapper.GetComponent<ItemSpawn>();
        // The fixture supplies two serialized child references. Only ItemSpawn.Update
        // selects, detaches and pushes a child. Do not pretend this loads the prefab.
        spawn.safe=Go("safe reference",false); spawn.mas=Go("mas reference",false);
        foreach (var child in new[]{spawn.safe,spawn.mas}){
            child.transform.parent=wrapper.transform;child.transform.forward=new Vector3(0.6f,0f,-0.8f);child.AddComponent<Rigidbody>();
        }
        Call(spawn,"Update");Call(spawn,"Update");
        var selected=safe?spawn.safe:spawn.mas;var other=safe?spawn.mas:spawn.safe;var body=selected.GetComponent<Rigidbody>();
        Check(spawn.Spawned && wrapper.destroyed && selected.activeSelf && !selected.destroyed && !selected.transform.parent && !other.activeSelf && other.transform.parent==wrapper.transform,"wrong prefab child/detachment/destruction");
        Check(body.lastForce==new Vector3(3f,0f,-4f) && body.pushes==1 && other.GetComponent<Rigidbody>().pushes==0,"wrong drop impulse/ABI, or duplicate spawn");
        Check((bool)selected.GetComponent<SafeKeyResting>()==safe,"SafeKeyResting attached to wrong slot");
    }
    static int Main(string[] args){
        using var scene=JsonDocument.Parse(File.ReadAllText(args[0]));
        var cam=Go("camera");var doors=cam.AddComponent<DoorRay>();doors.RaycastDis=3f;
        var pick=cam.BeforeAwake<PickRay>();var inv=Go("inventory").AddComponent<Inventory>();
        var old=Item(scene.RootElement,"SafeKey",true);var next=Item(scene.RootElement,"MasterKey",false);
        inv.ItemDefs.Add(old);inv.ItemDefs.Add(next);var hand=next.handObject;var oldHand=old.handObject;
        inv.ItemsPrefab=Go("drop prefab");inv.Audio=Go("audio").AddComponent<AudioSource>();pick.Inventory=inv;
        pick.Player=Go("player");pick.Player.AddComponent<FallingHolder>();pick.HP=Go("puzzles").AddComponent<HandlePuzzles>();pick.WJ=Go("window").AddComponent<WindowJumping>();pick.PlayerStatus=Go("status").AddComponent<PlayerStatus>();
        pick.Button=Go("OthersActionButton",false);var button=pick.Button.AddComponent<Button>();pick.Drop1=Go("DropObjectAction",false);
        pick.Ring=Go("OthersHighlight",false);pick.EButton_Pick=pick.Ring.AddComponent<Image>();pick.EButton_Door=Go("door image",false).AddComponent<Image>();pick.EButtonWinch=Go("winch image",false).AddComponent<Image>();
        pick.T_HighlightItem=Go("label",false);var label=pick.T_HighlightItem.AddComponent<TMPro.TMP_Text>();
        pick.DropP=Go("current drop").transform;pick.DropPointGridsPos=Go("grid drop").transform;pick.DropPointNormalPos=Go("normal drop").transform;
        pick.LayersIncluded=1<<LayerMask.NameToLayer("Item");Call(pick,"Awake");
        var world=Go("seed root");var body=world.AddComponent<Rigidbody>();var seed=world.AddComponent<ItemSeedData>();seed.itemName=next.itemName;
        var child=Go("MasterKey collider");child.layer=LayerMask.NameToLayer("Item");var col=child.AddComponent<BoxCollider>();col.name=child.name;col.attachedRigidbody=body;
        var candidate=new RaycastHit{collider=col,distance=2f,point=new Vector3(0,0,2)};
        var door=Go("Window").AddComponent<BoxCollider>();var other=new RaycastHit{collider=door,distance=2f,point=candidate.point};
        int rays=0;bool atDoor=false,occluded=false,dropBlocked=false;
        Physics.ray=(dist,mask,q)=>{
            if(q!=QueryTriggerInteraction.Ignore) return dropBlocked?other:default;
            ++rays;
            if(atDoor)return other;
            if(occluded)return new RaycastHit{collider=Go("Wall").AddComponent<BoxCollider>(),distance=1f,point=new Vector3(0,0,1)};
            return world.destroyed?default:candidate;
        };
        Physics.sphere=(radius,mask)=>radius==0.6f && !world.destroyed?new[]{candidate}:Array.Empty<RaycastHit>();
        var hook=LegacyGameplayTouch.Bind(button,pick.MobilePrimaryDown);var finger=new PointerEventData{pointerId=11};
        occluded=true;Frame(pick);Check(!pick.Button.activeSelf,"pickup shown through an obstruction");occluded=false;
        col.boxHit=false;Frame(pick);Check(!pick.Button.activeSelf,"broad collider selected when its key box missed");col.boxHit=true;
        atDoor=true;Frame(pick);int calls=rays;Check(!pick.Button.activeSelf && pick.TryInteractionHit(true,out var hit) && hit.collider==door && rays==calls,"native door classification or shared frame cache");atDoor=false;
        Frame(pick);Check(pick.Button.activeSelf && label.text==next.textHighlighted && !hand.activeSelf && col.narrowCalls>0,"original item highlight before down");
        hook.OnPointerDown(finger);Frame(pick);
        Check(!finger.eligibleForClick && hand.activeSelf && !oldHand.activeSelf && world.destroyed && !child.destroyed,"before UP: did not equip and remove the rigidbody's actual seeded owner");
        Check(inv.Audio.sounds==1 && GameObject.drops.Count==1 && GameObject.drops[0].GetComponent<ItemSpawn>().CountItem==old.itemInt && pick.Drop1.activeSelf,"replace/drop/audio");
        VerifySpawn(GameObject.drops[0],true);
        var weights=Go("weight controller").AddComponent<WeightController>();UnityEngine.Object.findResult=weights;
        seed.OnDestroy();Check(weights.removed==seed,"actual seed owner was not notified to weight controller");
        for(int i=0;i<20;i++)Frame(pick);hook.OnPointerUp(finger);if(finger.eligibleForClick)button.onClick.Invoke();Frame(pick);
        Check(inv.Audio.sounds==1 && GameObject.drops.Count==1 && hand.activeSelf && button.onClick.count==0,"duplicate action on hold or UP");
        dropBlocked=true;pick.MobileDropDown();Frame(pick);Check(hand.activeSelf,"drop was allowed through a wall");
        dropBlocked=false;pick.MobileDropDown();Frame(pick);Check(!hand.activeSelf && !pick.Drop1.activeSelf && GameObject.drops.Count==2,"clear drop input did not drop");
        Check(GameObject.drops[1].GetComponent<ItemSpawn>().CountItem==next.itemInt,"lost MasterKey slot");VerifySpawn(GameObject.drops[1],false);
        Console.WriteLine("ORIGINAL_RAY_CONTRACT_OK: original PickRay.Update resolved controlled Physics hits; occlusion/key bounds/door ownership, pickup on held DOWN, replacement, correct destroyed object, no hold/UP repeat, blocked/allowed drop; ItemSpawn selected and detached the proper child, applied the impulse once. Host method execution, not an Android scene test.");return 0;
    }
}
