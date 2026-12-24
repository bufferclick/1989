package app.buffer.n1989.studio

import android.content.Context
import app.buffer.n1989.GitHubManager
import app.buffer.n1989.readModRelease
import app.buffer.n1989.Library
import app.buffer.n1989.PackageFormat
import app.buffer.n1989.modCatalogueOrigin
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import org.json.JSONObject

/** The same public index used by /mods/. Only release records produced by the
 * publisher are actionable. A community landing page is never an APK/ROTO feed. */
internal object ModUpdates {
    private val sha=Regex("[0-9a-f]{64}")
    private fun code(v:String):Long {
        require(v.matches(Regex("[0-9]{1,4}(?:[.][0-9]{1,4}){1,2}")))
        val p=v.split('.').map(String::toLong);return p[0]*100_000_000L+p[1]*10_000L+p.getOrElse(2){0L}
    }
    data class Release(val id:String,val bundle:String,val version:String,val bytes:Int,val hash:String,val legacy:Set<String>,val url:String)
    fun match(feed:List<Release>,rows:List<Library.Item>)=rows.mapNotNull { row ->
        feed.singleOrNull { it.id==row.id && (if(row.bundle!=null) it.bundle==row.bundle else Library.legacyKey(row.manifest) in it.legacy) && code(it.version)>code(row.manifest.getString("version")) }?.let { row to it }
    }
    private fun <T> get(path:String,read:(InputStream)->T):T {
        val conn=URL(modCatalogueOrigin+path).openConnection() as HttpURLConnection
        try {conn.useCaches=false;conn.instanceFollowRedirects=false;conn.connectTimeout=5000;conn.readTimeout=8000
            require(conn.responseCode==200){"Mod catalogue unavailable."};return conn.inputStream.use(read)
        } finally {conn.disconnect()}
    }
    fun check():List<Release> = get("catalogue.json") { stream ->
        val out=ByteArrayOutputStream();PackageFormat.transfer(stream,out,256*1024);val feed=JSONObject(out.toString("UTF-8"));require(feed.get("schema")==1)
        val list=feed.getJSONArray("updates");require(list.length()<=256);val ids=mutableSetOf<String>();val bundles=mutableSetOf<String>()
        (0 until list.length()).map { i->val j=list.getJSONObject(i);val id=j.getString("id");val bundle=j.getString("bundleId");val h=j.getString("sha256");val v=j.getString("version");val n=j.get("bytes")
            require(PackageFormat.id.matches(id) && id.length<=64 && Library.uuid.matches(bundle) && sha.matches(h) && code(v)>=0 && n is Int && n.toLong() in 1..PackageFormat.MAX_ARCHIVE)
            require(ids.add(id) && bundles.add(bundle) && GitHubManager.modAsset.matches(j.getString("file")))
            val a=j.getJSONArray("legacy");require(a.length()<=64);val legacy=(0 until a.length()).map(a::getString).toSet();require(legacy.all(sha::matches))
            Release(id,bundle,v,n,h,legacy,j.getString("file"))
        }
    }
    fun apply(c:Context, lib:Library, offer:Pair<Library.Item,Release>) {
        val (row,r)=offer;val file=File.createTempFile("mod-update-",".roto",c.cacheDir)
        try {
            readModRelease(r.url){src->file.outputStream().use { require(PackageFormat.transfer(src,it,r.bytes.toLong())==r.bytes.toLong()) }}
            require(PackageFormat.digest(file.readBytes())==r.hash){"Mod download did not match the catalogue."}
            lib.update(file,row,r.bundle,r.version,Packs::validate)
        } finally {file.delete()}
    }
}
