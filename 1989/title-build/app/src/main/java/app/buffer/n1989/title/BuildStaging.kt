package app.buffer.n1989.title

import java.io.IOException
import java.io.OutputStream
import java.util.zip.CRC32

/** ZIP_STORED needs the final length and CRC before its local header. Measure the
 * transform over the verified snapshot, then replay it straight into the archive.
 * ZipOutputStream checks the written length/CRC on closeEntry. No bundle or audio
 * bank needs a second full-sized temporary file (and DEFLATED needs no dry run). */
internal data class StoredSize(val bytes: Long, val crc: Long)
internal fun measureStored(write: (OutputStream) -> Unit): StoredSize {
    val crc = CRC32(); var size = 0L
    write(object : OutputStream() {
        override fun write(b: Int) { crc.update(b); size++ }
        override fun write(b: ByteArray, off: Int, len: Int) { crc.update(b, off, len); size += len }
    })
    return StoredSize(size, crc.value)
}

internal const val SPACE_RESERVE = 32L * 1024 * 1024
internal fun requireRoom(available: Long, writing: Long) {
    require(writing >= 0 && writing <= Long.MAX_VALUE - SPACE_RESERVE)
    val needed = writing + SPACE_RESERVE
    if (available < needed) throw IOException("Need ${(needed + 999_999) / 1_000_000} MB free internally for this step; ${available / 1_000_000} MB available. Keep 1989 and your game installed.")
}
