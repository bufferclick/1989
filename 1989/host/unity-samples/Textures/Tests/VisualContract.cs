using System.Collections;
using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Buffer.Roto.Textures;

public class VisualContract {
    [UnityTest] public IEnumerator SkinnedVerticesFollowOriginalBoneAndColliderStaysPut(){
        var actor=new GameObject("Actor");var root=new GameObject("Root").transform;root.SetParent(actor.transform,false);
        var tip=new GameObject("Tip").transform;tip.SetParent(root,false);tip.localPosition=Vector3.up;
        var r=actor.AddComponent<SkinnedMeshRenderer>();var hit=actor.AddComponent<CapsuleCollider>();hit.radius=.32f;hit.height=1.8f;var hitBounds=hit.bounds;
        var animation=actor.AddComponent<Animation>();var clip=new AnimationClip{legacy=true};clip.SetCurve("Root/Tip",typeof(Transform),"localPosition.x",AnimationCurve.Linear(0,0,1,.75f));animation.AddClip(clip,"reach");
        var old=r.sharedMesh=new Mesh{vertices=new[]{Vector3.zero,Vector3.right,Vector3.up},triangles=new[]{0,1,2},bindposes=new[]{Matrix4x4.identity,tip.worldToLocalMatrix*actor.transform.localToWorldMatrix}};
        r.bones=new[]{root,tip};r.rootBone=root;r.updateWhenOffscreen=true;
        var bytes=Resources.Load<TextAsset>("RotoTestSkin").bytes;var next=RiggedSkin.Decode(bytes,r,old);Assert.AreNotSame(old,next);Assert.AreEqual(1,next.boneWeights[2].boneIndex0);
        r.sharedMesh=next;var baked=new Mesh();clip.SampleAnimation(actor,0);r.BakeMesh(baked);var before=baked.vertices;clip.SampleAnimation(actor,1);r.BakeMesh(baked);var after=baked.vertices;
        Assert.That(after[2].x-before[2].x,Is.EqualTo(.75f).Within(.001));Assert.That((before[0]-after[0]).sqrMagnitude,Is.LessThan(1e-6f));
        Assert.AreSame(tip,r.bones[1]);Assert.AreSame(root,r.rootBone);Assert.AreSame(clip,animation.GetClip("reach"));Assert.AreEqual(hitBounds,hit.bounds);Assert.AreEqual(1,actor.GetComponentsInChildren<Collider>().Length);
        tip.name="Wrong joint";Assert.Throws<InvalidDataException>(()=>RiggedSkin.Decode(bytes,r,old));Assert.AreSame(next,r.sharedMesh);tip.name="Tip";
        var corrupt=(byte[])bytes.Clone();corrupt[8]++;Assert.Throws<InvalidDataException>(()=>RiggedSkin.Decode(corrupt,r,old));r.sharedMesh=old;
        Object.Destroy(baked);Object.Destroy(next);Object.Destroy(actor);Object.Destroy(old);Object.Destroy(clip);yield return null;
    }
}
