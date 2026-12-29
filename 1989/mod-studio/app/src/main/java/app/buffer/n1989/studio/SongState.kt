package app.buffer.n1989.studio

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import android.os.Bundle
import app.buffer.n1989.title.BuildCopy
import app.buffer.n1989.title.studioPackage
import org.json.JSONObject
import java.util.Properties
import java.util.Locale

internal fun songLabel(name:String?)=name.orEmpty().filterNot { it.isISOControl() || it in '\u202a'..'\u202e' || it in '\u2066'..'\u2069' }.trim().take(160).ifEmpty { "Selected audio file" }
internal fun pickedName(c:Context,uri:Uri)=songLabel(runCatching { c.contentResolver.query(uri,arrayOf(OpenableColumns.DISPLAY_NAME),null,null,null)?.use { if(it.moveToFirst())it.getString(0) else null } }.getOrNull())
internal fun duration(ms:Long)=String.format(Locale.ROOT,"%d:%02d",ms/60000,ms/1000%60)
internal fun installedProps(c:Context,id:String?):Properties? = if(id==null || !studioPackage(id))null else runCatching {
    val info=requireNotNull(BuildCopy.localGame(c,id)?.applicationInfo)
    Properties().apply { c.packageManager.getResourcesForApplication(info).assets.open("1989-game.properties").use(::load) }
}.getOrNull()
internal fun installedTracks(config:Properties?)=config?.getProperty("tracks")?.let { raw->runCatching {
    require(raw.length<=8192);JSONObject(String(java.util.Base64.getDecoder().decode(raw),Charsets.UTF_8)).also { tracks ->
        val keys=tracks.keys().asSequence().toSet();require(keys.all { it in setOf("title","background","chase","spider") })
        if(keys.isNotEmpty())require(tracks.opt("spider") is Boolean)
        for(key in keys-"spider"){
            val t=tracks.getJSONObject(key);require(t.get("id") is String && t.getString("id").matches(Regex("[a-f0-9]{64}")))
            require(t.get("name") is String && t.getString("name").isNotBlank() && t.opt("ms") is Number && t.getLong("ms")>=0)
        }
        require(!tracks.optBoolean("spider") || "chase" in keys)
    }
}.getOrNull() }
internal fun trackStatus(selected:String?,on:Boolean,installed:JSONObject?,k:String):Pair<Boolean,String>{
    val active=installed?.optJSONObject(k)
    val different=installed!=null && selected.takeIf { on }!=active?.optString("id")
    val current=active?.let { "${it.optString("name")} · ${duration(it.optLong("ms"))}" } ?: "Original"
    val text=when {
        installed==null->"Installed track unknown — no matching game receipt"
        different->"Needs game update · In this game: $current"
        else->"Active in this game: $current"
    }
    return different to text
}
internal fun spiderChange(on:Boolean,enabledChase:String?,installed:JSONObject?)=installed!=null && installed.optBoolean("spider")!=(on && enabledChase!=null)
internal fun songState(p:MusicProfile,installed:JSONObject?,out:Bundle=Bundle()):Bundle {
    var pending=false
    for(k in p.tracks){
        val selected=p.id(k);val (diff,state)=trackStatus(selected,p.enabled(k),installed,k)
        val label=p.label(k);val selection=if(selected==null)"No file selected" else "$label · ${duration(p.millis(k))}"
        out.putBoolean("$k.chosen",selected!=null);out.putBoolean(k,p.enabled(k));out.putString("$k.name",label);out.putString("$k.file",selection);out.putString("$k.state",state);pending=pending || diff
    }
    val spider=p.enabled("spider");out.putBoolean("spider",spider)
    val spiderDiff=spiderChange(spider,p.id("chase").takeIf { p.enabled("chase") },installed)
    out.putString("spider.state",if(installed==null)"Installed spider routing unknown" else (if(spiderDiff)"Needs game update · " else "")+"Spider in this game: "+if(installed.optBoolean("spider"))"custom chase" else "original")
    out.putBoolean("installedKnown",installed!=null);out.putBoolean("pending",installed!=null && (pending || spiderDiff));return out
}
