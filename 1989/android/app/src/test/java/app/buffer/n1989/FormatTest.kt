package app.buffer.n1989
import org.junit.Assert.*
import org.junit.Test
import java.io.*
import java.nio.file.Files
import java.util.zip.*
class FormatTest {
 @Test fun acceptsCompilerOutputAndMatchesData(){val dir=Files.createTempDirectory("roto").toFile();try{val m=PackageFormat.unpack(File(System.getProperty("user.dir"),"src/test/resources/sample.roto"),dir);assertEquals("buffer.field-clock",m.getString("id"));assertTrue(File(dir,"overlay/hud/clock.json").readText().contains("stopwatch"))}finally{dir.deleteRecursively()}}
 @Test fun rejectsTraversalAndExecutable(){for(n in listOf("../outside","overlay/payload.dll")){val dir=Files.createTempDirectory("roto").toFile();try{val z=File(dir,"x.zip");ZipOutputStream(z.outputStream()).use{out->for(s in listOf("manifest.json",n)){out.putNextEntry(ZipEntry(s));out.write(1);out.closeEntry()}};val dest=File(dir,"d");dest.mkdir();assertThrows(Exception::class.java){PackageFormat.unpack(z,dest)};assertTrue(dest.list()!!.isEmpty())}finally{dir.deleteRecursively()}}}
}
