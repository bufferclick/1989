package app.buffer.n1989.studio

import android.content.ContentProvider
import android.content.ContentValues
import android.database.Cursor
import android.net.Uri
import android.os.Bundle
import android.os.ParcelFileDescriptor
import app.buffer.n1989.title.BuildCopy
import app.buffer.n1989.title.studioPackage
import java.util.Properties

/** Background RPC, not a document store. No caller-selected path, URL, profile or
 * game ID. Even reads require the caller to be a game this installation signed. */
class GameDraftProvider : ContentProvider() {
    override fun onCreate() = true
    override fun call(method:String, arg:String?, extras:Bundle?):Bundle {
        val c=requireNotNull(context);val caller=callingPackage
        require(caller!=null && studioPackage(caller)) { "Not a game copy" }
        val info=requireNotNull(BuildCopy.localGame(c,caller)) { "Unrecognized game signer" }
        val section=requireNotNull(arg);val props=Properties().apply {
            c.packageManager.getResourcesForApplication(requireNotNull(info.applicationInfo)).assets.open("1989-game.properties").use(::load)
        }
        if(section=="status" && method=="READ_DRAFT")return Bundle().apply { putString("section",section);putStringArrayList("changes",ArrayList(GameChanges.pending(c,props))) }
        val scope=installedDraftScope(props,c.packageName,section)
        val reply=Bundle();reply.putString("section",section)
        if(section=="music"){
            val p=MusicProfile(c,scope);val key=extras?.getString("control");val on=extras?.getBoolean("on")?:false
            when(method){
                "PREVIEW" -> {require(key in p.tracks);val k=requireNotNull(key);val f=if(on) OriginalPreview.file(c,k,info.applicationInfo?.sourceDir) else p.file(k);reply.putParcelable("audio",ParcelFileDescriptor.open(f,ParcelFileDescriptor.MODE_READ_ONLY));return reply}
                "READ_DRAFT" -> Unit
                "SET_DRAFT" -> {require(key=="spider" || key in p.tracks && (!on || p.id(requireNotNull(key))!=null));p.enable(requireNotNull(key),on)}
                "CHOOSE_TRACK" -> {require(key in p.tracks);@Suppress("DEPRECATION") val fd=requireNotNull(extras?.getParcelable<ParcelFileDescriptor>("file"));p.select(requireNotNull(key),ParcelFileDescriptor.AutoCloseInputStream(fd),extras?.getString("name"))}
                else -> throw IllegalArgumentException("Unknown music action")
            }
            songState(p,installedTracks(props),reply)
        }else{
            val modes=BuildOptions(c,scope)
            when(method){
                "SET_DRAFT" -> if(section=="intro" && extras?.containsKey("speed")==true)modes.setSpeed(extras.getFloat("speed")) else modes.set(section,requireNotNull(extras).getBoolean("on"))
                "READ_DRAFT" -> Unit
                else->error("Unknown setting")
            }
            reply.putBoolean("on",modes.use(section))
            if(section=="intro")reply.putFloat("speed",modes.speed())
            reply.putBoolean("pending",if(section=="intro")modes.introPending(props) else modes.use(section)!=props.getProperty("optimized").toBoolean())
        };return reply
    }
    override fun query(uri:Uri,projection:Array<out String>?,selection:String?,selectionArgs:Array<out String>?,sortOrder:String?):Cursor?=null
    override fun getType(uri:Uri):String?=null
    override fun insert(uri:Uri,values:ContentValues?):Uri?=throw UnsupportedOperationException()
    override fun update(uri:Uri,values:ContentValues?,selection:String?,selectionArgs:Array<out String>?)=throw UnsupportedOperationException()
    override fun delete(uri:Uri,selection:String?,selectionArgs:Array<out String>?)=throw UnsupportedOperationException()
}
