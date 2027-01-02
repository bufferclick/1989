package app.buffer.n1989.studio

import app.buffer.n1989.game.IntroMultiplier
import java.util.Properties

/** One owner for the bed timeline. The scoped simulation clock already advances
 * every key on the camera. Applying Classic Wake as well would turn 20× into 200×. */
internal data class IntroChoice(val selected:Boolean, val speed:Float) {
    init { require(IntroMultiplier.valid(speed) && (selected || speed==1f)) }
    val stageKey get()=if(selected) "set:$speed" else "off"
    fun classicWake(loaded:Boolean)=loaded && !selected
    fun needsClock(base:Float)=selected && (speed!=1f || base!=1f)
    fun differs(installed:Properties):Boolean {
        val on=installed.getProperty("introMode")=="true"
        val installedSpeed=installed.getProperty("introSpeed")?.toFloatOrNull() ?: if(on)20f else 1f
        return on!=selected || installedSpeed!=speed
    }
}
