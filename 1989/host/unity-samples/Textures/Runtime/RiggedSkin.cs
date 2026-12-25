// Project-side Unity 2022.3 component library, NOT a .roto payload.
// Import a deliberately narrow binary glTF profile; never instantiate the input scene.
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace Buffer.Roto.Textures {
    public static class RiggedSkin {
        public const int MaxBytes = 8*1024*1024;
        const int MaxVertices=60000, MaxIndices=180000;
        // glTF field names are case sensitive. Unknown optional metadata is never executed.
#pragma warning disable 0649
        [Serializable] class Asset { public string version; }
        [Serializable] class BufferInfo { public int byteLength; public string uri; }
        [Serializable] class View { public int buffer, byteOffset, byteLength, byteStride; }
        [Serializable] class Sparse { public int count; }
        [Serializable] class Access { public int bufferView, byteOffset, componentType, count; public string type; public bool normalized; public Sparse sparse; }
        [Serializable] class Node { public string name; }
        [Serializable] class Skin { public int[] joints; public int inverseBindMatrices; }
        [Serializable] class Attributes { public int POSITION,NORMAL,TEXCOORD_0,JOINTS_0,WEIGHTS_0; }
        [Serializable] class Primitive { public Attributes attributes; public int indices, mode; }
        [Serializable] class Shape { public Primitive[] primitives; }
        [Serializable] class Doc { public Asset asset; public BufferInfo[] buffers; public View[] bufferViews; public Access[] accessors; public Node[] nodes; public Skin[] skins; public Shape[] meshes; public string[] extensionsRequired; }
#pragma warning restore 0649
        static void Need(bool ok,string why){if(!ok)throw new InvalidDataException(why);}
        static uint U32(byte[] b,int i){return (uint)(b[i]|b[i+1]<<8|b[i+2]<<16|b[i+3]<<24);}
        static int Int(byte[] b,int i){uint n=U32(b,i);Need(n<=int.MaxValue,"Unexpected length");return (int)n;}
        static int U16(byte[] b,int i){return b[i]|b[i+1]<<8;}
        static float F32(byte[] b,int i){float v=BitConverter.ToSingle(b,i);Need(!float.IsNaN(v)&&!float.IsInfinity(v),"Non-finite skin coordinate");return v;}
        struct Column {
            public byte[] data;public int at,stride,unit,count;
            public int Offset(int i,int channel){return at+i*stride+unit*channel;}
            public float F(int i,int c){return F32(data,Offset(i,c));}
            public int U(int i,int c){int p=Offset(i,c);return unit==1?data[p]:U16(data,p);}
        }
        static Column Read(Doc d,byte[] b,int bin,int id,string shape,int width,int limit,params int[] formats){
            Need(id>=0&&id<d.accessors.Length,"Missing mesh accessor");var a=d.accessors[id];
            Need(a!=null&&a.type==shape&&a.count>=1&&a.count<=limit&&!a.normalized&&(a.sparse==null||a.sparse.count==0)&&Array.IndexOf(formats,a.componentType)>=0,"Unsupported accessor: "+shape);
            Need(a.bufferView>=0&&a.bufferView<d.bufferViews.Length,"Missing buffer view");var v=d.bufferViews[a.bufferView];
            int unit=a.componentType==5126?4:a.componentType==5121?1:2;
            Need(v!=null&&v.buffer==0&&v.byteOffset>=0&&v.byteLength>0&&(long)v.byteOffset+v.byteLength<=d.buffers[0].byteLength,"Buffer view outside GLB");
            int stride=v.byteStride==0?unit*width:v.byteStride;
            Need(a.byteOffset>=0&&stride>=unit*width&&stride<=252&&stride%unit==0&&((long)a.byteOffset+v.byteOffset)%unit==0&&
                 (long)a.byteOffset+(long)(a.count-1)*stride+unit*width<=v.byteLength,"Accessor exceeds its buffer view");
            return new Column{data=b,at=bin+v.byteOffset+a.byteOffset,stride=stride,unit=unit,count=a.count};
        }
        public static Mesh Decode(byte[] bytes,SkinnedMeshRenderer target,Mesh original){
            Need(BitConverter.IsLittleEndian&&target&&original,"A live rig and its original mesh are required");
            Need(bytes!=null&&bytes.Length>=32&&bytes.Length<=MaxBytes&&U32(bytes,0)==0x46546c67&&U32(bytes,4)==2&&Int(bytes,8)==bytes.Length,"Expected bounded GLB 2.0");
            int j=Int(bytes,12);Need(j>0&&j<=1024*1024&&j%4==0&&j<=bytes.Length-28&&U32(bytes,16)==0x4e4f534a,"Invalid JSON chunk");
            int bin=28+j,bl=Int(bytes,20+j);Need(bl>0&&bl%4==0&&bl==bytes.Length-bin&&U32(bytes,24+j)==0x004e4942,"Expected exactly one BIN chunk");
            var d=JsonUtility.FromJson<Doc>(new UTF8Encoding(false,true).GetString(bytes,20,j));
            Need(d!=null&&d.asset!=null&&d.asset.version=="2.0"&&(d.extensionsRequired==null||d.extensionsRequired.Length==0)&&d.meshes!=null&&d.meshes.Length==1&&d.meshes[0]!=null&&
                 d.meshes[0].primitives!=null&&d.meshes[0].primitives.Length==1&&d.skins!=null&&d.skins.Length==1&&d.buffers!=null&&d.buffers.Length==1&&d.buffers[0]!=null&&
                 string.IsNullOrEmpty(d.buffers[0].uri)&&d.buffers[0].byteLength<=bl&&d.buffers[0].byteLength>=bl-3&&d.nodes!=null&&d.nodes.Length<=4096&&d.accessors!=null&&d.accessors.Length<=256&&d.bufferViews!=null&&d.bufferViews.Length<=256,"Use one embedded, uncompressed skinned triangle primitive");
            var prim=d.meshes[0].primitives[0];var skin=d.skins[0];
            // Require an explicit TRIANGLES mode. JsonUtility maps an omitted mode to 0;
            // the example writer explicitly emits 4. Never interpret POINTS as triangles.
            Need(prim!=null&&prim.mode==4&&prim.attributes!=null&&skin!=null&&skin.joints!=null&&skin.joints.Length>0&&skin.joints.Length<=256,"Missing skinned TRIANGLES primitive");
            var a=prim.attributes;
            Need(new HashSet<int>{a.POSITION,a.NORMAL,a.TEXCOORD_0,a.JOINTS_0,a.WEIGHTS_0,prim.indices,skin.inverseBindMatrices}.Count==7,"Expected seven distinct accessors");
            var pos=Read(d,bytes,bin,a.POSITION,"VEC3",3,MaxVertices,5126);var norm=Read(d,bytes,bin,a.NORMAL,"VEC3",3,MaxVertices,5126);
            var uv=Read(d,bytes,bin,a.TEXCOORD_0,"VEC2",2,MaxVertices,5126);var joints=Read(d,bytes,bin,a.JOINTS_0,"VEC4",4,MaxVertices,5121,5123);
            var weights=Read(d,bytes,bin,a.WEIGHTS_0,"VEC4",4,MaxVertices,5126);var indices=Read(d,bytes,bin,prim.indices,"SCALAR",1,MaxIndices,5121,5123);
            var binds=Read(d,bytes,bin,skin.inverseBindMatrices,"MAT4",16,256,5126);int n=pos.count;
            Need(n>=3&&norm.count==n&&uv.count==n&&joints.count==n&&weights.count==n&&indices.count%3==0&&binds.count==skin.joints.Length,"Inconsistent mesh tables");
            var bones=target.bones;var rest=original.bindposes;Need(bones.Length>0&&bones.Length==rest.Length,"Original rig has no matching bind poses");
            var byName=new Dictionary<string,int>(StringComparer.Ordinal);for(int i=0;i<bones.Length;i++){Need(bones[i]&&!byName.ContainsKey(bones[i].name),"Ambiguous original skeleton");byName.Add(bones[i].name,i);}
            var map=new int[binds.count];var seen=new HashSet<int>();for(int i=0;i<map.Length;i++){
                int k=skin.joints[i];Need(k>=0&&k<d.nodes.Length&&d.nodes[k]!=null&&!string.IsNullOrEmpty(d.nodes[k].name)&&byName.TryGetValue(d.nodes[k].name,out map[i])&&seen.Add(map[i]),"Unknown or duplicated joint");
                // glTF uses column-major matrices. Our exporter convention reflects Z;
                // rest transforms must agree, not merely the joint names or count.
                for(int col=0;col<4;col++)for(int row=0;row<4;row++){
                    float v=binds.F(i,col*4+row)*((row==2)^(col==2)?-1:1),expected=rest[map[i]][row,col];
                    Need(Mathf.Abs(v-expected)<=.001f*Mathf.Max(1,Mathf.Abs(expected)),"Incompatible bind pose for "+d.nodes[k].name);
                }
            }
            var verts=new Vector3[n];var normals=new Vector3[n];var tex=new Vector2[n];var bw=new BoneWeight[n];
            for(int i=0;i<n;i++){
                verts[i]=new Vector3(pos.F(i,0),pos.F(i,1),-pos.F(i,2));Need(verts[i].sqrMagnitude<=1000000,"Vertex outside import budget");
                Vector3 v=new Vector3(norm.F(i,0),norm.F(i,1),-norm.F(i,2));Need(v.sqrMagnitude>.8f&&v.sqrMagnitude<1.2f,"Invalid normal");normals[i]=v.normalized;tex[i]=new Vector2(uv.F(i,0),1f-uv.F(i,1));
                int j0=joints.U(i,0),j1=joints.U(i,1),j2=joints.U(i,2),j3=joints.U(i,3);Need(Math.Max(Math.Max(j0,j1),Math.Max(j2,j3))<map.Length,"Weight references absent joint");
                float w0=weights.F(i,0),w1=weights.F(i,1),w2=weights.F(i,2),w3=weights.F(i,3),sum=w0+w1+w2+w3;
                Need(Math.Min(Math.Min(w0,w1),Math.Min(w2,w3))>=0&&Math.Abs(sum-1)<.002,"Expected normalized skin weights");
                bw[i]=new BoneWeight{boneIndex0=map[j0],boneIndex1=map[j1],boneIndex2=map[j2],boneIndex3=map[j3],weight0=w0/sum,weight1=w1/sum,weight2=w2/sum,weight3=w3/sum};
            }
            var tri=new int[indices.count];for(int i=0;i<tri.Length;i+=3){int x=indices.U(i,0),y=indices.U(i+1,0),z=indices.U(i+2,0);Need(Math.Max(x,Math.Max(y,z))<n,"Triangle references missing vertex");tri[i]=x;tri[i+1]=z;tri[i+2]=y;}
            var mesh=new Mesh{name="Imported Granny visual"};try{mesh.vertices=verts;mesh.normals=normals;mesh.uv=tex;mesh.bindposes=rest;mesh.boneWeights=bw;mesh.triangles=tri;mesh.RecalculateBounds();return mesh;}
            catch{UnityEngine.Object.Destroy(mesh);throw;}
        }
    }
}
