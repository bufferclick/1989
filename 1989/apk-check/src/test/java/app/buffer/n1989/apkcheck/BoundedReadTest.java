package app.buffer.n1989.apkcheck;

import org.junit.Test;
import static org.junit.Assert.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.zip.*;

public class BoundedReadTest {
    @Test public void hashesExactlyTheCopiedBytes() throws IOException {
        byte[] value="abc".getBytes(StandardCharsets.UTF_8); ByteArrayOutputStream out=new ByteArrayOutputStream();
        BoundedRead.Fingerprint fp=BoundedRead.copy(new ByteArrayInputStream(value),out,3,n->{});
        assertEquals(3,fp.bytes); assertArrayEquals(value,out.toByteArray());
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",fp.sha);
    }
    @Test public void refusesOversizeAndNonprogressingInput() {
        assertThrows(BoundedRead.Limit.class,()->BoundedRead.copy(new ByteArrayInputStream(new byte[9]),null,8,n->{}));
        InputStream stalled=new InputStream(){public int read(){return 0;} public int read(byte[] b,int off,int len){return 0;}};
        assertThrows(IOException.class,()->BoundedRead.copy(stalled,null,8,n->{}));
    }
    @Test public void countsOnlyRecognizedLayoutNames() throws IOException {
        File f=File.createTempFile("layout-",".zip");
        try {
            try (ZipOutputStream z=new ZipOutputStream(new FileOutputStream(f))) {
                z.setComment("test comment"); for (String n:new String[]{"AndroidManifest.xml","lib/arm64-v8a/libil2cpp.so","assets/bin/Data/global","assets/mods/demo.ROTO","assets/models/mesh","art/outside.roto"}) {
                    z.putNextEntry(new ZipEntry(n));z.write(1);z.closeEntry();
                }
            }
            Layout l=Layout.inspect(f); assertTrue(l.hasManifest && l.unity && l.il2cpp); assertEquals(3,l.assets); assertEquals(1,l.hints);assertEquals(1,l.roto); assertEquals("arm64-v8a",l.abis.first());
            try(RandomAccessFile r=new RandomAccessFile(f,"rw")){r.setLength(r.length()-8);}
            assertThrows(IOException.class,()->Layout.inspect(f));
        } finally {f.delete();}
    }
}
