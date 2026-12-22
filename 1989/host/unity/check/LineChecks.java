package app.buffer.roto;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.zip.ZipFile;

public final class LineChecks {
    static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    static String read(String s) throws Exception { return SubtitleLine.read(new ByteArrayInputStream(s.getBytes(StandardCharsets.UTF_8))); }
    public static void main(String[] args) throws Exception {
        try (ZipFile z = new ZipFile(args[0]); InputStream in = z.getInputStream(z.getEntry("overlay/menu/subtitle.txt"))) { check("Legacy: Granny".equals(SubtitleLine.read(in))); }
        String max = "🌘".repeat(96); check(max.equals(read(max))); check("<b>literal</b>".equals(read("<b>literal</b>")));
        for (String s : new String[]{"", " \u2009", "\n", "a\r\nb", "a\u2028b", "a\u202eb", "a\u0000b", "a".repeat(97), max+"x"}) check(read(s) == null);
        try { SubtitleLine.read(new ByteArrayInputStream(new byte[]{(byte)0x80})); throw new AssertionError(); } catch (java.nio.charset.CharacterCodingException expected) { }
        System.out.println("Accepted the actual released subtitle, literal markup and bounded UTF-8; rejected invalid/oversize/multiline input.");
    }
}
