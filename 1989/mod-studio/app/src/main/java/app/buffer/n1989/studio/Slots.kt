package app.buffer.n1989.studio

import android.graphics.BitmapFactory
import android.os.ParcelFileDescriptor
import app.buffer.n1989.Library
import app.buffer.n1989.title.studioPackage
import app.buffer.n1989.title.subtitle
import org.json.JSONObject
import java.io.File
import java.nio.ByteBuffer

internal const val TITLE="overlay/menu/subtitle.txt"
internal const val GRANNY_ROOMS="overlay/options/granny-spawn.json"
internal const val WAKE="overlay/player/wake.json"
internal const val EXPORT="overlay/app/export.json"
internal const val LIBRARY_ICON="overlay/library/icon.png"
internal const val ICON="overlay/app/icon.png"
internal const val CLOCK="overlay/game/clock.json"
internal const val INTRO="overlay/player/intro.json"
internal const val OPTIMIZED="overlay/graphics/render-budget.json"
internal const val TEXTURES="overlay/actors/granny-visual.json"
internal const val INVENTORY="overlay/inventory/unlock.json"
internal const val MUSIC="overlay/audio/music.json"
internal const val BUTTON_DRAG="overlay/controls/button-drag.json"
internal const val DYNAMIC_STICK="overlay/controls/dynamic-stick.json"
internal const val BETTER="overlay/controls/editor.json"
internal const val STATS="overlay/hud/performance.json"
internal const val SATURATION="overlay/visuals/saturation.json"
internal const val MENU="overlay/ui/menu.json"
internal const val GRAVITY="overlay/world/gravity.json"
internal val slots=linkedMapOf(BUTTON_DRAG to "Buttons own their drags",DYNAMIC_STICK to "Dynamic joystick zone",INVENTORY to "Offline inventory and coin shop",MUSIC to "Custom Music",TEXTURES to "Choose Granny visual",BETTER to "Better Controls editor",OPTIMIZED to "Mobile render budget and touch delivery",GRANNY_ROOMS to "Granny and Grandpa spawn rooms",TITLE to "Menu subtitle",WAKE to "Wake-up ×10",EXPORT to "App name & filename",ICON to "Launcher icon",CLOCK to "Game clock",INTRO to "Intro speed (up to 20×)",GRAVITY to "World gravity", STATS to "FPS and frame time", SATURATION to "Game colour saturation", MENU to "Interactive mod menu")
internal const val STUDIO_GAME="app.buffer.n1989.grannylegacy.modded"
internal data class Branding(val name:String="Granny: Legacy",val apk:String="1989-Modded-Granny.apk",val id:String=STUDIO_GAME)
internal data class Stack(val rows:List<Library.Item>,val winners:Map<String,String>,val title:String?,val wake:Boolean,val intro:Boolean,val stats:Boolean,val saturation:Float,val menu:JSONObject?,val branding:Branding,val icon:ByteArray?,val world:Map<String,Float>) {
    val textures get()=TEXTURES in winners
    val better get()=BETTER in winners
    val routed get()=BUTTON_DRAG in winners || DYNAMIC_STICK in winners
    val controlScene get()=better || routed
    val optimized get()=OPTIMIZED in winners
    val selectGrannyRoom get()=GRANNY_ROOMS in winners
    val count=winners.values.toSet().size
    val countText get()=if(count==1) "1 mod" else "$count mods"
    val names get()=rows.filter{it.id in winners.values}.joinToString(", "){it.manifest.getString("title")}
}
private fun utf(b:ByteArray)=Charsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(b)).toString()
private fun objectOf(b:ByteArray,vararg keys:String):JSONObject {
    val s=utf(b).trim();require(s.startsWith('{') && s.endsWith('}')){"Expected a JSON object."};val j=JSONObject(s)
    require(j.keys().asSequence().toSet()==keys.toSet()){ "Expected exactly: ${keys.joinToString()}." };return j
}
private fun factor(bytes: ByteArray, key: String, allowed: Set<Double>): Float {
    val v = objectOf(bytes, key).get(key)
    require(v is Number && v.toDouble() in allowed) { "$key must be one of ${allowed.joinToString()}." }
    return v.toFloat()
}
private fun saturation(b:ByteArray):Float {
    val v=objectOf(b,"multiplier").get("multiplier");require(v is Number && v.toDouble() in 0.0..3.0){"Saturation multiplier must be between 0 and 3."};return v.toFloat()
}
private fun menu(b:ByteArray):JSONObject {
    fun label(v:Any)=v is String && v.isNotBlank() && v==v.trim() && v.toByteArray().size<=48 && v.none { it.code<32 || it.code==127 }
    val spec=objectOf(b,"title","buttons");val buttons=spec.getJSONArray("buttons");require(label(spec.get("title")) && buttons.length() in 1..6)
    for(i in 0 until buttons.length()){
        val j=buttons.getJSONObject(i);val op=j.getString("action");require(label(j.get("label")))
        val keys=if(op=="toggleStats")setOf("label","action") else setOf("label","action","value");require(j.keys().asSequence().toSet()==keys)
        val v=j.opt("value");require(when(op){"addGold" -> v is Int && v in 1..1000; "setSaturation" -> v is Number && v.toDouble() in 0.0..3.0; "toggleStats" -> true;else -> false}) { "Unsupported menu action or value." }
    };return spec
}
private fun clock(b:ByteArray) = factor(b,"scale",setOf(0.5,1.0,2.0,4.0))
private fun gravity(b:ByteArray) = factor(b,"multiplier",setOf(0.5,1.0,1.5,2.0))
private fun branding(b:ByteArray):Branding {
    val j=objectOf(b,"appName","apkName","bundleId");val id=j.get("bundleId");require(id is String && studioPackage(id)){"Use the Studio game ID or an ID under app.buffer.n1989.mods."};val name=j.get("appName");val file=j.get("apkName")
    require(name is String && name.isNotBlank() && name==name.trim() && name.toByteArray().size<=64 && name.none{it.code<32 || it.code==127}) {"App name must fit 64 UTF-8 bytes on one line."}
    require(file is String && file.matches(Regex("[a-zA-Z0-9][a-zA-Z0-9 _.-]{0,55}\\.apk")) && !file.contains("..") && !file.substringBefore('.').trimEnd().matches(Regex("(?i)con|prn|aux|nul|com[1-9]|lpt[1-9]"))) {"Use a simple APK filename, such as MyCoolMod.apk."}
    return Branding(name,file,id)
}
internal object Packs {
    fun validate(dir:File,manifest:JSONObject){
        require(manifest.getString("id")!=ModDirectory.RETIRED){"This mod has been retired."}
        require(manifest.getString("id")!="buffer.no-start-credits"){"Quiet startup is built into every signed game now."}
        if(ReferencePacks.contains(manifest))return // Validated archive; kept privately for its own reader only.
        val a=manifest.getJSONArray("files")
        require((0 until a.length()).any { a.getJSONObject(it).getString("path") != LIBRARY_ICON }) { "Library artwork alone is not a game mod." }
        for(i in 0 until a.length()){
            val path=a.getJSONObject(i).getString("path");val f=File(dir,path)
            require(path in slots || path==LIBRARY_ICON){"This edition cannot apply $path. No mod was added."}
            require(f.length() in 1..(if(path==ICON || path==LIBRARY_ICON) 320L*1024 else 1024L)){"$path exceeds its slot limit."}
            when(path){
                TITLE->subtitle(utf(f.readBytes()))
                WAKE->{val n=objectOf(f.readBytes(),"speed").get("speed");require(n is Int && n==10){"Wake-up speed must be the integer 10."}}
                SATURATION->saturation(f.readBytes())
                MENU->menu(f.readBytes())
                GRANNY_ROOMS->{
                    val a=objectOf(f.readBytes(),"rooms").getJSONArray("rooms")
                    require(a.length()==4 && (0..3).map { a.getString(it) }==listOf("basement","living-room","bedroom","middle-floor")){"Use the four supported Granny spawn rooms in order."}
                }
                INVENTORY->require(objectOf(f.readBytes(),"inventory").get("inventory")=="local-coin-shop"){"Use the offline inventory profile."}
                MUSIC->require(objectOf(f.readBytes(),"tracks").get("tracks")=="stock-music"){"Use the stock music routing profile."}
                TEXTURES->require(objectOf(f.readBytes(),"profile").get("profile")=="living-granny"){"Use the living Granny visual profile."}
                BUTTON_DRAG,DYNAMIC_STICK->require(objectOf(f.readBytes(),"mode").get("mode")==if(path==BUTTON_DRAG) "button-owns-drag" else "relative-stick"){"Unsupported gameplay touch mode."}
                BETTER->require(objectOf(f.readBytes(),"editor").get("editor")=="better-controls"){"Use the Better Controls editor."}
                OPTIMIZED->require(objectOf(f.readBytes(),"profile").get("profile")=="mobile"){"Use the mobile render profile."}
                STATS->require(objectOf(f.readBytes(),"enabled").get("enabled")==true){"Performance Stats expects enabled: true."}
                INTRO->factor(f.readBytes(),"scale",setOf(20.0))
                CLOCK->clock(f.readBytes())
                GRAVITY->gravity(f.readBytes())
                EXPORT->branding(f.readBytes())
                ICON, LIBRARY_ICON->{val b=f.readBytes();val opt=BitmapFactory.Options().apply{inJustDecodeBounds=true};BitmapFactory.decodeByteArray(b,0,b.size,opt)
                    require(opt.outMimeType=="image/png" && opt.outWidth==256 && opt.outHeight==256){"Use a 256 × 256 PNG icon."}
                    requireNotNull(BitmapFactory.decodeByteArray(b,0,b.size)){"Cannot read icon pixels."}.recycle()}
            }
        }
    }
    fun stack(lib:Library):Stack=synchronized(Library.lock){
        val rows=lib.items();val win=linkedMapOf<String,String>()
        for(r in rows.filter{it.on && !ReferencePacks.contains(it.manifest)}){val files=r.manifest.getJSONArray("files");for(i in 0 until files.length()){val p=files.getJSONObject(i).getString("path");if(p in slots)win.putIfAbsent(p,r.id)}}
        fun bytes(path:String):ByteArray? {if(path !in win)return null;val (id,fd)=lib.openWithOwner(path){it.id==win[path]};check(id==win[path]);return ParcelFileDescriptor.AutoCloseInputStream(fd).use{it.readBytes()}}
        Stack(rows,win,bytes(TITLE)?.let{subtitle(utf(it))},WAKE in win,INTRO in win,STATS in win,bytes(SATURATION)?.let(::saturation)?:1f,bytes(MENU)?.let(::menu),bytes(EXPORT)?.let(::branding)?:Branding(),bytes(ICON),buildMap {
            bytes(CLOCK)?.let { put("scale",clock(it)) };bytes(GRAVITY)?.let { put("gravity",gravity(it)) }
        })
    }
}
