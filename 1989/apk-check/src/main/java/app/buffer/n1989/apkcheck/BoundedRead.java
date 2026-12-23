package app.buffer.n1989.apkcheck;

import java.io.IOException;
import java.io.InputStream;
import java.io.InterruptedIOException;
import java.io.OutputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/** Stream user-selected bytes once. No decompression, file-type guessing or unbounded buffers. */
final class BoundedRead {
    interface Watch { void bytes(long count) throws IOException; }
    static final class Limit extends IOException {}
    static final class Fingerprint {
        final long bytes; final String sha;
        Fingerprint(long bytes, String sha) { this.bytes = bytes; this.sha = sha; }
    }
    static MessageDigest sha256() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException e) { throw new AssertionError(e); }
    }
    static String hex(byte[] bytes) {
        char[] digits = "0123456789abcdef".toCharArray(), result = new char[bytes.length * 2];
        for (int i = 0; i < bytes.length; i++) {
            result[2*i] = digits[(bytes[i] & 255) >>> 4]; result[2*i+1] = digits[bytes[i] & 15];
        }
        return new String(result);
    }
    static Fingerprint copy(InputStream input, OutputStream output, long limit, Watch watch) throws IOException {
        MessageDigest digest = sha256(); long count = 0; byte[] chunk = new byte[128 * 1024];
        while (true) {
            if (Thread.currentThread().isInterrupted()) throw new InterruptedIOException();
            int n = input.read(chunk); if (n == -1) break;
            if (n <= 0) throw new IOException("Document stopped responding");
            if (n > limit-count) throw new Limit();
            count += n; watch.bytes(count); digest.update(chunk, 0, n);
            if (output != null) output.write(chunk, 0, n);
        }
        return new Fingerprint(count, hex(digest.digest()));
    }
    private BoundedRead() {}
}
