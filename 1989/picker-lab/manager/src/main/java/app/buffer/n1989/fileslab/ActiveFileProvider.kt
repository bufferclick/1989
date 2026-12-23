package app.buffer.n1989.fileslab

import android.database.Cursor
import android.database.MatrixCursor
import android.os.CancellationSignal
import android.os.ParcelFileDescriptor
import android.provider.DocumentsContract as DC
import android.provider.DocumentsContract.Document as D
import android.provider.DocumentsContract.Root as R
import android.provider.DocumentsProvider
import java.io.FileNotFoundException

class ActiveFileProvider : DocumentsProvider() {
    private val ctx get() = requireNotNull(context)
    override fun onCreate() = true
    // Lab-only lifecycle breadcrumbs: never log URIs, IDs, document bytes, callers or filenames.
    private fun event(kind: String) { android.util.Log.i("FileDeskLab", kind) }
    private fun MatrixCursor.row(data: Map<String, Any?>) = addRow(columnNames.map { data[it] })
    override fun queryRoots(projection: Array<out String>?): Cursor {
        event("list-roots")
        val c = MatrixCursor(projection ?: arrayOf(R.COLUMN_ROOT_ID, R.COLUMN_DOCUMENT_ID, R.COLUMN_TITLE, R.COLUMN_FLAGS, R.COLUMN_MIME_TYPES, R.COLUMN_ICON, R.COLUMN_SUMMARY, R.COLUMN_AVAILABLE_BYTES))
        c.row(mapOf(R.COLUMN_ROOT_ID to Offer.ROOT, R.COLUMN_DOCUMENT_ID to Offer.ROOT, R.COLUMN_TITLE to "1989 File Desk",
            R.COLUMN_SUMMARY to "Active offered file", R.COLUMN_FLAGS to R.FLAG_LOCAL_ONLY, R.COLUMN_MIME_TYPES to Offer.types.values.joinToString("\n"), R.COLUMN_ICON to android.R.drawable.ic_menu_agenda))
        c.setNotificationUri(ctx.contentResolver, DC.buildRootsUri(Offer.AUTH)); return c
    }
    private fun cursor(p: Array<out String>?) = MatrixCursor(p ?: arrayOf(D.COLUMN_DOCUMENT_ID, D.COLUMN_DISPLAY_NAME, D.COLUMN_MIME_TYPE, D.COLUMN_SIZE, D.COLUMN_FLAGS, D.COLUMN_SUMMARY, D.COLUMN_ICON, D.COLUMN_LAST_MODIFIED))
    private fun MatrixCursor.file(f: Offer.File) = row(mapOf(D.COLUMN_DOCUMENT_ID to f.key, D.COLUMN_DISPLAY_NAME to f.name,
        D.COLUMN_MIME_TYPE to Offer.types[f.path], D.COLUMN_SIZE to f.size, D.COLUMN_FLAGS to 0))
    override fun queryDocument(documentId: String, projection: Array<out String>?): Cursor = cursor(projection).apply {
        event(if (documentId == Offer.ROOT) "root-info" else "file-info")
        if (documentId == Offer.ROOT) row(mapOf(D.COLUMN_DOCUMENT_ID to Offer.ROOT, D.COLUMN_DISPLAY_NAME to "1989 File Desk",
            D.COLUMN_MIME_TYPE to D.MIME_TYPE_DIR, D.COLUMN_FLAGS to D.FLAG_DIR_BLOCKS_OPEN_DOCUMENT_TREE))
        else file(Offer.current(ctx)?.takeIf { it.key == documentId } ?: throw FileNotFoundException("Offer ended"))
    }
    override fun queryChildDocuments(parentDocumentId: String, projection: Array<out String>?, sortOrder: String?): Cursor {
        if (parentDocumentId != Offer.ROOT) throw FileNotFoundException("Not a folder")
        return cursor(projection).apply {
            val f = Offer.current(ctx); event(if (f != null) "list-one" else "list-empty"); f?.let { file(it) }; setNotificationUri(ctx.contentResolver, DC.buildChildDocumentsUri(Offer.AUTH, Offer.ROOT))
        }
    }
    override fun openDocument(documentId: String, mode: String, signal: CancellationSignal?): ParcelFileDescriptor {
        signal?.throwIfCanceled(); return Offer.open(ctx, documentId, mode).also { event("open-read") }
    }
}
