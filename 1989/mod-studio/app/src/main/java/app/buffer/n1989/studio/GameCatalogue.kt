package app.buffer.n1989.studio

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import app.buffer.n1989.Library
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream

/** The in-game browser is an offline snapshot of the library that was actually signed.
 * A website description is presentation only, and only joins by verified mod family.
 * Older Files manifests have no description: describe their real declared slots. */
internal class GameCatalogue(c:Context, stack:Stack, cards:List<ModDirectory.Card>) {
    val rows=JSONArray()
    val art=mutableMapOf<String,ByteArray>()
    init {
        val lib=Library(c); val byId=stack.rows.associateBy { it.id }
        for ((index,r) in stack.rows.withIndex()) {
            val m=r.manifest;val files=m.getJSONArray("files")
            val declared=(0 until files.length()).map { files.getJSONObject(it).getString("path") }
            val used=stack.winners.filterValues { it==r.id }.keys
            val card=cards.firstOrNull { it.family?.let { f->ModUpdates.sameFamily(f,r) }==true }
            val features=declared.mapNotNull(slots::get)
            val description=card?.description ?: if(features.isEmpty()) "Reference pack for the player library. It does not change this game's settings." else features.joinToString(". ",postfix=".")
            val conflicts=JSONArray();if(r.on && !ReferencePacks.contains(m))for(k in declared){val winner=stack.winners[k] ?: continue;if(winner!=r.id)conflicts.put("${slots[k]}: overridden by ${byId.getValue(winner).manifest.getString("title")}")}
            val row=JSONObject().put("name",m.getString("title")).put("author",m.getString("creator")).put("description",description.take(900)).put("version",m.getString("version")).put("on",r.on).put("slots",JSONArray(used.toList())).put("conflicts",conflicts)
            val bytes=declared.firstOrNull{it==LIBRARY_ICON}?.let{lib.artwork(r,it)} ?: declared.firstOrNull{it==ICON}?.let{lib.artwork(r,it)}
            val bmp=bytes?.let { BitmapFactory.decodeByteArray(it,0,it.size) } ?: ModArtwork.known(r)?.let{BitmapFactory.decodeResource(c.resources,it)}
            if(bmp!=null){val small=Bitmap.createScaledBitmap(bmp,72,72,true);val out=ByteArrayOutputStream();try {check(small.compress(Bitmap.CompressFormat.PNG,100,out))}finally{if(bmp!==small)small.recycle();bmp.recycle()};val name="mod-$index.png";art[name]=out.toByteArray();row.put("image",name)}
            rows.put(row)
        }
    }
}
