package app.buffer.n1989.studio

import android.app.Activity
import android.app.AlertDialog
import app.buffer.n1989.Library

internal fun revision(title:String,old:Library.Item,version:String) = "$title: v${old.manifest.getString("version")} → v$version"

/** Discovery and the first tap only present the exact revision(s). Back, outside tap,
 * rotation, and Cancel are not approval. Stale offers are rechecked by Library.update. */
internal fun confirmModUpdates(activity:Activity, revisions:List<String>, onDecline:()->Unit={}, accepted:()->Unit):AlertDialog{
    require(revisions.isNotEmpty());var approved=false
    return AlertDialog.Builder(activity).setTitle(if(revisions.size==1) "Update this mod?" else "Update ${revisions.size} mods?")
        .setMessage(revisions.joinToString("\n")+"\n\nKeep the current order and on/off settings. Your installed game won't change until you sign and install it again.")
        .setNegativeButton("Cancel",null).setPositiveButton("Update"){_,_->approved=true;accepted()}
        .setOnDismissListener{if(!approved)onDecline()}.show()
}
