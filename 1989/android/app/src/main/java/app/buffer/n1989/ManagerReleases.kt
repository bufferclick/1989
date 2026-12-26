package app.buffer.n1989

import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.io.InputStream
import java.net.URI
import java.net.URL
import javax.net.ssl.HttpsURLConnection

/** Distinct namespaces: a phone player must never consume the daily manager or game feed. */
internal object ReleaseTrack {
    val player = BuildConfig.APPLICATION_ID.startsWith("app.buffer.n1989.player")
    val prefix = if (player) "1989-player-v" else "v"
    val packageId = if (player) "app.buffer.n1989.player" else "app.buffer.n1989"
    fun apk(version: String) = if (player) "1989.apk" else "1989.$version.apk"
}
/** 1989 shares a repository with the game and website. /releases/latest is NOT a manager feed. */
internal data class ManagerOffer(val version: String, val bytes: Long, val digest: String, val stable: Boolean) {
    val code = editionCode(version)
    val name = ReleaseTrack.apk(version)
    val url = "https://github.com/bufferclick/1989/releases/download/${ReleaseTrack.prefix}$version/$name"
    init { require(bytes in 1..MAX_BYTES && sha.matches(digest)) { "Invalid manager asset identity." } }
    fun record(): String = JSONObject().put("schema", 1).put("package", ReleaseTrack.packageId)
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
            require(j.get("schema") == 1 && j.getString("package") == ReleaseTrack.packageId && channel in setOf("stable", "preview"))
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
        val a = JSONArray(text); val prefix = "refs/tags/${ReleaseTrack.prefix}"
        return (0 until a.length()).map { a.getJSONObject(it).getString("ref") }
            .filter { it.startsWith(prefix) }.map { it.removePrefix(prefix) }.filter(ManagerOffer.edition::matches)
    }
    const val REF_LIMIT = 256 * 1024


    // Git smart HTTP v0's read-only ref advertisement. Read names only, not packs, trees or objects.
    // Require the terminating flush before selecting the newest edition. Ignore branches and peeled tag refs.
    fun advertisedVersions(bytes: ByteArray, tagPrefix: String = ReleaseTrack.prefix): List<String> {
        val tagLine = Regex("(?:[0-9a-f]{40}|[0-9a-f]{64}) refs/tags/${Regex.escape(tagPrefix)}(${ManagerOffer.edition.pattern})")
        require(bytes.size in 1..REF_LIMIT) { "Invalid manager tag list." }
        var at = 0
        fun packet(): String? {
            require(at + 4 <= bytes.size) { "Incomplete manager tag list." }
            val header = String(bytes, at, 4, Charsets.US_ASCII); at += 4
            require(header.all { it in '0'..'9' || it in 'a'..'f' }) { "Invalid tag packet." }
            val n = header.toInt(16)
            if (n == 0) return null
            require(n in 5..65520 && at + n - 4 <= bytes.size) { "Invalid tag packet length." }
            return String(bytes, at, n - 4, Charsets.UTF_8).also { at += n - 4 }
        }
        require(packet() == "# service=git-upload-pack\n" && packet() == null) { "Unexpected tag service." }
        val editions = mutableListOf<String>()
        while (at < bytes.size) {
            val row = packet()
            if (row == null) {
                require(at == bytes.size) { "Unexpected data after tag list." }
                return editions
            }
            val name = row.substringBefore('\u0000').trimEnd('\n')
            tagLine.matchEntire(name)?.let { editions.add(it.groupValues[1]) }
        }
        error("Incomplete manager tag list.")
    }
    fun publishedRecord(tag: String, text: String) = ManagerOffer.parse(text).also {
        require(it.version == tag) { "Published update record does not match its release tag." }
    }
    fun release(version: String, text: String): ManagerOffer? {
        val j = JSONObject(text); require(j.getString("tag_name") == "${ReleaseTrack.prefix}$version")
        if (j.get("draft") == true) return null
        require(j.get("draft") == false && j.get("prerelease") is Boolean)
        val assets = j.getJSONArray("assets"); val name = ReleaseTrack.apk(version)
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
        return ManagerChannel(newest ?: error(if (ReleaseTrack.player) "No stable 1989 player release published yet." else "No published 1989 manager release found."), null)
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
                403, 429 -> error("GitHub release requests limited. Try again later.")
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
    private fun apiOffer(v: String) = page("releases/tags/${ReleaseTrack.prefix}$v")?.let { ManagerIndex.release(v, it.text) }
    private fun apiChannel(installedCode: Int): ManagerChannel {
        val tags = mutableListOf<String>()
        for (i in 1..5) {
            val p = page("git/matching-refs/tags/${ReleaseTrack.prefix}?per_page=100&page=$i") ?: error("Manager release index unavailable.")
            tags += ManagerIndex.versions(p.text)
            if (!p.next) return ManagerIndex.select(tags, installedCode, ::apiOffer)
        }
        error("Manager release index incomplete.")
    }
    private const val REPO = "https://github.com/bufferclick/1989"
    private fun body(c: HttpsURLConnection, limit: Int) = c.inputStream.use { input ->
        ByteArrayOutputStream().use { out -> PackageFormat.transfer(input, out, limit.toLong()); out.toByteArray() }
    }
    private fun publicTags(prefix: String = ReleaseTrack.prefix): List<String> {
        val c = connection(URL("$REPO.git/info/refs?service=git-upload-pack"))
        try {
            c.setRequestProperty("Git-Protocol", "version=0")
            c.setRequestProperty("Accept", "application/x-git-upload-pack-advertisement")
            when (c.responseCode) {
                200 -> Unit
                403, 429 -> error("GitHub release requests limited. Try again later.")
                else -> throw IOException("Tag service unavailable.")
            }
            if (c.contentType?.substringBefore(';') != "application/x-git-upload-pack-advertisement") throw IOException("Tag service unavailable.")
            return ManagerIndex.advertisedVersions(body(c, ManagerIndex.REF_LIMIT), prefix)
        } finally { c.disconnect() }
    }
    override fun channel(installedCode: Int): ManagerChannel {
        // Anonymous phones normally need just public tag names and a tiny, versioned release asset.
        // No account/token, repository-wide /latest, dependence on shared REST quota, or website deployment.
        return try {
            ManagerIndex.select(publicTags(), installedCode) { v ->
                releaseFile(URL("$REPO/releases/download/${ReleaseTrack.prefix}$v/latest.json"), missing = { null }) { c ->
                    ManagerIndex.publishedRecord(v, String(body(c, 8192), Charsets.UTF_8))
                } ?: apiOffer(v) // Tags older than versioned manifests, or non-manager releases.
            }
        } catch (_: IOException) {
            // Independent public HTTPS path for transient transport failures. Never ignore invalid records or signatures.
            apiChannel(installedCode)
        }
    }
    private fun <T> releaseFile(origin: URL, missing: () -> T, consume: (HttpsURLConnection) -> T): T {
        var url = origin
        repeat(3) {
            val c = connection(url)
            try {
                when (c.responseCode) {
                    200 -> return consume(c)
                    404 -> return missing()
                    403, 429 -> error("GitHub release requests limited. Try again later.")
                    301, 302, 303, 307, 308 -> url = ManagerIndex.assetRedirect(c.getHeaderField("Location") ?: error("Missing release location."))
                    else -> throw IOException("Release download unavailable (HTTP ${c.responseCode}).")
                }
            } finally { c.disconnect() }
        }
        error("Too many release redirects.")
    }
    /** Immutable first-party mod catalogues. A working branch, a draft ZIP, and the
     * repository-wide "latest" release are never sources of installable offers. */
    fun officialMods(): Pair<String,String>? {
        val prefix = "roto-mods-"
        val versions = publicTags(prefix).distinct().sortedByDescending(ManagerOffer::editionCode)
        for ((index, version) in versions.filter { ManagerOffer.editionCode(it) >= 26018 }.withIndex()) {
            require(index < 8) { "Too many unpublished mod catalogues." }
            val tag = prefix + version
            val text = releaseFile(URL("$REPO/releases/download/$tag/official-mods.json"), missing = { null }) {
                String(body(it, 256 * 1024), Charsets.UTF_8)
            }
            if (text != null) return tag to text
        }
        return null
    }
    /** Same bounded HTTPS redirect policy as the manager, but never an APK endpoint. */
    fun <T> modFile(url:String,read:(InputStream)->T):T {
        require(modAsset.matches(url)) { "Unreviewed mod release URL." }
        return releaseFile(URL(url),missing={ error("Mod release missing.") }) { c -> c.inputStream.use(read) }
    }
    val modAsset=Regex("https://github[.]com/bufferclick/1989/releases/download/roto-(?:compiler|mods)-[0-9]{2}[.][0-9]{1,3}/[A-Za-z0-9-]{1,80}[.]roto")
    override fun <T> download(o: ManagerOffer, read: (InputStream) -> T): T =
        releaseFile(URL(o.url), missing = { error("This release APK is no longer available.") }) { c ->
            require(c.contentLengthLong == -1L || c.contentLengthLong == o.bytes) { "Unexpected APK length." }
            c.inputStream.use(read)
        }
}
