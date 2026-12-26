package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.GitHubManager
import app.buffer.n1989.publicModListings
import app.buffer.n1989.readOfficialMods
import app.buffer.n1989.readModRelease
import app.buffer.n1989.ManagerOffer
import app.buffer.n1989.Library
import app.buffer.n1989.PackageFormat
import app.buffer.n1989.modCatalogueOrigin
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONObject

/** Released official batches plus the existing /mods/ catalogue. Only records produced by the
 * publisher are actionable. A community landing page is never an APK/ROTO feed. */
internal object ModUpdates {
    private val sha=Regex("[0-9a-f]{64}")
    data class Listing(val key:String,val author:String,val revision:Int,val landing:String){
        fun approved(catalog:JSONObject):Boolean {
            val row=catalog.optJSONObject(key) ?: return false
            return row.opt("githubId")==author && row.opt("revision")==revision && row.opt("download")==landing
        }
    }
    data class Release(val id:String,val bundle:String,val version:String,val bytes:Int,val hash:String,val legacy:Set<String>,val url:String,val listing:Listing?)
    fun match(feed:List<Release>,rows:List<Library.Item>)=rows.mapNotNull { row ->
        feed.singleOrNull { it.id==row.id && (if(row.bundle!=null) it.bundle==row.bundle else Library.legacyKey(row.manifest) in it.legacy) && PackageFormat.versionCode(it.version)>PackageFormat.versionCode(row.manifest.getString("version")) }?.let { row to it }
    }
    private fun <T> get(address:String,read:(InputStream)->T):T {
        val conn=URL(address).openConnection() as HttpURLConnection
        try {conn.useCaches=false;conn.instanceFollowRedirects=false;conn.connectTimeout=5000;conn.readTimeout=8000
            require(conn.responseCode==200){"Mod catalogue unavailable."};return conn.inputStream.use(read)
        } finally {conn.disconnect()}
    }
    private fun published()=get(publicModListings){src->
        val out=ByteArrayOutputStream();PackageFormat.transfer(src,out,2*1024*1024L);JSONObject(out.toString("UTF-8"))
    }
    internal fun parse(feed:JSONObject, playerEdition:String, tag:String?=null):List<Release> {
        require(feed.get("schema")==1)
        if(tag!=null)require(tag.matches(Regex("roto-mods-[0-9]{2}[.][1-9][0-9]{0,2}")) &&
            feed.getString("tag")==tag && feed.getString("channel")=="stable" && feed.has("playerUpdates"))
        // Old players read only updates. The newer list may use player-owned slots or renderers they lack.
        val list=feed.getJSONArray(if (feed.has("playerUpdates")) "playerUpdates" else "updates");require(list.length()<=256);val ids=mutableSetOf<String>();val bundles=mutableSetOf<String>()
        return (0 until list.length()).mapNotNull { i->val j=list.getJSONObject(i);val id=j.getString("id");val bundle=j.getString("bundleId");val h=j.getString("sha256");val v=j.getString("version");val n=j.get("bytes")
            require(PackageFormat.id.matches(id) && id.length<=64 && Library.uuid.matches(bundle) && sha.matches(h) && PackageFormat.versionCode(v)>=0 && n is Int && n.toLong() in 1..PackageFormat.MAX_ARCHIVE)
            require(ids.add(id) && bundles.add(bundle) && GitHubManager.modAsset.matches(j.getString("file")))
            if(tag!=null)require(!j.has("community") && j.has("requiresPlayer") && j.getString("file").startsWith("https://github.com/bufferclick/1989/releases/download/roto-mods-"))
            val a=j.getJSONArray("legacy");require(a.length()<=64);val legacy=(0 until a.length()).map(a::getString).toSet();require(legacy.all(sha::matches))
            val listing=if(j.has("community"))j.getJSONObject("community").let { src ->
                Listing(src.getString("listing"),src.getString("githubId"),src.getInt("revision"),src.getString("download")).also {
                    require(it.key.matches(Regex("[-_A-Za-z0-9]{20}")) && it.author.matches(Regex("[0-9]{1,40}")) && it.revision>0 && it.landing.startsWith("https://karnlinks.pages.dev/") && it.landing.length<=2048)
                }
            }else null
            val minimum=if(j.has("requiresPlayer")) j.getString("requiresPlayer") else "26.13"
            if (ManagerOffer.editionCode(playerEdition)<ManagerOffer.editionCode(minimum)) null else Release(id,bundle,v,n,h,legacy,j.getString("file"),listing)
        }
    }

    /** One offer per installed family, not one per catalogue. An id collision
     * must not grant replacement rights or turn a community row into an official one. */
    internal fun merge(site:List<Release>, official:List<Release>):List<Release> {
        val byId=site.associateBy { it.id }.toMutableMap()
        for (r in official) {
            val old=byId[r.id]
            require(byId.values.none { it.bundle==r.bundle && it.id!=r.id }) { "Conflicting mod families." }
            if (old!=null) {
                require(old.bundle==r.bundle && old.listing==null) { "Conflicting catalogue identities." }
                val cmp=PackageFormat.versionCode(r.version).compareTo(PackageFormat.versionCode(old.version))
                if(cmp==0)require(old.hash==r.hash && old.bytes==r.bytes) { "Published mod version changed." }
                if(cmp<=0)continue
            }
            byId[r.id]=if(old==null) r else r.copy(legacy=old.legacy+r.legacy)
        }
        return byId.values.toList()
    }
    data class CheckResult(val releases:List<Release>, val complete:Boolean)
    fun check(playerEdition:String):CheckResult {
        val site=runCatching { get(modCatalogueOrigin+"catalogue.json") { stream ->
            val out=ByteArrayOutputStream();PackageFormat.transfer(stream,out,256*1024L)
            parse(JSONObject(out.toString("UTF-8")),playerEdition)
        }.let { releases ->
            val catalog=if(releases.any { it.listing!=null })runCatching { published() }.getOrNull() else null
            releases.filter { r->r.listing==null || (catalog!=null && r.listing.approved(catalog)) }
        } }
        val official=runCatching { readOfficialMods()?.let { (tag,raw) -> parse(JSONObject(raw),playerEdition,tag) } }
        val verified=official.getOrNull()
        if (site.isFailure && verified==null) throw requireNotNull(site.exceptionOrNull())
        return CheckResult(merge(site.getOrDefault(emptyList()),verified.orEmpty()),site.isSuccess && official.isSuccess)
    }
    fun apply(c:Context, lib:Library, offer:Pair<Library.Item,Release>) {
        val (row,r)=offer;val file=File.createTempFile("mod-update-",".roto",c.cacheDir)
        try {
            r.listing?.let { require(it.approved(published())){"Approved catalogue listing changed."} }
            readModRelease(r.url){src->file.outputStream().use { require(PackageFormat.transfer(src,it,r.bytes.toLong())==r.bytes.toLong()) }}
            require(PackageFormat.digest(file.readBytes())==r.hash){"Mod download did not match the catalogue."}
            lib.update(file,row,r.bundle,r.version,Packs::validate)
        } finally {file.delete()}
    }
}
