package com.winlator.legacy;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;
import java.util.zip.*;

/** Android and host tests use the same streaming, private, atomic installer. */
public final class PlayerFiles {
    public interface Assets { InputStream open(String name) throws IOException; }
    public interface Status { void show(String message); }
    public static final String ROOT = "granny-legacy-rust-v1.0.3";
    public static final String SETTINGS = "Granny Legacy_Data/globalgamemanagers";
    static final String ORIGINAL = "legacy/original.tsv", PRESENTATION = "legacy/presentation.tsv";
    private static final String STAMP = "installed.sha256";
    private static final int BUFFER = 128 * 1024;

    private static MessageDigest sha() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException e) { throw new AssertionError(e); }
    }

    static String hex(byte[] digest) {
        char[] result = new char[digest.length * 2];
        final String digits = "0123456789abcdef";
        for (int i = 0; i < digest.length; i++) {
            result[2*i] = digits.charAt((digest[i] & 255) >>> 4);
            result[2*i+1] = digits.charAt(digest[i] & 15);
        }
        return new String(result);
    }

    private static String readIndex(Assets assets, String name) throws IOException {
        try (InputStream src = assets.open(name); ByteArrayOutputStream dst = new ByteArrayOutputStream()) {
            byte[] buf = new byte[4096];
            for (int n; (n = src.read(buf)) != -1;) {
                if (dst.size() + n > 65536) throw new IOException("Invalid installer index");
                dst.write(buf, 0, n);
            }
            return dst.toString("UTF-8");
        }
    }

    static final class Entry {
        final String digest, name;
        final long size;
        Entry(String line) throws IOException {
            String[] parts = line.split("\t", -1);
            if (parts.length != 3 || !parts[0].matches("[0-9a-f]{64}") || !parts[1].matches("[0-9]{1,12}"))
                throw new IOException("Invalid installer entry");
            digest = parts[0]; size = Long.parseLong(parts[1]); name = parts[2];
            if (name.contains("\\") || name.contains(":")) throw new IOException("Invalid game path");
            for (String p : name.split("/", -1))
                if (p.isEmpty() || p.equals(".") || p.equals("..")) throw new IOException("Invalid game path");
        }
    }

    private static Map<String, Entry> index(String text) throws IOException {
        Map<String, Entry> entries = new LinkedHashMap<>();
        for (String line : text.split("\n")) {
            Entry row = new Entry(line);
            if (entries.put(row.name, row) != null) throw new IOException("Duplicate game path");
        }
        return entries;
    }

    // Never follows a directory symlink. Used only for *unpublished* staging trees.
    static void discardStaging(Path path) throws IOException {
        if (!Files.exists(path, LinkOption.NOFOLLOW_LINKS)) return;
        Files.walkFileTree(path, new SimpleFileVisitor<Path>() {
            @Override public FileVisitResult visitFile(Path file, BasicFileAttributes a) throws IOException {
                Files.delete(file); return FileVisitResult.CONTINUE;
            }
            @Override public FileVisitResult postVisitDirectory(Path dir, IOException e) throws IOException {
                if (e != null) throw e;
                Files.delete(dir); return FileVisitResult.CONTINUE;
            }
        });
    }

    private static void copyVerified(InputStream in, Path out, Entry entry, byte[] buf,
                                     long done, long total, Status status) throws IOException {
        Files.createDirectories(out.getParent());
        MessageDigest md = sha();
        long count = 0;
        int percent = (int)(done * 100 / total);
        try (OutputStream dst = Files.newOutputStream(out)) {
            for (int n; (n = in.read(buf)) != -1;) {
                count += n;
                if (count > entry.size) throw new IOException("Oversized game file: " + entry.name);
                md.update(buf, 0, n);
                dst.write(buf, 0, n);
                int next = (int)((done + count) * 100 / total);
                if (next > percent) { percent = next; status.show("Verifying game files · " + percent + "%"); }
            }
        }
        if (count != entry.size || !hex(md.digest()).equals(entry.digest))
            throw new IOException("Game file did not match the installer: " + entry.name);
    }

    /** Returns the D: drive root, not the Wine prefix or a shared Downloads folder. */
    public static File install(File files, Assets assets, Status status) throws IOException {
        String orig = readIndex(assets, ORIGINAL), override = readIndex(assets, PRESENTATION);
        Map<String, Entry> expected = index(orig), presentation = index(override);
        if (expected.size() != 41 || !expected.containsKey("Granny Legacy.exe") || !expected.containsKey(SETTINGS)
                || presentation.size() != 1 || !presentation.containsKey(SETTINGS))
            throw new IOException("Wrong game payload");
        Entry settings = presentation.get(SETTINGS);
        String stamp = hex(sha().digest((orig + "\n" + override).getBytes(StandardCharsets.UTF_8)));
        Path dest = files.toPath().resolve("player-v103"), stage = files.toPath().resolve("player.installing");
        if (Files.exists(dest)) {
            if (!stamp.equals(new String(Files.readAllBytes(dest.resolve(STAMP)), StandardCharsets.US_ASCII)))
                throw new IOException("Installed game version differs. Existing files and saves were not changed.");
            for (Entry row : expected.values()) {
                Path p = dest.resolve(ROOT).resolve(row.name);
                if (!Files.isRegularFile(p) || Files.size(p) != (row.name.equals(SETTINGS) ? settings.size : row.size))
                    throw new IOException("Installed file missing or incomplete: " + row.name);
            }
            return dest.toFile();
        }
        discardStaging(stage);
        long total = 0;
        for (Entry row : expected.values()) total += row.size;
        if (files.getUsableSpace() < total + (128L << 20))
            throw new IOException("Not enough internal storage to unpack the game. Free up space and try again.");
        Path game = Files.createDirectories(stage.resolve(ROOT));
        byte[] buf = new byte[BUFFER];
        Set<String> seen = new HashSet<>();
        try {
            long done = 0;
            try (ZipInputStream zip = new ZipInputStream(new BufferedInputStream(assets.open("legacy/player.zip"), BUFFER))) {
                for (ZipEntry z; (z = zip.getNextEntry()) != null;) {
                    if (z.isDirectory()) continue;  // never materialize directory names from the ZIP
                    if (!z.getName().startsWith(ROOT + "/")) throw new IOException("Unexpected game ZIP layout");
                    String name = z.getName().substring(ROOT.length()+1);
                    Entry row = expected.get(name);
                    if (row == null || !seen.add(name)) throw new IOException("Unexpected or duplicate game file");
                    copyVerified(zip, game.resolve(name), row, buf, done, total, status);
                    done += row.size;
                }
            }
            if (seen.size() != expected.size()) throw new IOException("Incomplete game ZIP");
            try (InputStream in = assets.open("legacy/presentation.bin")) {
                copyVerified(in, game.resolve(SETTINGS), settings, buf, 0, Math.max(1, settings.size), ignored -> {});
            }
            Files.write(stage.resolve(STAMP), stamp.getBytes(StandardCharsets.US_ASCII));
            Files.move(stage, dest, StandardCopyOption.ATOMIC_MOVE);
        } finally {
            discardStaging(stage);
        }
        return dest.toFile();
    }

    private PlayerFiles() {}
}
