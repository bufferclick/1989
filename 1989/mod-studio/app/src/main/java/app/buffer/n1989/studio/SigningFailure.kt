package app.buffer.n1989.studio

import java.io.FileNotFoundException

/** Keep the actionable operation. Do not include a document URI, path, key, or save in a report. */
internal fun signingFailure(stage:String, error:Throwable):String {
    val cause=generateSequence(error){it.cause}.take(8).toList()
    val storage=cause.firstNotNullOfOrNull { it.message?.takeIf { m->m.startsWith("Need ") && " MB free internally for this step; " in m } }
    val detail=when {
        storage!=null -> storage
        cause.any{(it.message ?: "").contains("ENOSPC",ignoreCase=true) || (it.message ?: "").contains("no space left",ignoreCase=true)} -> "Internal storage filled during this step. Free space outside 1989 and retry."
        error is LinkageError -> "This signing component could not run on this Android version (${error.javaClass.simpleName})."
        error is OutOfMemoryError -> "Android ran out of app memory. Close other apps and try without a custom model or track."
        stage.startsWith("Opening this installation") -> "Android could not open or create the game update key. Unlock this phone and retry. Do not clear 1989’s data or reinstall it."
        stage.startsWith("Checking the original") && cause.any{it is SecurityException || it is FileNotFoundException} -> "1989 cannot read the selected original. Choose the local Mobile 1.3.3 APK again in Android Files."
        error is IllegalArgumentException || error is IllegalStateException -> error.message?.takeIf{it.length in 1..180 && '/' !in it && '\n' !in it && it !in setOf("Failed requirement.","Check failed.")}
            ?: "The selected input did not pass this step’s checks."
        else -> "Android reported ${error.javaClass.simpleName}."
    }
    return "${stage.removeSuffix("…")}: $detail No game was installed."
}
