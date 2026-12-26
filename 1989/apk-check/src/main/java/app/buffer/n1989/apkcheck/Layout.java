package app.buffer.n1989.apkcheck;

import java.io.File;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.Arrays;
import java.util.Enumeration;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** APK directory names only. Never open an asset, native library, DEX file or archive member here. */
final class Layout {
    private static final Pattern HINT = Pattern.compile("(?:^|/)(?:mods?|modding|overlays?|mod[-_.]?(?:api|sdk|manifest|guide|readme))(?:/|\\.|$)|\\.(?:roto|modmanifest)$", Pattern.CASE_INSENSITIVE);
    private static final Set<String> KNOWN_ABIS = new HashSet<>(Arrays.asList("arm64-v8a", "armeabi-v7a", "armeabi", "x86", "x86_64", "riscv64"));
    final TreeSet<String> abis = new TreeSet<>();
    int entries, assets, hints, roto;
    boolean unity, il2cpp, hasManifest;

    // ZipFile and the platform parser can allocate from the directory before entries() is called.
    // Check the ordinary single-disk APK limits first. Fail closed on ZIP64/unsupported layouts.
    private static int directory(File f) throws IOException {
        try (RandomAccessFile in = new RandomAccessFile(f, "r")) {
            long size = in.length(); int tail = (int)Math.min(size, 22 + 65535);
            byte[] bytes = new byte[tail]; in.seek(size-tail); in.readFully(bytes);
            ByteBuffer b = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN);
            for (int i=tail-22; i>=0; i--) {
                if (b.getInt(i) != 0x06054b50 || i+22+Short.toUnsignedInt(b.getShort(i+20)) != tail) continue;
                int count = Short.toUnsignedInt(b.getShort(i+10));
                long len = Integer.toUnsignedLong(b.getInt(i+12)), start = Integer.toUnsignedLong(b.getInt(i+16));
                if (b.getInt(i+4) != 0 || Short.toUnsignedInt(b.getShort(i+8)) != count || count>20000 ||
                        len>8L*1024*1024 || len<46L*count || start+len != size-tail+i) break;
                return count;
            }
        }
        throw new IOException("Unsupported or incomplete ZIP directory");
    }
    static Layout inspect(File f) throws IOException {
        int count = directory(f); Layout out = new Layout(); boolean resources = false;
        try (ZipFile z = new ZipFile(f)) {
            if (z.size() != count) throw new IOException("Directory count mismatch");
            Enumeration<? extends ZipEntry> items = z.entries();
            while (items.hasMoreElements()) {
                ZipEntry e = items.nextElement(); String n = e.getName(); out.entries++;
                if (n.length()>2048 || out.entries>count) throw new IOException("Directory limit exceeded");
                if (n.equals("AndroidManifest.xml")) {
                    if (out.hasManifest || e.getSize()<1 || e.getSize()>3L*1024*1024) throw new IOException("Manifest limit");
                    out.hasManifest = true;
                }
                if (n.equals("resources.arsc")) {
                    if (resources || e.getSize()<0 || e.getSize()>48L*1024*1024) throw new IOException("Resource table limit");
                    resources = true;
                }
                if (e.isDirectory()) continue;
                if (n.startsWith("assets/")) {
                    out.assets++;
                    if (HINT.matcher(n).find()) out.hints++;
                    if (n.toLowerCase(Locale.ROOT).endsWith(".roto")) out.roto++;
                    if (n.startsWith("assets/bin/Data/")) out.unity = true;
                } else if (n.startsWith("lib/")) {
                    String[] parts = n.split("/", 4);
                    if (parts.length == 3 && KNOWN_ABIS.contains(parts[1])) {
                        out.abis.add(parts[1]);
                        if (parts[2].equals("libunity.so")) out.unity = true;
                        if (parts[2].equals("libil2cpp.so")) out.il2cpp = true;
                    }
                }
            }
            if (out.entries != count) throw new IOException("Incomplete directory");
        }
        return out;
    }
}
