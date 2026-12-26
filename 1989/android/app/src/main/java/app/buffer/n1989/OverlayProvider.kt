package app.buffer.n1989

import android.content.ContentProvider
import android.content.ContentValues
import android.database.MatrixCursor
import android.net.Uri
import android.os.Binder
import android.os.Bundle
import android.os.ParcelFileDescriptor

/** Opt-in data interface. The confirmed host can read files and acknowledge only its own current launch. */
class OverlayProvider : ContentProvider() {
    override fun onCreate() = true
    private fun host(): String {
        val c = requireNotNull(context)
        val pkg = Game.selected(c) ?: throw SecurityException("No paired host")
        if (!Game.supports(c, pkg) || c.packageManager.getPackageUid(pkg, 0) != Binder.getCallingUid()) throw SecurityException("Confirmed ROTO host required")
        return pkg
    }
    override fun query(uri: Uri, projection: Array<out String>?, selection: String?, selectionArgs: Array<out String>?, sortOrder: String?): MatrixCursor {
        host(); require(uri.path == "/v1/stack")
        return MatrixCursor(arrayOf("id", "version", "title")).apply {
            Library(requireNotNull(context)).items().filter { it.on }.forEach { addRow(arrayOf(it.id, it.manifest.getString("version"), it.manifest.getString("title"))) }
        }
    }
    override fun openFile(uri: Uri, mode: String): ParcelFileDescriptor = synchronized(Library.lock) {
        val pkg = host(); val c = requireNotNull(context)
        require(mode == "r" && uri.pathSegments.take(2) == listOf("v1", "files"))
        val path = uri.pathSegments.drop(2).joinToString("/"); val lib = Library(c)
        val (id, fd) = lib.openWithOwner(path)
        try { LaunchReceipt.opened(c, pkg, uri.getQueryParameter("launch"), path, id, lib.items()); fd }
        catch (e: Exception) { fd.close(); throw e }
    }
    override fun call(method: String, arg: String?, extras: Bundle?): Bundle {
        val pkg = host(); val c = requireNotNull(context); require(method == LaunchReceipt.ACK)
        return synchronized(Library.lock) { LaunchReceipt.applied(c, pkg, arg, extras?.getString("path").orEmpty(), Library(c).items()) }
    }
    override fun getType(uri: Uri) = "application/octet-stream"
    override fun insert(uri: Uri, values: ContentValues?): Uri? = throw UnsupportedOperationException()
    override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?): Int = throw UnsupportedOperationException()
    override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?): Int = throw UnsupportedOperationException()
}
