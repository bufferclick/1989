package app.buffer.n1989.studio

import app.buffer.n1989.Library
import app.buffer.n1989.ManagerIndex
import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test

class ModCatalogueTest {
    private val tag = "roto-mods-26.18"
    private val family = "9a541bb9-3688-46f3-9add-12e3051acc94"
    private val digest = "a".repeat(64)
    private fun row() = JSONObject().put("id", "buffer.no-start-credits").put("bundleId",family)
        .put("version","1.1").put("bytes",562).put("sha256",digest).put("requiresPlayer","26.18")
        .put("file","https://github.com/bufferclick/1989/releases/download/$tag/No-Start-Credits.roto").put("legacy",JSONArray())
    private fun feed(r:JSONObject) = JSONObject().put("schema",1).put("channel","stable").put("tag",tag).append("playerUpdates",r)

    @Test fun newerCompatibleRevisionOnlyEvenForAnOffRow() {
        val index=feed(row());assertTrue(ModUpdates.parse(index,"26.17",tag).isEmpty())
        val official=ModUpdates.parse(index,"26.18",tag);val r=official.single()
        val old=r.copy(version="1.0",bytes=524,hash="b".repeat(64))
        assertEquals(official,ModUpdates.merge(listOf(old),official))
        assertEquals(official,ModUpdates.merge(official,official))
        val installed=Library.Item(r.id,false,JSONObject().put("version","1.0"),family)
        assertEquals(listOf(installed to r),ModUpdates.match(official,listOf(installed)))
        assertTrue(ModUpdates.match(official,listOf(installed.copy(bundle="other"))).isEmpty())
        installed.manifest.put("version","1.1");assertTrue(ModUpdates.match(official,listOf(installed)).isEmpty())
    }
    @Test fun invalidOrConflictingOffersNeverGrantReplacementRights() {
        for (bad in listOf(feed(row()).put("channel","preview"),feed(row()).put("tag","roto-mods-26.19"),
                feed(row().put("file","https://example.org/file.roto")),feed(row().apply{remove("requiresPlayer")}),
                feed(row().put("requiresPlayer","0.1.2")),feed(row().put("community",JSONObject())))) {
            assertThrows(Exception::class.java) { ModUpdates.parse(bad,"26.18",tag) }
        }
        val r=ModUpdates.parse(feed(row()),"26.18",tag).single()
        for (bad in listOf(r.copy(hash="b".repeat(64)),r.copy(bundle="other"),r.copy(id="buffer.other"),
                r.copy(listing=ModUpdates.Listing("key","1",1,"https://example.org")))) {
            assertThrows(Exception::class.java) { ModUpdates.merge(listOf(bad),listOf(r)) }
        }
    }
    @Test fun modTagDiscoveryDoesNotSelectPlayerOrCompilerTags() {
        fun packet(s:String)="%04x".format(s.length+4)+s
        val ad=packet("# service=git-upload-pack\n")+"0000"+listOf("1989-player-v26.99","roto-compiler-26.99",tag,tag+"^{}","roto-mods-preview-26.19").joinToString("") {
            packet("${"a".repeat(40)} refs/tags/$it\n")
        }+"0000"
        assertEquals(listOf("26.18"),ManagerIndex.advertisedVersions(ad.toByteArray(),"roto-mods-"))
    }
}
