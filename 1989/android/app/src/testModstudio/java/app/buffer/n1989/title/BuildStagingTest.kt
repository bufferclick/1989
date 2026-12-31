package app.buffer.n1989.title

import app.buffer.n1989.studio.signingFailure
import java.io.*
import java.util.zip.*
import org.junit.Assert.*
import org.junit.Test

class BuildStagingTest {
    @Test fun measuredStoredEntryRoundTripsAndRejectsAChangedReplay() {
        val data=ByteArray(128*1024+7){(it%251).toByte()}
        fun emit(out:OutputStream){out.write(data[0].toInt());out.write(data,1,data.size-1)}
        val shape=measureStored(::emit)
        assertEquals(data.size.toLong(),shape.bytes)
        fun pack(change:Boolean):ByteArray {
            val bytes=ByteArrayOutputStream()
            ZipOutputStream(bytes).use{z->
                z.putNextEntry(ZipEntry("bank").also{it.method=ZipEntry.STORED;it.size=shape.bytes;it.compressedSize=shape.bytes;it.crc=shape.crc})
                if(change)data[3]++;emit(z);z.closeEntry()
            };return bytes.toByteArray()
        }
        ZipInputStream(pack(false).inputStream()).use { assertEquals("bank",it.nextEntry.name);assertArrayEquals(data,it.readBytes()) }
        assertThrows(ZipException::class.java){pack(true)}
    }
    @Test fun spaceIsRequiredForTheNextStepWithHeadroom() {
        val size=301250979L;requireRoom(size+SPACE_RESERVE,size)
        val failure=assertThrows(IOException::class.java){requireRoom(size+SPACE_RESERVE-1,size)}
        val report=signingFailure("Checking the original game…",failure)
        assertTrue(report.startsWith("Checking the original game: Need "));assertTrue("MB available" in report)
    }
    @Test fun protectedKeyAndDocumentFailuresAreNotInstallerFailures() {
        val key=signingFailure("Opening this installation’s game key…",IllegalStateException("private detail"))
        assertTrue("Do not clear" in key);assertFalse("private detail" in key)
        val doc=signingFailure("Checking the original game…",FileNotFoundException("content://private/123"))
        assertTrue("Files" in doc);assertFalse("content://" in doc)
        assertTrue("app memory" in signingFailure("Reading the selected mods…",OutOfMemoryError()))
    }
}
