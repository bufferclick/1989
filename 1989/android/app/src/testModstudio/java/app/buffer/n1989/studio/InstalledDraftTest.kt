package app.buffer.n1989.studio

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import java.util.Base64
import java.util.Properties

class InstalledDraftTest {
    private val manager="app.buffer.n1989.player"
    private fun config(scope:String, vararg rows:Pair<Boolean,List<String>>) = Properties().apply {
        setProperty("manager",manager);setProperty("profile",scope)
        val catalogue=JSONArray();for((on,slots) in rows)catalogue.put(JSONObject().put("on",on).put("slots",JSONArray(slots)))
        setProperty("catalogue", Base64.getEncoder().encodeToString(catalogue.toString().toByteArray(Charsets.UTF_8)))
    }
    @Test fun sectionsFollowTheInstalledWinnerAndScope(){
        val global=config("global",true to listOf(MUSIC,INTRO));val isolated="app.buffer.n1989.mods.morning"
        val separate=config(isolated,true to listOf(OPTIMIZED))
        assertEquals("global",installedDraftScope(global,manager,"music"));assertEquals("global",installedDraftScope(global,manager,"intro"))
        assertEquals(isolated,installedDraftScope(separate,manager,"budget"))
        assertThrows(IllegalArgumentException::class.java){installedDraftScope(separate,manager,"music")}
    }
    @Test fun offRowsAndReplacedSlotsAreNotSettings(){
        val c=config("global",false to listOf(MUSIC),true to emptyList())
        assertThrows(IllegalArgumentException::class.java){installedDraftScope(c,manager,"music")}
        assertThrows(IllegalArgumentException::class.java){installedDraftScope(c,"other.player","music")}
    }
}
