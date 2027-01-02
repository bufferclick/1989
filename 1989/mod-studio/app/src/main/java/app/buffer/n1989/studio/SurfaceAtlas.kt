package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import kotlin.math.*

/** Bake just base colour. Source texture code, shaders, animation and URLs are not loaded. */
internal class SurfaceAtlas(g:GltfData,materials:List<Int>,decode:((ByteBuffer,Int)->IntArray)?){
    private val grid=ceil(sqrt(materials.size.toDouble())).toInt();private val side=SIZE/grid
    private val cells=materials.withIndex().associate{it.value to ((it.index%grid)*side to (it.index/grid)*side)}
    val rgba=ByteArray(SIZE*SIZE*4)
    fun uv(material:Int,u:Float,v:Float):Pair<Float,Float>{val (x,y)=cells.getValue(material)
        fun tile(t:Float)=if(t in -(.5f/side)..(1f+.5f/side))t.coerceIn(0f,1f) else t-floor(t)
        return (x+1.5f+tile(u)*(side-3))/SIZE to 1f-(y+1.5f+tile(v)*(side-3))/SIZE}
    init{val doc=g.doc;for((m,cell) in cells){val (map,factor)=diffuse(doc,m);val texture=map?.let{
            val tex=doc.getJSONArray("textures").getJSONObject(it.n("index"));val img=doc.getJSONArray("images").getJSONObject(tex.n("source"));need(!img.has("uri"),"Embed the base-colour image in the GLB");requireNotNull(decode){"Image decoder unavailable"}(g.image(img.n("bufferView")),side-2).also{v->need(v.size==(side-2)*(side-2),"Incomplete decoded image")}}
            val mul=DoubleArray(4){factor?.getDouble(it)?:1.0};need(mul.all{it.isFinite() && it in 0.0..1.0},"Invalid material colour")
            for(y in 0 until side)for(x in 0 until side){val c=texture?.get((y-1).coerceIn(0,side-3)*(side-2)+(x-1).coerceIn(0,side-3))?:-1;val at=((SIZE-1-cell.second-y)*SIZE+cell.first+x)*4
                rgba[at]=(((c ushr 16 and 255)*mul[0]).roundToInt()).toByte();rgba[at+1]=(((c ushr 8 and 255)*mul[1]).roundToInt()).toByte();rgba[at+2]=(((c and 255)*mul[2]).roundToInt()).toByte();rgba[at+3]=(((c ushr 24)*mul[3]).roundToInt()).toByte()
            }
        }}
    companion object{
        const val SIZE=1024
        /** One material draw. Use opaque two-sided paint only if every selected
         * surface called for it; don't silently change one-sided or cutout props. */
        fun twoSidedPaint(doc:JSONObject,materials:List<Int>)=materials.isNotEmpty() && materials.all { id->
            id>=0 && doc.getJSONArray("materials").getJSONObject(id).let { m->
                m.optBoolean("doubleSided",false) && m.optString("alphaMode","OPAQUE")=="OPAQUE"
            }
        }
        fun diffuse(doc:JSONObject,id:Int):Pair<JSONObject?,JSONArray?> {
            if(id<0)return null to null;val m=doc.getJSONArray("materials").getJSONObject(id)
            m.optJSONObject("extensions")?.optJSONObject("KHR_materials_pbrSpecularGlossiness")?.let{return it.optJSONObject("diffuseTexture") to it.optJSONArray("diffuseFactor")}
            val p=m.optJSONObject("pbrMetallicRoughness");return p?.optJSONObject("baseColorTexture") to p?.optJSONArray("baseColorFactor")
        }
    }
}
