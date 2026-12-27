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
import org.json.JSONArray
import org.json.JSONObject

/** The website is the source of displayed revisions. A release tag or a community landing page alone is not a downloadable mod. */
internal object ModUpdates {
    private val sha=Regex("[0-9a-f]{64}")
    data class Listing(val key:String,val author:String,val revision:Int,val landing:String){
        fun approved(catalog:JSONObject):Boolean {
            val row=catalog.optJSONObject(key) ?: return false
            return row.opt("githubId")==author && row.opt("revision")==revision && row.opt("download")==landing
        }
    }
    data class Release(val id:String,val bundle:String,val version:String,val bytes:Int,val hash:String,val legacy:Set<String>,val url:String,val listing:Listing?,val minimum:String="26.13",val sitePath:String?=null)
    fun sameFamily(r:Release,row:Library.Item)=r.id==row.id && (if(row.bundle!=null)r.bundle==row.bundle else Library.legacyKey(row.manifest) in r.legacy)
    fun match(feed:List<Release>,rows:List<Library.Item>)=rows.mapNotNull { row ->
        feed.singleOrNull { sameFamily(it,row) && PackageFormat.versionCode(it.version)>PackageFormat.versionCode(row.manifest.getString("version")) }?.let { row to it }
    }
    private fun <T> get(address:String,read:(InputStream)->T):T {
        val conn=URL(address).openConnection() as HttpURLConnection
        try {conn.useCaches=false;conn.instanceFollowRedirects=false;conn.connectTimeout=5000;conn.readTimeout=8000
            require(conn.responseCode==200){"Mod catalogue unavailable."};return conn.inputStream.use(read)
        } finally {conn.disconnect()}
    }
    private fun published()=get(publicModListings){src->
        val out=ByteArrayOutputStream();PackageFormat.transfer(src,out,2*1024*1024L);out.toString("UTF-8").trim().let { if(it=="null") JSONObject() else JSONObject(it) }
    }
    internal fun parse(feed:JSONObject, playerEdition:String, tag:String?=null, includingNewerPlayers:Boolean=false):List<Release> {
        require(feed.get("schema")==1)
        if(tag!=null)require(tag.matches(Regex("roto-mods-[0-9]{2}[.][1-9][0-9]{0,2}")) &&
            feed.getString("tag")==tag && feed.getString("channel")=="stable" && feed.has("playerUpdates"))
        // Old players read only updates. The newer list may use player-owned slots or renderers they lack.
        val issued=feed.getJSONArray(if (feed.has("playerUpdates")) "playerUpdates" else "updates")
        // The issued player parser only accepts GitHub release URLs. Website-only
        // files use a separate, digest-addressed register, never a redirect or landing page.
        val site=if(feed.has("siteUpdates")) feed.getJSONArray("siteUpdates") else JSONArray()
        require((tag==null || site.length()==0) && issued.length()+site.length()<=256)
        val ids=mutableSetOf<String>();val bundles=mutableSetOf<String>()
        return (0 until issued.length()+site.length()).mapNotNull { i->
            val local=i>=issued.length();val j=if(local)site.getJSONObject(i-issued.length()) else issued.getJSONObject(i);val id=j.getString("id");val bundle=j.getString("bundleId");val h=j.getString("sha256");val v=j.getString("version");val n=j.get("bytes")
            require(PackageFormat.id.matches(id) && id.length<=64 && Library.uuid.matches(bundle) && sha.matches(h) && PackageFormat.versionCode(v)>=0 && n is Int && n.toLong() in 1..PackageFormat.MAX_ARCHIVE)
            require(ids.add(id) && bundles.add(bundle))
            val address=j.getString("file");val name=address.substringAfterLast('/')
            require(name.matches(Regex("[A-Za-z0-9-]{1,80}[.]roto")))
            val exactPath="/packs/$h/$name"
            if(local) require(tag==null && !j.has("community") && address==exactPath && feed.getJSONObject("siteFiles").getString(id)==exactPath)
            else require(GitHubManager.modAsset.matches(address))
            if(tag!=null)require(!j.has("community") && j.has("requiresPlayer") && j.getString("file").startsWith("https://github.com/bufferclick/1989/releases/download/roto-mods-"))
            val a=j.getJSONArray("legacy");require(a.length()<=64);val legacy=(0 until a.length()).map(a::getString).toSet();require(legacy.all(sha::matches))
            val listing=if(j.has("community"))j.getJSONObject("community").let { src ->
                Listing(src.getString("listing"),src.getString("githubId"),src.getInt("revision"),src.getString("download")).also {
                    require(it.key.matches(Regex("[-_A-Za-z0-9]{20}")) && it.author.matches(Regex("[0-9]{1,40}")) && it.revision>0 && it.landing.startsWith("https://karnlinks.pages.dev/") && it.landing.length<=2048)
                }
            }else null
            val minimum=if(j.has("requiresPlayer")) j.getString("requiresPlayer") else "26.13"
            val path=feed.optJSONObject("siteFiles")?.let { files -> files.getString(id).also {
                require(it==exactPath){"Invalid website pack address."}
            } }
            val compatible=ManagerOffer.editionCode(playerEdition)>=ManagerOffer.editionCode(minimum)
            if(ModDirectory.isUnlisted(id) || (!compatible && !includingNewerPlayers)) null else Release(id,bundle,v,n,h,legacy,j.getString("file"),listing,minimum,path)
        }
    }

