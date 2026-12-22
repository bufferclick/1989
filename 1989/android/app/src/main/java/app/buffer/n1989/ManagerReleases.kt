package app.buffer.n1989

import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.net.URI
import java.net.URL
import javax.net.ssl.HttpsURLConnection

/** 1989 shares a repository with the game and website. /releases/latest is NOT a manager feed. */
internal data class ManagerOffer(val version: String, val bytes: Long, val digest: String, val stable: Boolean) {
    val code = editionCode(version)
    val name = "1989.$version.apk"
    val url = "https://github.com/bufferclick/1989/releases/download/v$version/$name"
    init { require(bytes in 1..MAX_BYTES && sha.matches(digest)) { "Invalid manager asset identity." } }
    fun record(): String = JSONObject().put("schema", 1).put("package", "app.buffer.n1989")
        .put("version", version).put("versionCode", code).put("channel", if (stable) "stable" else "preview")
        .put("apk", "downloads/$name").put("sha256", digest).put("bytes", bytes).toString()

    companion object {
        const val MAX_BYTES = 32L * 1024 * 1024
        val edition = Regex("[0-9]{2}\\.[1-9][0-9]{0,2}")
        private val sha = Regex("[0-9a-f]{64}")
        fun editionCode(v: String): Int {
            require(edition.matches(v)) { "Invalid manager edition." }
            return v.substringBefore('.').toInt() * 1000 + v.substringAfter('.').toInt()
        }
        fun size(j: JSONObject, field: String): Long = when (val n = j.get(field)) {
            is Int -> n.toLong(); is Long -> n; else -> error("Invalid manager asset size.")
        }
        fun parse(text: String): ManagerOffer {
            val j = JSONObject(text); val channel = j.getString("channel")
            require(j.get("schema") == 1 && j.getString("package") == "app.buffer.n1989" && channel in setOf("stable", "preview"))
            val o = ManagerOffer(j.getString("version"), size(j, "bytes"), j.getString("sha256"), channel == "stable")
            require(j.get("versionCode") == o.code && j.getString("apk") == "downloads/${o.name}")
            return o
        }
    }
}

internal data class ManagerChannel(val newest: ManagerOffer, val upgrade: ManagerOffer?)
internal interface ManagerSource {
    fun channel(installedCode: Int): ManagerChannel
    fun <T> download(o: ManagerOffer, read: (InputStream) -> T): T
}

internal object ManagerIndex {
    fun versions(text: String): List<String> {
        val a = JSONArray(text); val prefix = "refs/tags/v"
        return (0 until a.length()).map { a.getJSONObject(it).getString("ref") }
            .filter { it.startsWith(prefix) }.map { it.removePrefix(prefix) }.filter(ManagerOffer.edition::matches)
    }
    fun release(version: String, text: String): ManagerOffer? {
        val j = JSONObject(text); require(j.getString("tag_name") == "v$version")
        if (j.get("draft") == true) return null
        require(j.get("draft") == false && j.get("prerelease") is Boolean)
        val assets = j.getJSONArray("assets"); val name = "1989.$version.apk"
        val matches = (0 until assets.length()).map(assets::getJSONObject).filter { it.getString("name") == name }
        if (matches.isEmpty()) return null // Tag for another product, or not yet published.
        val a = matches.single(); require(a.getString("state") == "uploaded")
        val digest = a.getString("digest"); require(digest.startsWith("sha256:"))
        val o = ManagerOffer(version, ManagerOffer.size(a, "size"), digest.removePrefix("sha256:"), !j.getBoolean("prerelease"))
        require(a.getString("browser_download_url") == o.url) { "Unexpected manager download origin." }
        return o
    }
    fun select(versions: List<String>, installed: Int, lookup: (String) -> ManagerOffer?): ManagerChannel {
        var newest: ManagerOffer? = null
        for ((index, v) in versions.distinct().sortedByDescending { ManagerOffer.editionCode(it) }.withIndex()) {
            if (newest != null && ManagerOffer.editionCode(v) <= installed) break
            require(index < 16) { "Too many releases to identify a verified update." }
            val offer = lookup(v) ?: continue
            if (newest == null) newest = offer
            if (offer.code <= installed) break
            if (offer.stable) return ManagerChannel(newest, offer)
        }
        return ManagerChannel(newest ?: error("No published 1989 manager release found."), null)
    }
    fun assetRedirect(location: String): URL {
        val u = URI(location)
        require(u.scheme == "https" && u.host in setOf("release-assets.githubusercontent.com", "objects.githubusercontent.com") &&
            u.port in setOf(-1, 443) && u.rawUserInfo == null && u.rawFragment == null && !u.rawPath.isNullOrEmpty()) { "Untrusted release redirect." }
        return u.toURL()
    }
}

