package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs
import kotlin.math.sqrt

/** Sign-time reader for a rigged GLB in the live stock bind space.
 * Produces vertex streams, not Unity object bytes. Nothing in a file selects a game object,
 * asset path, material, component, callback, bind matrix for the game, or code to execute. */
internal class SkinMesh(val vertices:ByteArray, val indices:ByteArray, val count:Int, val triangles:Int, val inputVertices:Int, val inputTriangles:Int,val albedo:ByteArray?=null,val twoSidedPaint:Boolean=false) {
    companion object {
        const val NV=4096; const val NI=24576
        internal class Column(val bytes:ByteBuffer,val start:Int,val count:Int,val stride:Int,val unit:Int, val normalized:Boolean=false){
            fun f(i:Int,c:Int)=if(normalized)u(i,c)/(if(unit==1)255f else 65535f) else bytes.getFloat(start+i*stride+c*4).also{need(it.isFinite(),"Non-finite skin value")}
            fun u(i:Int,c:Int):Int {if(unit==0)return i;val at=start+i*stride+c*unit;return if(unit==1)bytes.get(at).toInt() and 255 else if(unit==2)bytes.getShort(at).toInt() and 65535 else bytes.getInt(at).also{need(it>=0,"Index out of range")}}
        }
        fun decode(data:ByteArray,rig:JSONArray)=decode(ByteBuffer.wrap(data),rig)
        fun decode(source:ByteBuffer,rig:JSONArray,pixels:((ByteBuffer,Int)->IntArray)?=null):SkinMesh {
            val data=GltfData(source);val doc=data.doc;val nodes=data.nodes
            // Preserve canonical Granny exports and the streaming dense reducer. Never
            // silently reinterpret a malformed canonical model as a different skeleton.
            val names=doc.optJSONArray("skins")?.optJSONObject(0)?.optJSONArray("joints")
            val stock=(0 until rig.length()).associateBy{rig.getJSONObject(it).getString("name")}
            if(doc.optJSONArray("skins")?.length()!=1 || doc.getJSONArray("meshes").length()!=1 || doc.one("meshes").getJSONArray("primitives").length()!=1 || names==null || !(0 until names.length()).all{nodes.getJSONObject(integer(names.get(it))).optString("name") in stock} || (doc.optJSONArray("materials")?.length()?:0)>0)
                return SceneSkin.fit(data,rig,pixels)
            val prim=doc.one("meshes").one("primitives");val skin=doc.one("skins");val a=prim.getJSONObject("attributes");need(prim.n("mode",4)==4,"Use indexed triangles")
            val ids=listOf(a.n("POSITION"),a.n("NORMAL"),a.n("TEXCOORD_0"),a.n("JOINTS_0"),a.n("WEIGHTS_0"),prim.n("indices"),skin.n("inverseBindMatrices"));need(ids.toSet().size==7,"Missing or aliased geometry columns")
            val pos=data.read(ids[0],"VEC3",3,Int.MAX_VALUE,5126);val norm=data.read(ids[1],"VEC3",3,Int.MAX_VALUE,5126);val uv=data.read(ids[2],"VEC2",2,Int.MAX_VALUE,5126,5121,5123);val joints=data.read(ids[3],"VEC4",4,Int.MAX_VALUE,5121,5123);val weights=data.read(ids[4],"VEC4",4,Int.MAX_VALUE,5126,5121,5123)
            val ix=data.read(ids[5],"SCALAR",1,Int.MAX_VALUE,5121,5123,5125);val inv=data.read(ids[6],"MAT4",16,39,5126);val n=pos.count
            need(n>=3 && listOf(norm,joints,uv,weights).all{it.count==n} && ix.count%3==0 && inv.count==names.length() && rig.length()==39,"Inconsistent vertex or joint tables")
            val map=IntArray(names.length()){i->
                val name=nodes.getJSONObject(integer(names.get(i))).getString("name");val k=requireNotNull(stock[name]){"Unknown stock joint"};val rest=rig.getJSONObject(k).getJSONArray("inverseBind")
                for(jointValue in 0..15){val original=rest.getDouble(jointValue);need(abs(inv.f(i,jointValue)-original)<=.001*maxOf(1.0,abs(original)),"Visual has a different rest rig")};k
            };need(map.toSet().size==map.size,"Repeated joint reference")
            val vb=ByteBuffer.allocate(NV*72).order(ByteOrder.LITTLE_ENDIAN);val ib=ByteBuffer.allocate(NI*2).order(ByteOrder.LITTLE_ENDIAN)
            // Validate all source attributes, even on vertices later removed by the reducer.
            // No arrays of objects proportional to the number of high-resolution vertices.
            for(i in 0 until n){
                var length2=0f;var normal2=0f;var sum=0f
                for(c in 0..2){val p=pos.f(i,c);length2+=p*p;val v=norm.f(i,c);normal2+=v*v}
                need(length2<=1e6f && sqrt(normal2) in .9f..1.1f,"Check the mesh units and normals")
                need(abs(uv.f(i,0))<=1e4f && abs(1f-uv.f(i,1))<=1e4f,"UV outside visual profile")
                for(c in 0..3){val w=weights.f(i,c);val joint=joints.u(i,c);need(w>=0 && joint in map.indices,"Invalid skin influence");sum+=w}
                need(abs(sum-1f)<.002f,"Use normalized bone weights")
            }
            fun dominant(i:Int):Int {var best=0;for(c in 1..3)if(weights.f(i,c)>weights.f(i,best))best=c;return map[joints.u(i,best)]}
            val mesh=SkinReduction.fit(pos,ix,::dominant,NV,NI)
            for((i,srcVertex) in mesh.vertices.withIndex()){
                var mag=0f;for(c in 0..2){val v=norm.f(srcVertex,c);mag+=v*v};mag=sqrt(mag)
                for(c in 0..2){val sign=if(c==2)-1 else 1;vb.putFloat(i*24+c*4,pos.f(srcVertex,c)*sign);vb.putFloat(i*24+12+c*4,norm.f(srcVertex,c)*sign/mag)}
                val x=uv.f(srcVertex,0);val y=1f-uv.f(srcVertex,1);for(q in 0..1){vb.putFloat(NV*24+i*16+q*8,x);vb.putFloat(NV*24+i*16+q*8+4,y)}
                val w=FloatArray(4){weights.f(srcVertex,it)};val sum=w.sum()
                for((c,from) in (0..3).sortedByDescending{w[it]}.withIndex()){val at=NV*40+i*32+c*4;vb.putFloat(at,w[from]/sum);vb.putInt(at+16,map[joints.u(srcVertex,from)])}
            }
            // Keep the runtime vertex count bounded and all unused vertices valid.
            // Only the user's triangles are non-degenerate. The extra indices are 0,0,0.
            for((offset,stride) in listOf(0 to 24,NV*24 to 16,NV*40 to 32))for(i in mesh.vertices.size until NV)System.arraycopy(vb.array(),offset,vb.array(),offset+i*stride,stride)
            for(i in mesh.indices.indices step 3){ib.putShort(mesh.indices[i].toShort());ib.putShort(mesh.indices[i+2].toShort());ib.putShort(mesh.indices[i+1].toShort())}
            return SkinMesh(vb.array(),ib.array(),mesh.vertices.size,mesh.indices.size/3,n,ix.count/3)
        }
    }
}
