package com.winlator.legacy;

import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.zip.*;

/** Exercise the APK installer against the actual signed APK without executing the game. */
public final class InstallerCheck {
    public static void main(String[] args) throws Exception {
        Path privateFiles = Files.createDirectory(Paths.get(args[1]));
        try (ZipFile apk = new ZipFile(args[0])) {
            PlayerFiles.Assets assets = name -> apk.getInputStream(apk.getEntry("assets/" + name));
            // Simulate the app being interrupted after opening the staging directory.
            Path partial = Files.createDirectory(privateFiles.resolve("player.installing"));
            Files.write(partial.resolve("incomplete"), new byte[]{1});
            Path game = PlayerFiles.install(privateFiles.toFile(), assets, msg -> {}).toPath().resolve(PlayerFiles.ROOT);
            String settings = new String(assets.open(PlayerFiles.PRESENTATION).readAllBytes(), java.nio.charset.StandardCharsets.UTF_8).trim();
            int count = 0;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(assets.open(PlayerFiles.ORIGINAL)))) {
                for (String line; (line = r.readLine()) != null;) {
                    PlayerFiles.Entry e = new PlayerFiles.Entry(line);
                    if (e.name.equals(PlayerFiles.SETTINGS)) e = new PlayerFiles.Entry(settings);
                    MessageDigest md = MessageDigest.getInstance("SHA-256");
                    try (InputStream in = Files.newInputStream(game.resolve(e.name))) {
                        byte[] buf = new byte[131072];
                        for (int n; (n = in.read(buf)) != -1;) md.update(buf, 0, n);
                    }
                    if (!e.digest.equals(PlayerFiles.hex(md.digest()))) throw new AssertionError(e.name);
                    count++;
                }
            }
            // No extra game files or second install of the payload on subsequent launches.
            try (java.util.stream.Stream<Path> tree = Files.walk(game)) {
                if (count != 41 || tree.filter(Files::isRegularFile).count() != count) throw new AssertionError("Wrong player set");
            }
            PlayerFiles.install(privateFiles.toFile(), name -> {
                if (!name.endsWith(".tsv")) throw new AssertionError("Installer attempted to unpack a second time");
                return assets.open(name);
            }, msg -> {});
            System.out.println("::notice title=Game payload installed from signed APK::Read back 41/41 files: 40 exact original files plus verified settings override. Second launch reused the player; no game execution in this test.");
        }
    }
}
