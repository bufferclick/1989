package com.buffer.grannylegacyrm;

import android.content.res.AssetFileDescriptor;
import android.content.res.AssetManager;
import android.webkit.WebResourceResponse;
import java.io.FilterInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/** Serve local media with Content-Length and byte ranges for WebView's media player. */
final class MenuAssets {
    private MenuAssets() {}

    static WebResourceResponse open(AssetManager assets, String path, String range) throws IOException {
        String mime = mime(path);
        if (!mime.startsWith("audio/") && !mime.startsWith("video/")) {
            return new WebResourceResponse(mime, null, assets.open(path));
        }
        long length;
        try (AssetFileDescriptor fd = assets.openFd(path)) { length = fd.getLength(); }
        long start = 0, end = length - 1;
        Map<String, String> headers = new HashMap<>();
        headers.put("Accept-Ranges", "bytes");
        boolean partial = range != null && range.matches("bytes=\\d+-\\d*");
        if (partial) {
            try {
                int dash = range.indexOf('-');
                start = Long.parseLong(range.substring(6, dash));
                if (dash + 1 < range.length()) end = Math.min(end, Long.parseLong(range.substring(dash + 1)));
            } catch (NumberFormatException badRange) { start = length; }
            if (start > end) {
                headers.put("Content-Range", "bytes */" + length);
                return new WebResourceResponse(mime, null, 416, "Invalid range", headers, null);
            }
            headers.put("Content-Range", "bytes " + start + "-" + end + "/" + length);
        }
        final long count = end - start + 1;
        headers.put("Content-Length", String.valueOf(count));
        InputStream in = assets.open(path, AssetManager.ACCESS_RANDOM);
        try {
            long skipped = 0;
            while (skipped < start) {
                long n = in.skip(start - skipped);
                if (n <= 0) throw new IOException("Unable to seek menu media");
                skipped += n;
            }
        } catch (IOException e) { in.close(); throw e; }
        InputStream slice = new FilterInputStream(in) {
            private long left = count;
            @Override public int read(byte[] buf, int off, int len) throws IOException {
                if (left <= 0) return -1;
                int n = super.read(buf, off, (int)Math.min(len, left));
                if (n > 0) left -= n;
                return n;
            }
            @Override public int read() throws IOException {
                if (left <= 0) return -1;
                int n = super.read();
                if (n >= 0) left--;
                return n;
            }
        };
        return new WebResourceResponse(mime, null, partial ? 206 : 200, partial ? "Partial Content" : "OK", headers, slice);
    }

    private static String mime(String path) {
        switch (path.substring(path.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT)) {
            case "html": return "text/html";
            case "js": return "application/javascript";
            case "css": return "text/css";
            case "json": return "application/json";
            case "jpg": return "image/jpeg";
            case "webp": return "image/webp";
            case "ttf": return "font/ttf";
            case "mp3": return "audio/mpeg";
            case "mp4": return "video/mp4";
            case "txt": return "text/plain";
            default: return "application/octet-stream";
        }
    }
}
