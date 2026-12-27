package app.buffer.n1989.studio

import org.junit.Assert.*
import org.junit.Test

class GameTargetTest {
    @Test fun onlyFirstInstallOrKnownSameKeyUpdate(){
        val id="app.buffer.n1989.grannylegacy.modded";val other="app.buffer.n1989.mods.local.first"
        assertTrue(safeGlobalTarget(null,id,emptySet(),false,false))
        assertTrue(safeGlobalTarget(id,id,setOf(id,other),true,false))
        assertFalse(safeGlobalTarget(id,id,emptySet(),false,false)) // selected game is gone
        assertFalse(safeGlobalTarget(id,id,setOf(id),false,true))   // selected ID has another key
        assertFalse(safeGlobalTarget(null,id,setOf(other),false,false)) // old game exists, target not selected
        assertFalse(safeGlobalTarget(null,id,setOf(id),true,false)) // do not guess even an owned target
        assertFalse(safeGlobalTarget(null,id,emptySet(),false,true)) // installed target without a launcher
        assertFalse(safeGlobalTarget(other,id,setOf(id,other),true,false))
    }
}
