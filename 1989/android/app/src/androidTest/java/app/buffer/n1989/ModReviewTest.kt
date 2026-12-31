package app.buffer.n1989

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import java.util.zip.ZipEntry
import java.util.zip.ZipInputStream
import java.util.zip.ZipOutputStream

/** Files inspection is read-only. The approved row may have been removed and
 * re-imported by the time its immutable replacement is committed. */
@RunWith(AndroidJUnit4::class)
class ModReviewTest {
    @Test fun staleReviewCannotReplaceOrReenableAReimportedRow(){
        val inst=InstrumentationRegistry.getInstrumentation();val ctx=inst.targetContext;val lib=Library(ctx)
        val family="1562a7c3-2803-4cd7-852c-c10a42dc4ed1";val id="fixture.review-test"
        fun archive(version:String):File = File.createTempFile("review-test-",".roto",ctx.cacheDir).also{out->
            ZipOutputStream(out.outputStream()).use { dest->dest.setComment("1989.bundle/1:$family")
                ZipInputStream(inst.context.assets.open("sample.roto")).use{src->while(true){val entry=src.nextEntry ?: break;val bytes=src.readBytes();dest.putNextEntry(ZipEntry(entry.name));dest.write(if(entry.name=="manifest.json")JSONObject(String(bytes)).put("id",id).put("version",version).toString().toByteArray() else bytes);dest.closeEntry()}}
            }
        }
        val first=archive("1.0");val next=archive("1.1");val validate={_:File,_:JSONObject->Unit}
        fun row()=lib.items().single{it.id==id}
        try{
            assertNull(lib.review(first,validate).current);lib.install(first);lib.edit(id,"toggle");val before=row();val offer=lib.review(next,validate)
            assertEquals(before.dir,offer.current!!.dir);assertEquals("1.0",row().manifest.getString("version"));assertFalse(row().on)
            lib.edit(id,"remove");lib.install(first);lib.edit(id,"toggle");val reimport=row();assertNotEquals(before.dir,reimport.dir)
            assertTrue(runCatching{lib.update(next,before,family,"1.1",validate)}.isFailure);assertEquals(reimport.dir,row().dir);assertFalse(row().on)
            lib.update(next,reimport,family,"1.1",validate);assertEquals("1.1",row().manifest.getString("version"));assertFalse(row().on);assertTrue(runCatching{lib.review(next,validate)}.isFailure)
        }finally{if(lib.items().any{it.id==id})lib.edit(id,"remove");first.delete();next.delete()}
    }
}
