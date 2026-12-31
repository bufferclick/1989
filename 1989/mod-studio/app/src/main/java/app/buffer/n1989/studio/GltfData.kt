package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder

internal fun need(ok:Boolean,message:String){require(ok){message}}
internal fun integer(v:Any?):Int {
    need(v is Int || v is Long && v in 0L..Int.MAX_VALUE.toLong(),"Expected a non-negative integer")
    return (v as Number).toInt().also{need(it>=0,"Negative accessor value")}
}
internal fun JSONObject.n(key:String, fallback:Int?=null):Int=if(!has(key)&&fallback!=null)fallback else integer(get(key))
internal fun JSONObject.one(key:String):JSONObject=getJSONArray(key).let{need(it.length()==1,"Expected one $key entry");it.getJSONObject(0)}
// Bound nesting before Android's recursive JSON decoder sees a user file.
private fun bounded(s:String){
    var depth=0;var quote=false;var escaped=false
    for(ch in s) if(quote){if(escaped)escaped=false else if(ch=='\\')escaped=true else if(ch=='"')quote=false}
        else when(ch){'"'->quote=true;'[','{'->{depth++;need(depth<=32,"GLB metadata is too deeply nested")};']','}'->{depth--;need(depth>=0,"Invalid GLB metadata")}}
    need(!quote&&depth==0,"Incomplete GLB metadata")
}

internal class GltfData(source:ByteBuffer){
    val buf:ByteBuffer;val bin:Int;val doc:JSONObject;val declared:Int;val access:JSONArray;val views:JSONArray;val nodes:JSONArray
    init {
        buf=source.slice().order(ByteOrder.LITTLE_ENDIAN); val size=buf.remaining()
        need(size>=32,"Incomplete GLB")
        need(buf.getInt(0)==0x46546c67 && buf.getInt(4)==2 && buf.getInt(8)==size,"Expected GLB 2.0")
        val j=buf.getInt(12);need(j in 4..minOf(4*1024*1024,size-28) && j%4==0 && buf.getInt(16)==0x4e4f534a,"Invalid JSON chunk")
        bin=j+28;val length=buf.getInt(j+20);need(length>0 && length%4==0 && bin+length.toLong()==size.toLong() && buf.getInt(j+24)==0x004e4942,"Expected one embedded BIN chunk")
        val text=Charsets.UTF_8.newDecoder().decode(buf.duplicate().apply{position(20);limit(20+j)}).toString();bounded(text);doc=JSONObject(text)
        val src=doc.one("buffers");declared=src.n("byteLength");need(doc.getJSONObject("asset").getString("version")=="2.0" && !src.has("uri") && declared in length-3..length && (!doc.has("extensionsRequired") || doc.getJSONArray("extensionsRequired").let{e->(0 until e.length()).all{e.getString(it) in setOf("KHR_materials_pbrSpecularGlossiness","KHR_materials_emissive_strength","KHR_materials_unlit","VRMC_vrm","VRM")}}),"Use an embedded, uncompressed GLB")
        access=doc.getJSONArray("accessors");views=doc.getJSONArray("bufferViews");nodes=doc.getJSONArray("nodes");need(access.length() in 1..65536 && views.length() in 1..65536 && nodes.length() in 1..16384,"Too many GLB tables")
    }
    fun image(view:Int):ByteBuffer {
        val v=views.getJSONObject(view);val off=v.n("byteOffset",0);val n=v.n("byteLength");need(v.n("buffer")==0 && n>0 && off.toLong()+n<=declared,"Invalid embedded image");return buf.duplicate().apply{position(bin+off);limit(bin+off+n)}.slice()
    }
    fun read(id:Int,shape:String,width:Int,max:Int,vararg types:Int):SkinMesh.Companion.Column {
        val a=access.getJSONObject(id);val n=a.n("count");val fmt=a.n("componentType");need(a.getString("type")==shape && n in 1..max && fmt in types && !a.has("sparse") && (!a.optBoolean("normalized",false) || (fmt in listOf(5121,5123) && shape in listOf("VEC2","VEC4") && 5126 in types)) && (fmt==5126 || 5126 !in types || a.optBoolean("normalized",false)),"Unsupported $shape accessor or too many elements")
        val v=views.getJSONObject(a.n("bufferView"));val off=v.n("byteOffset",0);val size=v.n("byteLength");val sub=a.n("byteOffset",0);val unit=when(fmt){5125,5126->4;5123->2;else->1};val stride=v.n("byteStride",unit*width)
        need(v.n("buffer")==0 && size>0 && off.toLong()+size<=declared && stride in unit*width..252 && stride%unit==0 && (sub.toLong()+off)%unit==0L && sub.toLong()+(n-1L)*stride+unit*width<=size,"Accessor is outside its buffer view")
        return SkinMesh.Companion.Column(buf,bin+off+sub,n,stride,unit,a.optBoolean("normalized",false))
    }
}
