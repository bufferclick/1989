package app.buffer.n1989.studio

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.BitmapFactory
import app.buffer.n1989.R
import app.buffer.n1989.Library
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream

/** The in-game browser is an offline snapshot of the library that was actually signed.
 * A website description is presentation only, and only joins by verified mod family.
 * Older Files manifests have no description: describe their real declared slots. */
internal class GameCatalogue(c:Context, stack:Stack, cards:List<ModDirectory.Card>, introSelected:Boolean) {
    val rows=JSONArray()
    val art=mutableMapOf<String,ByteArray>()
    private val explanations=mapOf(
        BUTTON_DRAG to "A drag starting on a gameplay button does not steer the camera. The first open-space look finger keeps camera control until lifted.",
        DYNAMIC_STICK to "Touch the ordinary stick, or start walking in your movement zone to place the stick under your finger. Settings lets you change the zone; the default is the bottom-left quarter.",
        BETTER to "Move the six gameplay controls at gameplay size. Tap a control to adjust its size or opacity, or confirm Reset controls to restore defaults. Open Settings here or Controls Positioning in Pause. Save keeps the layout in this game without signing again.",
        MUSIC to "Pick separate songs for the title, the house and a chase. Compare each file with the original before updating the game. Spider encounters can use the chase selection too.",
        INVENTORY to "Unlock missing local inventory colours and coin-shop items. Existing purchases, equipped colours and your coin balance are kept.",
        STATS to "Shows incoming game frames and frame time. Choose which readings to display, their colour and their corner. These changes take effect while you play.",
        SATURATION to "Adjust the saturation of the current game view without changing its textures or restarting.",
        INTRO to "Shorten the opening sequence. The chosen intro speed goes into the next game update; normal gameplay uses its own clock.",
        OPTIMIZED to "Changes the packaged mobile graphics budget. Touch delivery is a live setting; choosing a supported graphics API takes effect on the next launch.",
        TEXTURES to "Choose a compatible character model or restore the original. The choice is applied when the player updates the game.",
        GRANNY_ROOMS to "Open GSS on the Options screen to choose and remember the starting rooms for Granny and Grandpa."
    )
    init {
        val edition=c.packageManager.getPackageInfo(c.packageName,0).versionName.orEmpty()
        val lib=Library(c); val indexById=stack.rows.mapIndexed { i,row -> row.id to i }.toMap()
        for ((index,r) in stack.rows.withIndex()) {
            val m=r.manifest;val files=m.getJSONArray("files")
            val declared=(0 until files.length()).map { files.getJSONObject(it).getString("path") }
            val wakeOwner=stack.winners[WAKE];val clockOwner=stack.winners[INTRO]
            val clockOwnsWake=introSelected && wakeOwner!=null && clockOwner!=null
            val used=stack.winners.filter { (k,owner)->owner==r.id && !(clockOwnsWake && k==WAKE) }.keys
            val card=cards.firstOrNull { it.family?.let { f->ModUpdates.sameFamily(f,r) }==true }
            val features=declared.mapNotNull { explanations[it] ?: slots[it]?.let { name->"Changes the signed game’s $name setting." } }
            val description=card?.takeIf { it.version==m.getString("version") }?.let { EditionMods.gameDirections(it,edition) ?: it.description } ?: if(features.isEmpty() || ReferencePacks.contains(m)) "Reference pack for the player library. It does not change this game's settings." else features.joinToString(" ")
            val conflicts=JSONArray()
            if(clockOwnsWake && wakeOwner!=clockOwner){
                if(r.id==wakeOwner)conflicts.put(JSONArray(listOf("Bed camera speed",indexById.getValue(requireNotNull(clockOwner)),false)))
                if(r.id==clockOwner)conflicts.put(JSONArray(listOf("Bed camera speed",indexById.getValue(requireNotNull(wakeOwner)),true)))
            }
            if(r.on && !ReferencePacks.contains(m))for(k in declared){
                val winner=stack.winners[k] ?: continue
                if(winner!=r.id)conflicts.put(JSONArray(listOf(slots.getValue(k),indexById.getValue(winner),false)))
                else for(other in stack.rows){
                    if(!other.on || other.id==r.id || ReferencePacks.contains(other.manifest))continue
                    val paths=other.manifest.getJSONArray("files")
                    if((0 until paths.length()).any { paths.getJSONObject(it).getString("path")==k })
                        conflicts.put(JSONArray(listOf(slots.getValue(k),indexById.getValue(other.id),true)))
                }
            }
            val row=JSONObject().put("name",m.getString("title")).put("author",m.getString("creator")).put("description",description.take(900)).put("summary",description.substringBefore(". ").take(145)).put("version",m.getString("version")).put("on",r.on).put("slots",JSONArray(used.toList())).put("conflicts",conflicts)
            val bytes=declared.firstOrNull{it==LIBRARY_ICON}?.let{lib.artwork(r,it)} ?: if(ModArtwork.known(r)==null)declared.firstOrNull{it==ICON}?.let{lib.artwork(r,it)} else null
            val thumb=bytes?.let { BitmapFactory.decodeByteArray(it,0,it.size) }?.let { image->
                Bitmap.createScaledBitmap(image,72,72,true).also { if(it!==image)image.recycle() }
            } ?: Bitmap.createBitmap(72,72,Bitmap.Config.ARGB_8888).also { image->
                requireNotNull(c.getDrawable(ModArtwork.known(r) ?: R.drawable.mod_generic)).mutate().apply {
                    setBounds(0,0,72,72);draw(Canvas(image))
                }
            }
            val out=ByteArrayOutputStream();try{check(thumb.compress(Bitmap.CompressFormat.PNG,100,out))}finally{thumb.recycle()}
            val name="mod-$index.png";art[name]=out.toByteArray();row.put("image",name)
            rows.put(row)
        }
    }
}
