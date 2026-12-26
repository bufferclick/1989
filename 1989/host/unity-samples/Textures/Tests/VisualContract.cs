using System.Collections;
using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using Buffer.Roto.Textures;

public class VisualContract {
    [UnityTest] public IEnumerator SkinnedVerticesFollowOriginalBoneAndColliderStaysPut(){
        var dir=Directory.CreateDirectory(Path.Combine(Application.temporaryCachePath,"skin-check-"+System.Guid.NewGuid().ToString("N")));
        var host=new GameObject("Visual test service");var service=host.AddComponent<GrannyTextures>();service.Isolate(dir);var picked=Path.Combine(dir.FullName,"1989-picked-skin.glb");var accepted=Path.Combine(dir.FullName,"1989-skin.glb");
        try{
        var actor=new GameObject("Actor");var root=new GameObject("Root").transform;root.SetParent(actor.transform,false);
        var tip=new GameObject("Tip").transform;tip.SetParent(root,false);tip.localPosition=Vector3.up;
        var r=actor.AddComponent<SkinnedMeshRenderer>();var hit=actor.AddComponent<CapsuleCollider>();hit.radius=.32f;hit.height=1.8f;var hitBounds=hit.bounds;
        var animation=actor.AddComponent<Animation>();var clip=new AnimationClip{legacy=true};clip.SetCurve("Root/Tip",typeof(Transform),"localPosition.x",AnimationCurve.Linear(0,0,1,.75f));animation.AddClip(clip,"reach");var playing=animation.GetClip("reach");int clipId=playing.GetInstanceID();
        var old=r.sharedMesh=new Mesh{vertices=new[]{Vector3.zero,Vector3.right,Vector3.up},triangles=new[]{0,1,2},bindposes=new[]{Matrix4x4.identity,tip.worldToLocalMatrix*actor.transform.localToWorldMatrix}};
        r.bones=new[]{root,tip};r.rootBone=root;r.updateWhenOffscreen=true;
        var bytes=Resources.Load<TextAsset>("RotoTestSkin").bytes;File.WriteAllBytes(picked,bytes);service.OnSkinDocument("Selected");Assert.IsFalse(File.Exists(accepted));service.Bind(r);var next=r.sharedMesh;CollectionAssert.AreEqual(bytes,File.ReadAllBytes(accepted));Assert.AreNotSame(old,next);Assert.AreEqual(1,next.boneWeights[2].boneIndex0);
        var baked=new Mesh();playing.SampleAnimation(actor,0);r.BakeMesh(baked);var before=baked.vertices;playing.SampleAnimation(actor,1);r.BakeMesh(baked);var after=baked.vertices;
        Assert.That(after[2].x-before[2].x,Is.EqualTo(.75f).Within(.001));Assert.That((before[0]-after[0]).sqrMagnitude,Is.LessThan(1e-6f));
        Assert.AreSame(tip,r.bones[1]);Assert.AreSame(root,r.rootBone);Assert.AreEqual(clipId,animation.GetClip("reach").GetInstanceID());Assert.AreEqual(hitBounds,hit.bounds);Assert.AreEqual(1,actor.GetComponentsInChildren<Collider>().Length);
        tip.name="Wrong joint";Assert.Throws<InvalidDataException>(()=>RiggedSkin.Decode(bytes,r,old));Assert.AreSame(next,r.sharedMesh);tip.name="Tip";
        var wide=Resources.Load<TextAsset>("RotoWideSkin").bytes;File.WriteAllBytes(picked,wide);service.OnSkinDocument("Selected");var second=r.sharedMesh;Assert.AreNotSame(next,second);Assert.Greater(second.bounds.size.x,1.5f*next.bounds.size.x);CollectionAssert.AreEqual(wide,File.ReadAllBytes(accepted));
        var corrupt=(byte[])bytes.Clone();corrupt[8]++;Assert.Throws<InvalidDataException>(()=>RiggedSkin.Decode(corrupt,r,old));File.WriteAllBytes(picked,corrupt);service.OnSkinDocument("Selected");Assert.AreSame(second,r.sharedMesh);CollectionAssert.AreEqual(wide,File.ReadAllBytes(accepted));
        service.OnSkinDocument("Cancelled");Assert.AreSame(second,r.sharedMesh);service.Unbind(r);Assert.AreSame(old,r.sharedMesh);service.Bind(r);Assert.AreEqual(second.vertexCount,r.sharedMesh.vertexCount);Assert.AreEqual(hitBounds,hit.bounds);service.Restore();Assert.AreSame(old,r.sharedMesh);Assert.IsFalse(File.Exists(accepted));
        Object.Destroy(baked);Object.Destroy(actor);Object.Destroy(old);Object.Destroy(clip);
        }finally{Object.Destroy(host);if(dir.Exists)dir.Delete(true);}
        yield return null;
    }
}
