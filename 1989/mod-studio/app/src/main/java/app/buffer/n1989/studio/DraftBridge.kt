package app.buffer.n1989.studio

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.widget.TextView
import app.buffer.n1989.title.BuildCopy
import app.buffer.n1989.title.studioPackage

/** The signed game's Mod Menu owns the widgets and document picker. The player owns
 * the next build's private files. Android authenticates the result caller; the game
 * cannot choose a preference file, a filesystem path, a different scope or a URL. */
internal class BuildOptions(c:Context,scope:String){
    init{require(BetterLayout.validScope(scope))}
    private val store=c.getSharedPreferences("1989.build.options.$scope",0)
    fun use(k:String):Boolean {require(k in keys);return store.getBoolean(k,true)}
    fun set(k:String,on:Boolean){require(k in keys);check(store.edit().putBoolean(k,on).commit())}
    companion object {val keys=setOf("intro","budget")}
}
class DraftBridge:Activity(){
    override fun onCreate(state:Bundle?){super.onCreate(state);setResult(RESULT_CANCELED)
        val caller=callingPackage
        if(caller==null || !studioPackage(caller)){finish();return}
        val grant=getSharedPreferences("1989.game.draft.grants",0);val scope=grant.getString("$caller.scope",null)
        if(scope==null || !BetterLayout.validScope(scope) || runCatching {
            // otherGameSigner deliberately tolerates a missing package for the *installer*.
            // A bridge caller, on the other hand, must exist and have this device's game key.
            packageManager.getPackageInfo(caller,PackageManager.GET_SIGNING_CERTIFICATES);!BuildCopy.otherGameSigner(this,caller)
        }.getOrDefault(false)!=true){finish();return}
        val section=intent.getStringExtra("section");if(section !in setOf("music","intro","budget") || !grant.getBoolean("$caller.$section",false)){finish();return}
        val op=intent.action;val key=intent.getStringExtra("control");val selected=intent.data
        val message=TextView(this).apply {text=if(op=="app.buffer.n1989.CHOOSE_TRACK")"Checking WAV…" else "Reading settings…";setPadding(24,16,24,16)};setContentView(message)
        val c=applicationContext
        Thread {
            val result=runCatching {
                val reply=Intent().putExtra("section",section);val on=intent.getBooleanExtra("on",false)
                if(section=="music"){
                    val music=MusicProfile(c,scope)
                    when(op){
                        "app.buffer.n1989.READ_DRAFT"->Unit
                        "app.buffer.n1989.SET_DRAFT"->{val k=requireNotNull(key);require(k=="spider" || k in music.tracks && (!on || music.id(k)!=null));music.enable(k,on)}
                        "app.buffer.n1989.CHOOSE_TRACK"->{require(key in music.tracks && selected?.scheme=="content" && intent.flags and Intent.FLAG_GRANT_READ_URI_PERMISSION!=0);music.select(requireNotNull(key),requireNotNull(contentResolver.openInputStream(requireNotNull(selected))))}
                        else->error("Unknown music control")
                    }
                    for(k in music.tracks){reply.putExtra("$k.chosen",music.id(k)!=null);reply.putExtra(k,music.enabled(k))};reply.putExtra("spider",music.enabled("spider"))
                }else{
                    val k=requireNotNull(section);val options=BuildOptions(c,scope)
                    if(op=="app.buffer.n1989.SET_DRAFT")options.set(k,on) else require(op=="app.buffer.n1989.READ_DRAFT")
                    reply.putExtra("on",options.use(k))
                };reply
            }
            runOnUiThread{if(!isDestroyed&&!isFinishing){result.onSuccess{setResult(RESULT_OK,it)}.onFailure{setResult(RESULT_CANCELED,Intent().putExtra("error",it.localizedMessage?:"Setting unchanged"))};finish()}}
        }.start()
    }
}
