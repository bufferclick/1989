package app.buffer.n1989

import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test

class ManagerIndexTest {
    // Exercise the actual variant's namespace. Assert the other public product's tags are
    // ignored, even when they have a higher version number; these suites run on both tracks.
    private val player = BuildConfig.APPLICATION_ID in setOf("app.buffer.n1989.player", "app.buffer.n1989.player.rehearsal")
    private val prefix = if (player) "1989-player-v" else "v"
    private val other = if (player) "v" else "1989-player-v"
    private val sha = "b".repeat(64)
    private fun offer(v: String, stable: Boolean = true) = ManagerOffer(v, 456L, sha, stable)
    private fun release(o: ManagerOffer): JSONObject = JSONObject().put("tag_name", "$prefix${o.version}").put("draft", false)
        .put("prerelease", !o.stable).append("assets", JSONObject().put("name", o.name).put("state", "uploaded")
            .put("size", o.bytes).put("digest", "sha256:${o.digest}").put("browser_download_url", o.url))

    @Test fun comparesManagerEditionsNumericallyNotByRepositoryLatest() {
        val tags = ManagerIndex.versions("""[{"ref":"refs/tags/v1.3.3"},{"ref":"refs/tags/${prefix}26.8"},{"ref":"refs/tags/roto-v26.10"},{"ref":"refs/tags/${prefix}26.10"},{"ref":"refs/tags/${other}26.11"},{"ref":"refs/tags/${prefix}26.9"}]""")
        assertEquals(listOf("26.8", "26.10", "26.9"), tags)
        val channel = ManagerIndex.select(tags, 26008) { offer(it, it != "26.10") }
        assertEquals("26.10", channel.newest.version); assertEquals("26.9", channel.upgrade?.version)
        assertNull(ManagerIndex.select(tags, 26010) { offer(it) }.upgrade)
        assertNull(ManagerIndex.select(tags, 26007) { offer(it, false) }.upgrade)
        assertEquals("26.9", ManagerIndex.select(tags, 26008) { if (it == "26.10") null else offer(it) }.newest.version)
    }
    @Test fun readsOnlyCompletePublicTagAdvertisementsAndMatchingVersionedRecords() {
        fun pkt(s: String) = "%04x".format(s.toByteArray().size + 4) + s
        val head = pkt("# service=git-upload-pack\n") + "0000"
        val oid = "a".repeat(40)
        val rows = listOf("HEAD\u0000multi_ack agent=git", "refs/heads/${prefix}26.11", "refs/tags/v1.3.3", "refs/tags/${prefix}26.9", "refs/tags/${prefix}26.9^{}", "refs/tags/${other}26.11", "refs/tags/${prefix}26.10")
        val text = head + rows.joinToString("") { pkt("$oid $it\n") } + "0000"
        assertEquals(listOf("26.9", "26.10"), ManagerIndex.advertisedVersions(text.toByteArray()))
        for (bad in listOf(text.dropLast(4), text + "0000", head + "ffffshort", "0000", head + "-004"))
            assertThrows(Exception::class.java) { ManagerIndex.advertisedVersions(bad.toByteArray()) }
        val preview = offer("26.7", false)
        assertEquals(preview, ManagerIndex.publishedRecord("26.7", preview.record()))
        assertThrows(Exception::class.java) { ManagerIndex.publishedRecord("26.8", preview.record()) }
    }
    @Test fun usesOnlyTheExactPublishedManagerAsset() {
        val o = offer("26.8")
        val file = if (player) "1989.apk" else "1989.26.8.apk"
        assertEquals(file, o.name); assertEquals("https://github.com/bufferclick/1989/releases/download/${prefix}26.8/$file", o.url)
        assertThrows(Exception::class.java) { ManagerIndex.release(o.version, release(o).put("tag_name", "${other}26.8").toString()) }
        assertEquals(o, ManagerIndex.release(o.version, release(o).toString()))
        assertEquals(o, ManagerOffer.parse(o.record())); assertNull(ManagerIndex.release(o.version, release(o).put("draft", true).toString()))
        for ((field, value) in listOf("digest" to sha, "size" to 0, "size" to ManagerOffer.MAX_BYTES+1,
                "browser_download_url" to "https://other.invalid/1989.26.8.apk", "state" to "open")) {
            val j = release(o); j.getJSONArray("assets").getJSONObject(0).put(field, value)
            assertThrows(Exception::class.java) { ManagerIndex.release(o.version, j.toString()) }
        }
        val wrong = release(o); wrong.getJSONArray("assets").getJSONObject(0).put("name", "granny-legacy-v1.3.3.apk")
        assertNull(ManagerIndex.release(o.version, wrong.toString()))
    }
    @Test fun redirectsAreHttpsGitHubAssetHostsOnly() {
        val h = "release-assets.githubusercontent.com"; assertEquals(h, ManagerIndex.assetRedirect("https://$h/path?q=1").host)
        for (url in listOf("http://$h/path", "https://other.invalid/path", "https://$h:8080/path", "https://user@$h/path", "https://$h.evil.invalid/path", "//other.invalid/path")) {
            assertThrows(Exception::class.java) { ManagerIndex.assetRedirect(url) }
        }
    }
}
