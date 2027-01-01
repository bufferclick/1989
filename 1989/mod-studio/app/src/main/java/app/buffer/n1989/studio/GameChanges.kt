package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.Library
import app.buffer.n1989.title.hash
import java.util.Properties

/** Only payload settings which change the packaged game belong in these stamps.
 * A renderer request, HUD live save, preview, or disabled song import is not a build. */
internal object GameChanges {
    private const val RECIPE_REVISION="play-settings/4"
    @Volatile private var revision:String?=null
    // A repair can keep the edition and every mod version but change the
    // game-side host. This is its *installed payload* identity, not the APK
    // timestamp (which would report pending changes even for identical bytes).
    fun runtimeRevision(c:Context):String = revision ?: synchronized(this) {
        revision ?: c.assets.open("frame-meter.json").bufferedReader().use {
            val host=org.json.JSONObject(it.readText()).getString("sha256");require(host.matches(Regex("[0-9a-f]{64}")));"$RECIPE_REVISION/$host"
        }.also { revision=it }
    }
    fun library(s:Stack)=hash(buildString {
        for(r in s.rows)append(r.id).append(':').append(r.on).append(':').append(r.bundle).append(':').append(Library.legacyKey(r.manifest)).append('\n')
        append(s.branding.name).append(':').append(s.icon?.let(::hash))
    }.toByteArray())
    fun pending(c:Context,props:Properties,s:Stack=BrandChoices(c).apply(Packs.stack(Library(c)))):List<String>{
        require(props.getProperty("manager")==c.packageName);val scope=props.getProperty("profile");require(BetterLayout.validScope(scope))
        val items=mutableListOf<String>();val modes=BuildOptions(c,scope)
        if(props.getProperty("runtimeRevision")!=runtimeRevision(c) || props.getProperty("format")!="runtime/2" || props.getProperty("edition")!=c.packageManager.getPackageInfo(c.packageName,0).versionName)items+="New player features"
        if(props.getProperty("libraryStamp")!=library(s))items+="Mod library, load order or appearance"
        if(s.intro && modes.introPending(props))items+="Intro speed"
        if(s.optimized && modes.use("budget")!=props.getProperty("optimized").toBoolean())items+="Graphics budget"
        if(s.textures && SkinProfile.current(c,scope).orEmpty()!=props.getProperty("visual",""))items+="Granny visual"
        if(MUSIC in s.winners){
            val p=MusicProfile(c,scope);val installed=installedTracks(props)
            if(installed==null)items+="Music: installed choices unknown" else {
                for(k in p.tracks)if(trackStatus(p.id(k),p.enabled(k),installed,k).first)items+="Music: $k"
                if(spiderChange(p.enabled("spider"),p.id("chase").takeIf { p.enabled("chase") },installed))items+="Music: spider"
            }
        }
        return items
    }
}
