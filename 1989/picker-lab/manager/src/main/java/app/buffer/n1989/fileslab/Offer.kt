package app.buffer.n1989.fileslab

import android.content.Context
import android.content.Intent
import android.os.ParcelFileDescriptor
import android.provider.DocumentsContract as DC
import app.buffer.n1989.Library
import java.io.FileNotFoundException
import java.util.UUID

/** One explicitly offered winner, not a filesystem browser. Tokens identify offers, never paths. */
internal object Offer {
    const val AUTH = "app.buffer.n1989.fileslab.documents"
    const val ROOT = "active-files"
    val types = mapOf("overlay/menu/lantern.json" to "application/json", "overlay/menu/subtitle.txt" to "text/plain")
    data class File(val key: String, val path: String, val owner: String, val size: Long, val opens: Int) {
        val name get() = path.substringAfterLast('/')
    }
    private fun prefs(c: Context) = c.getSharedPreferences("offer", 0)
    fun current(c: Context): File? = synchronized(Library.lock) {
        val p = prefs(c); val key = p.getString("key", null) ?: return null
        val path = p.getString("path", null) ?: return null
        val owner = p.getString("owner", null) ?: return null
        if (path !in types) return null
        val lib = Library(c); if (lib.winningId(path) != owner) return null
        val rows = lib.items().first { it.id == owner }.manifest.getJSONArray("files")
        val row = (0 until rows.length()).map { rows.getJSONObject(it) }.first { it.getString("path") == path }
        File(key, path, owner, row.getLong("bytes"), p.getInt("opens", 0))
    }
    private fun notify(c: Context) {
        c.contentResolver.notifyChange(DC.buildRootsUri(AUTH), null)
        c.contentResolver.notifyChange(DC.buildChildDocumentsUri(AUTH, ROOT), null)
    }
    fun stop(c: Context): Unit = synchronized(Library.lock) {
        val old = prefs(c).getString("key", null)
        check(prefs(c).edit().clear().commit())
        if (old != null) c.revokeUriPermission(DC.buildDocumentUri(AUTH, old), Intent.FLAG_GRANT_READ_URI_PERMISSION)
        notify(c)
    }
    fun start(c: Context, path: String) = synchronized(Library.lock) {
        require(path in types); val owner = Library(c).winningId(path) ?: error("No enabled file at this slot")
        stop(c)
        check(prefs(c).edit().putString("key", UUID.randomUUID().toString()).putString("path", path)
            .putString("owner", owner).putInt("opens", 0).commit())
        notify(c)
    }
    fun open(c: Context, id: String, mode: String): ParcelFileDescriptor = synchronized(Library.lock) {
        if (mode != "r") throw FileNotFoundException("Read only")
        val f = current(c)?.takeIf { it.key == id } ?: throw FileNotFoundException("Offer ended")
        val (owner, fd) = Library(c).openWithOwner(f.path)
        if (owner != f.owner) { fd.close(); throw FileNotFoundException("Winner changed") }
        prefs(c).edit().putInt("opens", (f.opens.toLong() + 1).coerceAtMost(Int.MAX_VALUE.toLong()).toInt()).apply()
        fd
    }
}
