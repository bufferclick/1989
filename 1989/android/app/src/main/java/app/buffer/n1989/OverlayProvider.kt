package app.buffer.n1989

import android.content.*
import android.database.MatrixCursor
import android.net.Uri
import android.os.Binder

/** Opt-in data API, not a DLL loader. Never shares with an unconfirmed game. */
class OverlayProvider:ContentProvider() {
    override fun onCreate()=true
    private fun library():Library { val c=context!!;val pkg=Game.selected(c);if(pkg==null || !Game.supports(c,pkg) || pkg !in (c.packageManager.getPackagesForUid(Binder.getCallingUid()) ?: emptyArray())) throw SecurityException("Confirmed ROTO host required");return Library(c) }
    override fun query(uri:Uri,projection:Array<out String>?,selection:String?,selectionArgs:Array<out String>?,sortOrder:String?):MatrixCursor {
        val lib=library();require(uri.path=="/v1/stack");return MatrixCursor(arrayOf("id","version","title")).apply {lib.items().filter {it.on}.forEach { addRow(arrayOf(it.id,it.manifest.getString("version"),it.manifest.getString("title"))) } }
    }
    override fun openFile(uri:Uri,mode:String):android.os.ParcelFileDescriptor { val lib=library();require(mode=="r" && uri.pathSegments.take(2)==listOf("v1","files"));return lib.open(uri.pathSegments.drop(2).joinToString("/")) }
    override fun getType(uri:Uri)="application/octet-stream"
    override fun insert(uri:Uri,values:ContentValues?):Uri?=throw UnsupportedOperationException()
    override fun update(uri:Uri,values:ContentValues?,selection:String?,selectionArgs:Array<out String>?):Int=throw UnsupportedOperationException()
    override fun delete(uri:Uri,selection:String?,selectionArgs:Array<out String>?):Int=throw UnsupportedOperationException()
}