    data class CheckResult(val cards:List<ModDirectory.Card>, val complete:Boolean) {
        val releases get()=cards.mapNotNull { it.release }
    }
    fun check(playerEdition:String):CheckResult {
        val site=runCatching { get(modCatalogueOrigin+"catalogue.json") { stream ->
            val out=ByteArrayOutputStream();PackageFormat.transfer(stream,out,256*1024L);JSONObject(out.toString("UTF-8"))
        } }
        val batch=runCatching { readOfficialMods()?.let{(tag,text)->parse(JSONObject(text),playerEdition,tag,includingNewerPlayers=true)}.orEmpty() }
        val community=runCatching { published() }
        val siteCards=site.getOrNull()?.let{feed->ModDirectory.cards(feed,parse(feed,playerEdition,includingNewerPlayers=true),community.getOrNull() ?: JSONObject(),playerEdition)}.orEmpty()
        val cards=EditionMods.join(siteCards,batch.getOrNull().orEmpty(),playerEdition)
        require(site.isSuccess || cards.isNotEmpty()){ "Mod catalogue unavailable." }
        return CheckResult(cards,site.isSuccess && batch.isSuccess && community.isSuccess)
    }
    private fun <T> verified(c:Context,r:Release,save:(File)->T):T {
        val file=File.createTempFile("catalogue-",".roto",c.cacheDir)
        try {
            r.listing?.let { require(it.approved(published())){"Approved catalogue listing changed."} }
            val receive:(InputStream)->Unit={ src->file.outputStream().use { require(PackageFormat.transfer(src,it,r.bytes.toLong())==r.bytes.toLong()) {"Incomplete download."} } }
            if(r.sitePath==null)readModRelease(r.url,receive) else get(modCatalogueOrigin+r.sitePath.removePrefix("/"),receive)
            require(PackageFormat.digest(file.readBytes())==r.hash){"Mod download did not match the catalogue."}
            return save(file)
        } finally {file.delete()}
    }
    fun apply(c:Context, lib:Library, offer:Pair<Library.Item,Release>) {
        val (row,r)=offer
        require(match(listOf(r),listOf(row)).isNotEmpty()) {"Not an update for this mod."}
        verified(c,r){lib.update(it,row,r.bundle,r.version,Packs::validate)}
    }
    fun download(c:Context, lib:Library, r:Release, installed:Library.Item?):String {
        if(installed!=null){apply(c,lib,installed to r);return "Updated to v${r.version}"}
        verified(c,r){lib.installReviewed(it,r.id,r.bundle,r.version,Packs::validate)}
        return "Added to your library"
    }
}
