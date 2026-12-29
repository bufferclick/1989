package app.buffer.n1989.studio

import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import java.util.Properties

class TrackReceiptTest {
    private val game=JSONObject().put("title",JSONObject().put("id","a").put("name","First.mp3").put("ms",8234))
    @Test fun selectionIsNotInstalledPlayback(){
        assertEquals(false to "Active in this game: First.mp3 · 0:08",trackStatus("a",true,game,"title"))
        assertEquals(true to "Needs game update · In this game: First.mp3 · 0:08",trackStatus("b",true,game,"title"))
        assertTrue(trackStatus("a",false,game,"title").first)
        assertEquals(false to "Active in this game: Original",trackStatus("b",false,game,"background"))
        assertTrue(trackStatus("b",true,null,"title").second.contains("unknown"))
    }
    @Test fun disabledChaseDoesNotChangeTheSpiderBank(){
        assertFalse(spiderChange(true,null,game));assertTrue(spiderChange(true,"track",game))
        assertFalse(spiderChange(false,"track",game));assertTrue(spiderChange(false,null,game.put("spider",true)))
    }
    @Test fun oldReceiptIsNotEvidenceThatTheOriginalIsInstalled(){
        assertNull(installedTracks(Properties()));assertNull(installedTracks(Properties().apply{setProperty("tracks","?")}))
        fun read(raw:String)=installedTracks(Properties().apply{setProperty("tracks",java.util.Base64.getEncoder().encodeToString(raw.toByteArray()))})
        for(raw in listOf("{\"spider\":true}","{\"spider\":false,\"title\":{}}","{\"unknown\":1}"))assertNull(read(raw))
        assertNotNull(read("{\"spider\":false}"));assertNotNull(read("{}"))
        assertEquals("song.mp3",songLabel(" \u202esong.mp3\n"));assertTrue(songLabel("a".repeat(500)).length<=160)
    }
}
