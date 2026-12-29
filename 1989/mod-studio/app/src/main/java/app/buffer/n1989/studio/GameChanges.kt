package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.Library
import app.buffer.n1989.title.hash
import java.util.Properties

/** Only payload settings which change the packaged game belong in these stamps.
 * A renderer request, HUD live save, preview, or disabled song import is not a build. */
internal object GameChanges {
    fun library(s:Stack)=hash(buildString {
        for(r in s.rows)append(r.id).append(':').append(r.on).append(':').append(r.bundle).append(':').append(Library.legacyKey(r.manifest)).append('\n')
        append(s.branding.name).append(':').append(s.icon?.let(::hash))
    }.toByteArray())
    fun pending(c:Context,props:Properties):List<String>{
        require(props.getProperty("manager")==c.packageName);val scope=props.getProperty("profile");require(BetterLayout.validScope(scope))
        val s=BrandChoices(c).apply(Packs.stack(Library(c)));val items=mutableListOf<String>();val modes=BuildOptions(c,scope)
        if(props.getProperty("edition")!=c.packageManager.getPackageInfo(c.packageName,0).versionName)items+="New player features"
        if(props.getProperty("libraryStamp")!=library(s))items+="Mod library, load order or appearance"
        if(s.intro && modes.use("intro")!=props.getProperty("introMode").toBoolean())items+="Intro speed"
        if(s.optimized && modes.use("budget")!=props.getProperty("optimized").toBoolean())items+="Graphics budget"
        if(s.textures && SkinProfile.current(c,scope).orEmpty()!=props.getProperty("visual",""))items+="Granny visual"
        if(MUSIC in s.winners){val state=songState(MusicProfile(c,scope),installedTracks(props));for(k in listOf("title","background","chase","spider"))if(state.getString("$k.state").orEmpty().startsWith("Needs game update"))items+="Music: $k"}
        return items
    }
}
