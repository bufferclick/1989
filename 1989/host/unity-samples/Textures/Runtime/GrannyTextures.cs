using System;
using System.IO;
using UnityEngine;
using UnityEngine.UI;

[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("Buffer.Roto.Textures.Tests")]
namespace Buffer.Roto.Textures {
    // One persistent service, with a menu Button and a gameplay renderer bound
    // independently. Choosing a document at the title does not spawn an actor.
    public sealed class GrannyTextures : MonoBehaviour {
        public static GrannyTextures Instance {get;private set;}
        public string Status {get;private set;}="Original Granny visual";
        public event Action<string> Changed;
        SkinnedMeshRenderer target; Mesh original,generated; Bounds authoredBounds; bool pending;
        DirectoryInfo testDir;
        // Injection for the engine test. Never point a test at a real player's chosen skin.
        internal void Isolate(DirectoryInfo empty){if(target||pending||!empty.Exists||empty.GetFileSystemInfos().Length!=0)throw new InvalidOperationException();testDir=empty;}
        string Accepted => Path.Combine(testDir==null?Application.persistentDataPath:testDir.FullName,"1989-skin.glb");
        string Picked { get {
            if(testDir!=null)return Path.Combine(testDir.FullName,"1989-picked-skin.glb");
#if UNITY_ANDROID && !UNITY_EDITOR
            using(var unity=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))using(var a=unity.GetStatic<AndroidJavaObject>("currentActivity"))using(var picker=new AndroidJavaClass("app.buffer.roto.SkinDocuments"))return picker.CallStatic<string>("picked",a);
#else
            return Path.Combine(Application.temporaryCachePath,"1989-picked-skin.glb");
#endif
        } }
        void Awake(){if(Instance && Instance!=this){Destroy(gameObject);return;}Instance=this;gameObject.name="1989 Textures";DontDestroyOnLoad(gameObject);}
        void Tell(string s){Status=s;Changed?.Invoke(s);}
        public void Pick(){
#if UNITY_ANDROID && !UNITY_EDITOR
            using(var unity=new AndroidJavaClass("com.unity3d.player.UnityPlayer"))using(var a=unity.GetStatic<AndroidJavaObject>("currentActivity"))using(var picker=new AndroidJavaClass("app.buffer.roto.SkinDocuments")){picker.CallStatic("pick",a);}
#elif UNITY_EDITOR
            var path=UnityEditor.EditorUtility.OpenFilePanel("Replacement Granny visual","","glb");if(path.Length==0)return;
            try{var bytes=ReadBounded(path);File.WriteAllBytes(Picked,bytes);OnSkinDocument("Selected");}catch(Exception e){Tell("Not selected: "+e.Message);}
#else
            Tell("No document picker installed for this platform");
#endif
        }
        [UnityEngine.Scripting.Preserve] public void OnSkinDocument(string result){if(result!="Selected"){Tell(result);return;}pending=true;if(target)Load();else Tell("Selected. Will check the rig when Granny loads.");}
        static byte[] ReadBounded(string path){using(var f=File.OpenRead(path)){if(f.Length<32||f.Length>RiggedSkin.MaxBytes)throw new InvalidDataException("Expected a GLB of 32 bytes to 8 MiB");using(var r=new BinaryReader(f)){int n=(int)f.Length;var b=r.ReadBytes(n);if(b.Length!=n||f.ReadByte()!=-1)throw new IOException("Document changed");return b;}}}
        public void Bind(SkinnedMeshRenderer visual){if(!visual||!visual.sharedMesh)throw new ArgumentException("Missing live Granny renderer");if(target==visual)return;Unbind(target);target=visual;original=visual.sharedMesh;authoredBounds=visual.localBounds;Load();}
        public void Unbind(SkinnedMeshRenderer visual){if(target!=visual)return;if(target&&generated){target.sharedMesh=original;target.localBounds=authoredBounds;}if(generated)Destroy(generated);generated=null;target=null;original=null;}
        void Load(){if(!target)return;var file=pending?Picked:Accepted;if(!File.Exists(file)){pending=false;return;}
            bool candidate=pending;pending=false;Mesh next=null;try{
                var bytes=ReadBounded(file);next=RiggedSkin.Decode(bytes,target,original);
                if(candidate){var tmp=Accepted+".new";try{File.WriteAllBytes(tmp,bytes);if(File.Exists(Accepted))File.Replace(tmp,Accepted,null);else File.Move(tmp,Accepted);}finally{if(File.Exists(tmp))File.Delete(tmp);}}
                var previous=generated;var bounds=authoredBounds;bounds.Encapsulate(next.bounds);target.sharedMesh=generated=next;target.localBounds=bounds;next=null;if(previous)Destroy(previous);
                Tell("Granny visual applied · "+generated.vertexCount+" vertices");
            }catch(Exception e){if(next)Destroy(next);if(candidate&&!generated&&File.Exists(Accepted))Load();Tell("Visual not changed: "+e.Message);}
        }
        public void Restore(){try{if(File.Exists(Accepted))File.Delete(Accepted);pending=false;if(target){target.sharedMesh=original;target.localBounds=authoredBounds;}if(generated)Destroy(generated);generated=null;Tell("Original Granny visual restored");}catch(IOException e){Tell("Could not restore: "+e.Message);}}
        void OnDestroy(){if(Instance!=this)return;Unbind(target);Instance=null;}
    }
}
