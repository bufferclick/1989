package app.buffer.n1989.studio

import android.content.ComponentName
import android.content.Context
import android.content.Intent

/** Explicit Return to 1989 goes to the player's task. Close still just finishes
 * the picker and returns to the same running game. No game intent comes from a file. */
internal fun playerHomeIntent(context:Context):Intent = Intent.makeMainActivity(ComponentName(context,ModStudio::class.java))
    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP)
