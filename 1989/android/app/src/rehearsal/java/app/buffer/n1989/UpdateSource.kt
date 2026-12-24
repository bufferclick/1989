package app.buffer.n1989

import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL

/** Only in app.buffer.n1989.updatecheck. Runs against a runner-owned loopback fixture, never ships. */
internal val managerSource: ManagerSource = object : ManagerSource {
    private fun <T> get(path: String, read: (InputStream) -> T): T {
        val c = URL("http://127.0.0.1:18789/$path").openConnection() as HttpURLConnection
        try {
            c.useCaches = false; c.instanceFollowRedirects = false; c.connectTimeout = 3000; c.readTimeout = 35000
            check(c.responseCode == 200); return c.inputStream.use(read)
        } finally { c.disconnect() }
    }
    private fun text(path: String) = get(path) { it.bufferedReader().readText() }
    override fun channel(installedCode: Int) = ManagerIndex.select(ManagerIndex.versions(text("refs")), installedCode) { v ->
        ManagerIndex.release(v, text("releases/v$v"))
    }
    override fun <T> download(o: ManagerOffer, read: (InputStream) -> T) = get(o.name, read)
}

internal const val modCatalogueOrigin="http://127.0.0.1:18789/"
internal fun <T> readModRelease(url:String,read:(InputStream)->T):T {
    require(GitHubManager.modAsset.matches(url));val c=URL(modCatalogueOrigin+url.substringAfterLast('/')).openConnection() as HttpURLConnection
    try{c.instanceFollowRedirects=false;c.connectTimeout=3000;c.readTimeout=8000;require(c.responseCode==200);return c.inputStream.use(read)}finally{c.disconnect()}
}

internal const val publicModListings="http://127.0.0.1:18789/catalog.json"
