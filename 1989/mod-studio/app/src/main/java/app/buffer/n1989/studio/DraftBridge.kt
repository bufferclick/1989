package app.buffer.n1989.studio

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.widget.TextView
import app.buffer.n1989.title.BuildCopy
import app.buffer.n1989.title.studioPackage
import org.json.JSONArray
import java.util.Base64
import java.util.Properties

internal class BuildOptions(c:Context,scope:String){
    init { require(BetterLayout.validScope(scope)) }
    private val store=c.getSharedPreferences("1989.build.options.$scope",0)
    fun intro(pack:Boolean=true):IntroChoice {
        val saved=store.all
        val selected=pack && saved["intro"]!=false
        return IntroChoice(selected,if(selected) saved["intro.speed"] as? Float ?: 20f else 1f)
    }
    fun speed()=intro().speed
    fun setSpeed(speed:Float){
        require(app.buffer.n1989.game.IntroMultiplier.valid(speed)){"Choose a positive speed up to 20×"}
        // Explicit 1× owns the camera just like 7.5×. Only the switch releases it.
        check(store.edit().putBoolean("intro",true).putFloat("intro.speed",speed).commit())
    }
    fun introPending(config:Properties)=intro().differs(config)
    fun use(k:String):Boolean { require(k in keys);return store.getBoolean(k,true) }
    fun set(k:String,on:Boolean){ require(k in keys);check(store.edit().putBoolean(k,on).commit()) }
    companion object { private val keys=setOf("intro","budget") }
}

/** A sign that the player saved but never installed must not redirect the *running*
 * game's settings to another profile. Read the catalogue from the checked installation,
 * not the Intent, current library or most recently built APK. */
internal fun installedDraftScope(config:Properties, manager:String, section:String):String {
    require(config.getProperty("manager")==manager)
    val scope=requireNotNull(config.getProperty("profile"));require(BetterLayout.validScope(scope))
    val slot=when(section){"music"->MUSIC; "intro"->INTRO; "budget"->OPTIMIZED; else->error("Unknown setting")}
    val bytes=Base64.getDecoder().decode(requireNotNull(config.getProperty("catalogue")))
    val rows=JSONArray(String(bytes,Charsets.UTF_8))
    require((0 until rows.length()).any { i->
        val row=rows.getJSONObject(i);val slots=row.getJSONArray("slots")
        row.getBoolean("on") && (0 until slots.length()).any { slots.getString(it)==slot }
    }) { "This setting is not enabled in the installed game." }
    return scope
}

/** Only the verified locally signed game can open this result-only bridge. The game
 * owns the widgets and Files picker; the player owns the private draft for the next sign. */
class DraftBridge:Activity(){
    override fun onCreate(state:Bundle?){
        super.onCreate(state);setResult(RESULT_CANCELED)
        val caller=callingPackage
        val section=intent.getStringExtra("section")
        if(caller==null || !studioPackage(caller) || section==null){finish();return}
        val op=intent.action
        val key=intent.getStringExtra("control")
        val on=intent.getBooleanExtra("on",false)
        val selected=intent.data
        val grantRead=intent.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION != 0
        setContentView(TextView(this).apply {
            text=if(op==CHOOSE)"Preparing song…" else "Reading settings…"
            setPadding(24,16,24,16)
        })
        val c=applicationContext
        Thread({
            val result=runCatching {
                val info=requireNotNull(BuildCopy.localGame(c,caller)) { "Unrecognized game copy." }
                val config=Properties().apply {
                    c.packageManager.getResourcesForApplication(requireNotNull(info.applicationInfo)).assets
                        .open("1989-game.properties").use { load(it) }
                }
                val scope=installedDraftScope(config,c.packageName,section)
                val reply=Intent().putExtra("section",section)
                if(section=="music") {
                    val music=MusicProfile(c,scope)
                    when(op) {
                        READ->Unit
                        SET->{
                            val k=requireNotNull(key)
                            require(k=="spider" || k in music.tracks && (!on || music.id(k)!=null))
                            music.enable(k,on)
                        }
                        CHOOSE->{
                            require(key in music.tracks && selected?.scheme=="content" && grantRead)
                            music.select(requireNotNull(key),requireNotNull(c.contentResolver.openInputStream(requireNotNull(selected))),pickedName(c,selected))
                        }
                        else->error("Unknown music control")
                    }
                    for(k in music.tracks){reply.putExtra("$k.chosen",music.id(k)!=null);reply.putExtra(k,music.enabled(k))}
                    reply.putExtra("spider",music.enabled("spider"))
                } else {
                    val modes=BuildOptions(c,scope)
                    if(op==SET && section=="intro" && intent.hasExtra("speed"))modes.setSpeed(intent.getFloatExtra("speed",Float.NaN)) else if(op==SET)modes.set(section,on) else require(op==READ)
                    if(section=="intro")reply.putExtra("speed",modes.speed()).putExtra("pending",modes.introPending(config))
                    reply.putExtra("on",modes.use(section))
                }
                reply
            }
            runOnUiThread {
                if(!isDestroyed && !isFinishing){
                    result.onSuccess { setResult(RESULT_OK,it) }.onFailure {
                        setResult(RESULT_CANCELED,Intent().putExtra("error",it.localizedMessage?:"Setting unchanged"))
                    }
                    finish()
                }
            }
        },"1989 build settings").start()
    }
    private companion object {
        const val READ="app.buffer.n1989.READ_DRAFT"
        const val SET="app.buffer.n1989.SET_DRAFT"
        const val CHOOSE="app.buffer.n1989.CHOOSE_TRACK"
    }
}
