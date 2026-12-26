package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs
import kotlin.math.sqrt

/** Sign-time reader for a single original low-poly GLB in the live stock bind space.
 * Produces vertex streams, not Unity object bytes. Nothing in a file selects a game object,
 * asset path, material, component, callback, bind matrix for the game, or code to execute. */
internal class SkinMesh(val vertices:ByteArray, val indices:ByteArray, val count:Int, val triangles:Int) {
    companion object {
        const val MAX_BYTES=1024*1024; const val NV=1024; const val NI=3072
        private fun need(ok:Boolean,message:String){require(ok){message}}
        private fun integer(v:Any?):Int {
            need(v is Int || v is Long && v in 0L..Int.MAX_VALUE.toLong(),"Expected a non-negative integer")
            return (v as Number).toInt().also{need(it>=0,"Negative accessor value")}
        }
        private fun JSONObject.n(key:String, fallback:Int?=null):Int=if(!has(key)&&fallback!=null)fallback else integer(get(key))
        private fun JSONObject.one(key:String):JSONObject=getJSONArray(key).let{need(it.length()==1,"Expected one $key entry");it.getJSONObject(0)}
        // Bound nesting before Android's recursive JSON decoder sees a user file.
        private fun bounded(s:String){
            var depth=0;var quote=false;var escaped=false
            for(ch in s) if(quote){if(escaped)escaped=false else if(ch=='\\')escaped=true else if(ch=='"')quote=false}
                else when(ch){'"'->quote=true;'[','{'->{depth++;need(depth<=32,"GLB metadata is too deeply nested")};']','}'->{depth--;need(depth>=0,"Invalid GLB metadata")}}
            need(!quote&&depth==0,"Incomplete GLB metadata")
        }
        private class Column(val bytes:ByteBuffer,val start:Int,val count:Int,val stride:Int,val unit:Int){
            fun f(i:Int,c:Int)=bytes.getFloat(start+i*stride+c*4).also{need(it.isFinite(),"Non-finite skin value")}
            fun u(i:Int,c:Int):Int {val at=start+i*stride+c*unit;return if(unit==1)bytes.get(at).toInt() and 255 else bytes.getShort(at).toInt() and 65535}
        }
        fun decode(data:ByteArray,rig:JSONArray):SkinMesh {
            need(data.size in 32..MAX_BYTES,"Use a GLB up to 1 MiB")
            val buf=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
            need(buf.getInt(0)==0x46546c67 && buf.getInt(4)==2 && buf.getInt(8)==data.size,"Expected GLB 2.0")
            val j=buf.getInt(12);need(j in 4..minOf(128*1024,data.size-28) && j%4==0 && buf.getInt(16)==0x4e4f534a,"Invalid JSON chunk")
            val bin=j+28;val length=buf.getInt(j+20);need(length>0 && length%4==0 && bin+length.toLong()==data.size.toLong() && buf.getInt(j+24)==0x004e4942,"Expected one embedded BIN chunk")
            val text=Charsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(data,20,j)).toString();bounded(text);val doc=JSONObject(text)
            val src=doc.one("buffers");val declared=src.n("byteLength");need(doc.getJSONObject("asset").getString("version")=="2.0" && !src.has("uri") && declared in length-3..length && (!doc.has("extensionsRequired")||doc.getJSONArray("extensionsRequired").length()==0),"Use an embedded, uncompressed GLB")
            val access=doc.getJSONArray("accessors");val views=doc.getJSONArray("bufferViews");val nodes=doc.getJSONArray("nodes");need(access.length() in 7..128 && views.length() in 1..128 && nodes.length() in 1..256,"Too many GLB tables")
            fun read(id:Int,shape:String,width:Int,max:Int,vararg types:Int):Column {
                val a=access.getJSONObject(id);val n=a.n("count");val fmt=a.n("componentType");need(a.getString("type")==shape && n in 1..max && fmt in types && !a.has("sparse") && !a.optBoolean("normalized",false),"Unsupported $shape accessor or too many elements")
                val v=views.getJSONObject(a.n("bufferView"));val off=v.n("byteOffset",0);val size=v.n("byteLength");val sub=a.n("byteOffset",0);val unit=when(fmt){5126->4;5123->2;else->1};val stride=v.n("byteStride",unit*width)
                need(v.n("buffer")==0 && size>0 && off.toLong()+size<=declared && stride in unit*width..252 && stride%unit==0 && (sub.toLong()+off)%unit==0L && sub.toLong()+(n-1L)*stride+unit*width<=size,"Accessor is outside its buffer view")
                return Column(buf,bin+off+sub,n,stride,unit)
            }
            val prim=doc.one("meshes").one("primitives");val skin=doc.one("skins");val a=prim.getJSONObject("attributes");need(prim.n("mode")==4,"Use indexed triangles")
            val ids=listOf(a.n("POSITION"),a.n("NORMAL"),a.n("TEXCOORD_0"),a.n("JOINTS_0"),a.n("WEIGHTS_0"),prim.n("indices"),skin.n("inverseBindMatrices"));need(ids.toSet().size==7,"Missing or aliased geometry columns")
            val pos=read(ids[0],"VEC3",3,NV,5126);val norm=read(ids[1],"VEC3",3,NV,5126);val uv=read(ids[2],"VEC2",2,NV,5126);val joints=read(ids[3],"VEC4",4,NV,5121,5123);val weights=read(ids[4],"VEC4",4,NV,5126)
            val ix=read(ids[5],"SCALAR",1,NI,5121,5123);val inv=read(ids[6],"MAT4",16,39,5126);val names=skin.getJSONArray("joints");val n=pos.count
            need(n>=3 && listOf(norm,joints,uv,weights).all{it.count==n} && ix.count%3==0 && inv.count==names.length() && rig.length()==39,"Inconsistent vertex or joint tables")
            val stock=(0 until rig.length()).associateBy{rig.getJSONObject(it).getString("name")};val map=IntArray(names.length()){i->
                val name=nodes.getJSONObject(integer(names.get(i))).getString("name");val k=requireNotNull(stock[name]){"Unknown stock joint"};val rest=rig.getJSONObject(k).getJSONArray("inverseBind")
                for(jointValue in 0..15){val original=rest.getDouble(jointValue);need(abs(inv.f(i,jointValue)-original)<=.001*maxOf(1.0,abs(original)),"Visual has a different rest rig")};k
            };need(map.toSet().size==map.size,"Repeated joint reference")
            val vb=ByteBuffer.allocate(NV*72).order(ByteOrder.LITTLE_ENDIAN);val ib=ByteBuffer.allocate(NI*2).order(ByteOrder.LITTLE_ENDIAN)
            for(i in 0 until n){
                val p=FloatArray(3){pos.f(i,it)*(if(it==2)-1 else 1)};val normal=FloatArray(3){norm.f(i,it)*(if(it==2)-1 else 1)};val mag=sqrt(normal.fold(0f){s,v->s+v*v});need(p.fold(0f){s,v->s+v*v}<=1e6f && mag in .9f..1.1f,"Check the mesh units and normals")
                for(c in 0..2){vb.putFloat(i*24+c*4,p[c]);vb.putFloat(i*24+12+c*4,normal[c]/mag)}
                val x=uv.f(i,0);val y=1f-uv.f(i,1);need(abs(x)<=1e4f&&abs(y)<=1e4f,"UV outside visual profile");for(q in 0..1){vb.putFloat(NV*24+i*16+q*8,x);vb.putFloat(NV*24+i*16+q*8+4,y)}
                val w=FloatArray(4){weights.f(i,it)};val sum=w.sum();need(w.all{it>=0} && abs(sum-1f)<.002f,"Use normalized bone weights")
                val order=(0..3).sortedByDescending{w[it]};for(c in 0..3){val from=order[c];val k=joints.u(i,from);need(k in map.indices,"Weight references an absent joint");val at=NV*40+i*32+c*4;vb.putFloat(at,w[from]/sum);vb.putInt(at+16,map[k])}
            }
            // Keep the runtime vertex count bounded and all unused vertices valid.
            // Only the user's triangles are non-degenerate. The extra indices are 0,0,0.
            for(i in n until NV)for((offset,stride) in listOf(0 to 24,NV*24 to 16,NV*40 to 32))System.arraycopy(vb.array(),offset,vb.array(),offset+i*stride,stride)
            for(i in 0 until ix.count step 3){for(c in intArrayOf(0,2,1)){val k=ix.u(i+c,0);need(k<n,"Missing triangle vertex");ib.putShort(k.toShort())}}
            return SkinMesh(vb.array(),ib.array(),n,ix.count/3)
        }
    }
}
