package app.buffer.n1989.studio

import org.junit.Assert.*
import org.junit.Test
import java.util.Properties

class IntroChoiceTest {
    @Test fun oneTimelineOwnsAllThreeBedClips(){
        for(rate in listOf(.7f,1f,7.5f,20f)){
            val intro=IntroChoice(true,rate)
            assertFalse(intro.classicWake(true));assertFalse(intro.classicWake(false))
            assertEquals(rate!=1f,intro.needsClock(1f))
            // A separately selected base clock must not override an explicit 1× intro.
            assertTrue(intro.needsClock(4f))
        }
        val off=IntroChoice(false,1f)
        assertTrue(off.classicWake(true));assertFalse(off.classicWake(false));assertFalse(off.needsClock(4f))
    }
    @Test fun explicitOneAndOffHaveDifferentInstallReceipts(){
        val config=Properties();val normal=IntroChoice(true,1f);val off=IntroChoice(false,1f)
        assertNotEquals(off.stageKey,normal.stageKey);assertNotEquals(normal.stageKey,IntroChoice(true,7.5f).stageKey)
        assertTrue(normal.differs(config));assertFalse(off.differs(config))
        config.setProperty("introMode","true") // Older receipt: on meant 20×.
        assertFalse(IntroChoice(true,20f).differs(config));assertTrue(normal.differs(config))
        config.setProperty("introSpeed","1.0");assertFalse(normal.differs(config));assertTrue(off.differs(config))
        config.setProperty("introMode","false");assertFalse(off.differs(config));assertTrue(normal.differs(config))
    }
}
