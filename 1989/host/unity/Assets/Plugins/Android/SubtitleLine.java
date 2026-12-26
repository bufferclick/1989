package app.buffer.roto;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;

/** One literal single-line label; never interpret this resource as markup, a filename or code. */
final class SubtitleLine {
    private SubtitleLine() {}

    static String read(InputStream stream) throws IOException {
        if (stream == null) return null;
        byte[] bytes = new byte[385]; // 96 Unicode code points, at most four bytes each
        int used = 0;
        while (used < bytes.length) {
            int count = stream.read(bytes, used, bytes.length - used);
            if (count < 0) break;
            if (count == 0) return null;
            used += count;
        }
        if (used == 0 || used == bytes.length) return null;
        // CharsetDecoder rejects malformed input rather than displaying replacement characters.
        String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes, 0, used)).toString();
        if (text.codePointCount(0, text.length()) > 96) return null;
        boolean visible = false;
        for (int i = 0; i < text.length();) {
            int cp = text.codePointAt(i), type = Character.getType(cp);
            if (Character.isISOControl(cp) || type == Character.LINE_SEPARATOR || type == Character.PARAGRAPH_SEPARATOR || type == Character.FORMAT) return null;
            if (!Character.isWhitespace(cp) && !Character.isSpaceChar(cp)) visible = true;
            i += Character.charCount(cp);
        }
        return visible ? text : null;
    }
}
