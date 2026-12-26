package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.title.studioPackage
import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** User settings, never byte addresses or intent targets supplied by a pack. Coordinates
 * are normalized centres measured from the top left of the play area. An untouched
 * centre keeps the authored anchor/offset. Size and opacity are relative to original. */
internal data class Pad(val key:String,val title:String,val glyph:String,val x:Float,val y:Float,val size:Int=100,val alpha:Int=100,val moved:Boolean=false)
internal class BetterLayout(val pads:MutableList<Pad>,val scope:String) {
    fun encode()=JSONArray().apply{pads.forEach { put(JSONArray(listOf(it.x.toDouble(),it.y.toDouble(),it.size,it.alpha,it.moved))) }}.toString()
    fun save(c:Context)=c.getSharedPreferences(STORE,0).edit().putString(scope,encode()).commit()
    fun apply(block:JSONObject,data:ByteArray){
        val buf=ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN)
        block.optJSONArray("hud")?.let { fields-> for(i in 0 until fields.length()){
            val f=fields.getJSONArray(i);val at=f.getInt(0);val pad=pads.single{it.key==f.getString(1)};val base=f.getDouble(3).toFloat();require(buf.getFloat(at)==base)
            val value=when(f.getString(2)){
                "scale" -> base*pad.size/100f; "alpha" -> base*pad.alpha/100f
                "x" -> if(pad.moved)pad.x else base;"y" -> if(pad.moved)1f-pad.y else base
                "center" -> if(pad.moved).5f else base;"zero" -> if(pad.moved)0f else base
                else -> error("Unsupported layout field.")
            };buf.putFloat(at,value)
        } }
        require(!block.has("layoutAt") && !block.has("linkAt")){"Use a recipe that preserves the game's own editor."}
    }
    companion object {
        private const val STORE="1989.control-profiles"
        val defaults=listOf(Pad("Joystick","Move","✥",.146f,.725f),Pad("Settings","Pause","Ⅱ",.044f,.083f),Pad("Crouch","Crouch","↓",.115f,.230f),Pad("Main","Interact","✋",.890f,.338f),Pad("Drop","Drop","▽",.500f,.863f),Pad("Use","Use","◎",.882f,.665f))
        fun savedGlobal(c:Context):String?=if(c.getSharedPreferences(STORE,0).contains("global"))read(c,"global").encode() else null
        fun validScope(key:String)=key=="global" || studioPackage(key)
        fun read(c:Context,scope:String,saved:String?=null):BetterLayout {
            require(validScope(scope));val vals=defaults.toMutableList();val text=saved ?: c.getSharedPreferences(STORE,0).getString(scope,null)
            if(text!=null){val a=JSONArray(text);require(a.length()==vals.size);for(i in vals.indices){val row=a.getJSONArray(i);val x=row.getDouble(0).toFloat();val y=row.getDouble(1).toFloat();val size=row.getInt(2);val alpha=row.getInt(3);require(row.length()==5 && x in 0f..1f && y in 0f..1f && size in 50..200 && alpha in 0..100);vals[i]=vals[i].copy(x=x,y=y,size=size,alpha=alpha,moved=row.getBoolean(4))}}
            return BetterLayout(vals,scope)
        }
    }
}