/** Fixed public GitHub endpoints, default platform TLS, no credentials or URL from an intent/setting. */
internal object GitHubManager : ManagerSource {
    private const val API = "https://api.github.com/repos/bufferclick/1989/"
    private data class Page(val text: String, val next: Boolean, val etag: String?)
    // The updater has one worker. Conditional requests still check on re-entry; cached text alone never means 'current'.
    private val cache = LinkedHashMap<String, Page>()
    private fun connection(url: URL) = (url.openConnection() as HttpsURLConnection).apply {
        instanceFollowRedirects = false; connectTimeout = 8000; readTimeout = 12000; useCaches = false
        setRequestProperty("User-Agent", "1989-Manager/${BuildConfig.VERSION_NAME}")
    }
    private fun page(path: String): Page? {
        val c = connection(URL(API + path)); val old = cache[path]
        try {
            c.setRequestProperty("Accept", "application/vnd.github+json")
            old?.etag?.let { c.setRequestProperty("If-None-Match", it) }
            when (c.responseCode) {
                304 -> return old ?: error("No cached release record.")
                404 -> { cache.remove(path); return null }
                403, 429 -> throw IOException("Release service busy. Try again later.")
                200 -> Unit
                else -> throw IOException("Release service unavailable (HTTP ${c.responseCode}).")
            }
            val text = c.inputStream.use { input -> ByteArrayOutputStream().use { out ->
                PackageFormat.transfer(input, out, 256L * 1024); out.toString("UTF-8")
            } }
            val p = Page(text, c.getHeaderField("Link").orEmpty().contains("rel=\"next\""), c.getHeaderField("ETag"))
            if (cache.size >= 20 && !cache.containsKey(path)) cache.remove(cache.keys.first())
            cache[path] = p; return p
        } finally { c.disconnect() }
    }
    override fun channel(installedCode: Int): ManagerChannel {
        val tags = mutableListOf<String>()
        for (i in 1..5) {
            val p = page("git/matching-refs/tags/v?per_page=100&page=$i") ?: error("Manager release index unavailable.")
            tags += ManagerIndex.versions(p.text)
            if (!p.next) return ManagerIndex.select(tags, installedCode) { v -> page("releases/tags/v$v")?.let { ManagerIndex.release(v, it.text) } }
        }
        error("Manager release index incomplete.")
    }
    override fun <T> download(o: ManagerOffer, read: (InputStream) -> T): T {
        var url = URL(o.url)
        repeat(3) {
            val c = connection(url)
            try {
                when (c.responseCode) {
                    200 -> {
                        require(c.contentLengthLong == -1L || c.contentLengthLong == o.bytes) { "Unexpected APK length." }
                        return c.inputStream.use(read)
                    }
                    301, 302, 303, 307, 308 -> url = ManagerIndex.assetRedirect(c.getHeaderField("Location") ?: error("Missing asset location."))
                    else -> throw IOException("APK download unavailable (HTTP ${c.responseCode}).")
                }
            } finally { c.disconnect() }
        }
        error("Too many release redirects.")
    }
}
