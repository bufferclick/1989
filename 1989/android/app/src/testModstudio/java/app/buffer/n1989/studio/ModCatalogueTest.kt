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
    private fun row() = JSONObject().put("id", "buffer.example-menu").put("bundleId",family)
        .put("version","1.1").put("bytes",562).put("sha256",digest).put("requiresPlayer","26.18")
        .put("file","https://github.com/bufferclick/1989/releases/download/$tag/Example-Menu.roto").put("legacy",JSONArray())
    private fun feed(r:JSONObject) = JSONObject().put("schema",1).put("channel","stable").put("tag",tag).append("playerUpdates",r)

    @Test fun newerCompatibleRevisionOnlyEvenForAnOffRow() {
        val index=feed(row());assertTrue(ModUpdates.parse(index,"26.17",tag).isEmpty())
        val official=ModUpdates.parse(index,"26.18",tag);val r=official.single()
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
        assertThrows(Exception::class.java){ModUpdates.parse(feed(row()).append("playerUpdates",row()),"26.18")}
    }
    @Test fun browserAndHomeUseOnlyTheRevisionDisplayedOnTheWebsite(){
        val j=row();val card=JSONObject().put("id",j.getString("id")).put("title","Example Menu").put("github","bufferclick").put("category","Utilities").put("description","Example settings").put("version","1.1").put("download",j.getString("file"))
        val site=feed(j).append("standalone",card);val rows=ModUpdates.parse(site,"26.18")
        fun listed(player:String="26.18")=ModDirectory.cards(site,rows,JSONObject(),player).single()
        assertEquals(rows.single(),listed().release);assertEquals("Install",ModDirectory.action(listed(),emptyList()).label)
        assertEquals("Needs player 26.18",listed("26.17").unavailable)
        val off=Library.Item(j.getString("id"),false,JSONObject().put("version","1.0"),family)
        assertEquals("Update",ModDirectory.action(listed(),listOf(off)).label)
        off.manifest.put("version","2.0");assertFalse(ModDirectory.action(listed(),listOf(off)).enabled)
        assertEquals("Different mod family",ModDirectory.action(listed(),listOf(off.copy(bundle="other"))).label)
        assertEquals(listOf(listed()),ModDirectory.filter(listOf(listed())," BUFFER ","Utilities"));assertTrue(ModDirectory.filter(listOf(listed()),"credits","Visuals").isEmpty())
        val unavailable=off.copy(id="local.unknown",bundle=null)
        val ahead=ModDirectory.compare(listOf(listed()),listOf(off,unavailable));assertTrue(ahead[0].different);assertFalse(ahead[0].canUpdate);assertNull(ahead[1].website)
        off.manifest.put("version","1.0");assertTrue(ModDirectory.compare(listOf(listed()),listOf(off)).single().canUpdate)
        val tooOld=ModDirectory.compare(listOf(listed("26.17")),listOf(off)).single();assertTrue(tooOld.different);assertFalse(tooOld.canUpdate)
        card.put("version","1.0");assertNull(listed().release);card.put("version","1.1").put("download","https://example.org/page");assertNull(listed().release)
        card.put("id",ModDirectory.RETIRED);assertTrue(ModDirectory.cards(site,rows,JSONObject(),"26.18").isEmpty())
    }
    @Test fun withdrawnSiteFamiliesStayOutOfOldFeedsWithoutErasingImportedFiles(){
        for(id in listOf("buffer.legacy-granny", "example.low-gravity", "buffer.classic-wake", "buffer.practice-menu", "buffer.soft-fall", "buffer.field-clock", "buffer.lantern-shift", "buffer.stick-left", "buffer.stick-low")){
            val r=row().put("id",id);val site=feed(r).append("siteMods",JSONObject().put("id",id))
            val rows=ModUpdates.parse(site,"26.19");assertTrue(rows.isEmpty())
            assertTrue(ModDirectory.cards(site,rows,JSONObject(),"26.19").isEmpty())
            assertFalse(ModDirectory.retired(Library.Item(id,false,JSONObject(),family)))
        }
    }
    @Test fun siteMirrorMustBeAnExactSameOriginDigestAndBasename(){
        val j=row();val path="/packs/$digest/Example-Menu.roto";val sites=JSONObject().put(j.getString("id"),path);val f=feed(j).put("siteFiles",sites)
        assertEquals(path,ModUpdates.parse(f,"26.18").single().sitePath)
        for(unsafe in listOf("https://example.org"+path,"/packs/../"+path,path+"?track=1",path.replace(digest,"c".repeat(64)))){
            sites.put(j.getString("id"),unsafe);assertThrows(Exception::class.java){ModUpdates.parse(f,"26.18")}
        }
    }
    @Test fun siteOnlyFilesAreBoundToOneOriginOneFamilyAndNeverLeakIntoTheOldRegister() {
        val j=row();val path="/packs/$digest/Example-Menu.roto"
        val f=feed(row()).put("playerUpdates", JSONArray()).append("siteUpdates",j.put("file",path))
            .put("siteFiles",JSONObject().put(j.getString("id"),path))
        assertEquals(path,ModUpdates.parse(f,"26.18").single().sitePath)
        assertThrows(Exception::class.java){ModUpdates.parse(f,"26.18",tag)}
        for (bad in listOf("//example.org"+path,path+"?x",path.replace("/packs/","/else/"),path.replace(digest,"b".repeat(64)),path.replace("Example-Menu","../other"))) {
            j.put("file",bad);assertThrows(Exception::class.java){ModUpdates.parse(f,"26.18")}
        }
        j.put("file",path);f.append("playerUpdates",row());assertThrows(Exception::class.java){ModUpdates.parse(f,"26.18")}
    }
    @Test fun editionPacksRequireIssuedFamilyAndNeverOverrideASiteDecision(){
        val r=ModUpdates.parse(feed(row()),"26.20",tag).single().copy(id="buffer.custom-music",minimum="26.20",bundle="5ad68a54-02c9-4141-ad86-cec58771c4dd")
        fun cards(p:String, vararg packs:ModUpdates.Release)=EditionMods.join(emptyList(),packs.toList(),p)
        assertTrue(cards("26.20").isEmpty());assertTrue(cards("26.20",r.copy(bundle=family),r.copy(minimum="26.19")).isEmpty())
        val current=cards("26.20",r).single();assertEquals(r,current.release);assertEquals("Custom Music",current.title)
        assertNull(cards("26.19",r).single().release)
        val mismatch=current.copy(release=null,unavailable="No verified file")
        assertEquals(listOf(mismatch),EditionMods.join(listOf(mismatch),listOf(r),"26.20"))
    }
    @Test fun liveHostDirectionsAreBoundToTheIssuedControlsFamily(){
        val r=ModUpdates.parse(feed(row()),"26.22",tag).single().copy(id="buffer.better-controls",version="1.0",bundle="bb038577-0a46-4b75-baa8-6a6459fca4dd")
        val old=ModDirectory.Card(r.id,"Better Controls","bufferclick","Gameplay","Build a preset and sign",r.version,null,"No verified file",r)
        assertEquals(listOf(old),EditionMods.join(listOf(old),listOf(r),"26.22"))
        assertNull(EditionMods.gameDirections(old,"26.21"))
        assertTrue(EditionMods.gameDirections(old,"26.22")!!.contains("Test or Save"))
        assertNull(EditionMods.gameDirections(old.copy(family=r.copy(bundle=family)),"26.22"))
        assertNull(EditionMods.gameDirections(old.copy(version="1.1"),"26.22"))
    }
    @Test fun newerOfficialControlsReachExistingInstallationsDuringSiteLag(){
        val first=ModUpdates.parse(feed(row()),"26.23",tag).single().copy(id="buffer.better-controls",version="1.0",bundle="bb038577-0a46-4b75-baa8-6a6459fca4dd")
        val next=first.copy(version="1.1",minimum="26.23");val page=ModDirectory.Card(first.id,"Better Controls","bufferclick","Gameplay","Editor",first.version,first,null)
        val current=EditionMods.join(listOf(page),listOf(next),"26.23").single();assertEquals(next,current.release);assertEquals("1.1",current.version);assertTrue(EditionMods.gameDirections(current,"26.23")!!.contains("Reset controls"))
        for(other in listOf(next.copy(bundle=family),first,next.copy(version="0.9")))assertEquals(page,EditionMods.join(listOf(page),listOf(other),"26.23").single())
        assertEquals(page,EditionMods.join(listOf(page),listOf(next),"26.22").single());val bad=page.copy(release=null);assertEquals(bad,EditionMods.join(listOf(bad),listOf(next),"26.23").single())
    }
    @Test fun modTagDiscoveryDoesNotSelectPlayerOrCompilerTags() {
        fun packet(s:String)="%04x".format(s.length+4)+s
        val ad=packet("# service=git-upload-pack\n")+"0000"+listOf("1989-player-v26.99","roto-compiler-26.99",tag,tag+"^{}","roto-mods-preview-26.19").joinToString("") {
            packet("${"a".repeat(40)} refs/tags/$it\n")
        }+"0000"
        assertEquals(listOf("26.18"),ManagerIndex.advertisedVersions(ad.toByteArray(),"roto-mods-"))
    }
}
