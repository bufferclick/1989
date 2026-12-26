package com.winlator.legacy;

import android.content.Context;
import android.content.Intent;
import android.content.res.AssetManager;
import android.util.Log;

import com.winlator.XServerDisplayActivity;
import com.winlator.container.Container;
import com.winlator.container.ContainerManager;
import com.winlator.container.Shortcut;
import com.winlator.core.DefaultVersion;
import com.winlator.core.TarCompressorUtils;
import com.winlator.core.WineInfo;
import com.winlator.inputcontrols.InputControlsManager;
import com.winlator.xenvironment.RootFS;
import com.winlator.xenvironment.RootFSInstaller;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.concurrent.TimeUnit;

/** First run is offline and uses only this package's files. Never edits stock Winlator. */
final class GameSetup {
    static final String[] PRESETS = {"Balanced 60", "Cooler 30", "Clearer 60", "Test 120"};
    private static final int CONTAINER = 1;
    private static final int PAD = 56;

    static synchronized Intent prepare(Context c, int preset, PlayerFiles.Status progress) throws IOException, InterruptedException {
        File files = c.getFilesDir();
        if (!Files.isSameFile(files.toPath(), new File("/data/data/" + c.getPackageName(), "files").toPath()))
            throw new IOException("This runtime needs the phone's primary Android profile.");
        RootFS root = RootFS.find(c);
        progress.show("Preparing Windows runtime…");
        installRuntime(c, root);
        // Check Android can actually start the bundled interpreter, not just unpack it.
        checkTranslator(c, root);
        File drive = PlayerFiles.install(files, name -> c.getAssets().open(name, AssetManager.ACCESS_STREAMING), progress);
        progress.show("Preparing the game’s Windows profile…");
        Container container = prepareContainer(c, root, drive);
        if (new InputControlsManager(c).getProfile(PAD) == null) throw new IOException("Touch profile was not installed");
        String shortcut = "A56 - " + PRESETS[preset] + ".desktop";
        Path folder = Files.createDirectories(new File(files, "shortcuts").toPath());
        File file = folder.resolve(shortcut).toFile();
        try (InputStream src = c.getAssets().open("legacy/shortcuts/" + shortcut)) {
            Files.copy(src, file.toPath(), StandardCopyOption.REPLACE_EXISTING);
        }
        Shortcut sc = new Shortcut(container, file);
        if (!("D:\\" + PlayerFiles.ROOT + "\\Granny Legacy.exe").equals(sc.path)
                || !String.valueOf(PAD).equals(sc.getExtra("controlsProfile")))
            throw new IOException("Game shortcut did not resolve to the release executable");
        Log.i("LegacySetup", "Verified player and prefix; starting Windows executable with " + PRESETS[preset]);
        return new Intent(c, XServerDisplayActivity.class).putExtra("container_id", CONTAINER)
                .putExtra("shortcut_path", file.getPath());
    }

    private static void installRuntime(Context c, RootFS root) throws IOException {
        File dest = root.getRootDir();
        if (dest.exists()) {
            if (!root.isValid() || root.getVersion() != RootFSInstaller.LATEST_VERSION)
                throw new IOException("Unrecognized installed runtime; existing saves were not changed.");
            return;
        }
        Path stage = new File(c.getFilesDir(), "runtime.installing").toPath();
        PlayerFiles.discardStaging(stage);
        Files.createDirectory(stage);
        try {
            for (String asset : new String[]{RootFSInstaller.FILENAME, "box64/box64-" + DefaultVersion.BOX64 + ".tzst"}) {
                if (!TarCompressorUtils.extract(TarCompressorUtils.Type.ZSTD, c, asset, stage.toFile()))
                    throw new IOException("Could not install the Windows runtime. Check free internal storage.");
            }
            for (String path : new String[]{"lib/ld-linux-aarch64.so.1", "usr/local/bin/box64", "opt/wine/bin/wine"})
                if (!Files.isExecutable(stage.resolve(path))) throw new IOException("Runtime missing " + path);
            Path version = stage.resolve(dest.toPath().relativize(root.getRFSVersionFile().toPath()));
            Files.createDirectories(version.getParent());
            Files.write(version, String.valueOf(RootFSInstaller.LATEST_VERSION).getBytes(StandardCharsets.US_ASCII));
            Files.move(stage, dest.toPath(), StandardCopyOption.ATOMIC_MOVE);
        } finally { PlayerFiles.discardStaging(stage); }
    }

    private static void checkTranslator(Context c, RootFS root) throws IOException, InterruptedException {
        File bin = new File(root.getRootDir(), "usr/local/bin/box64");
        ProcessBuilder test = new ProcessBuilder(bin.getPath(), "--version").directory(root.getRootDir());
        test.environment().put("LD_LIBRARY_PATH", root.getLibDir().getPath());
        test.environment().put("HOME", c.getFilesDir().getPath());
        File log = new File(c.getCacheDir(), "runtime-check.log");
        Process proc = test.redirectErrorStream(true).redirectOutput(log).start();
        try {
            if (!proc.waitFor(12, TimeUnit.SECONDS) || proc.exitValue() != 0)
                throw new IOException("The phone could not run the bundled Box64 translator.");
        } finally { proc.destroy(); }
    }

    private static Container prepareContainer(Context c, RootFS root, File drive) throws IOException {
        ContainerManager mgr = new ContainerManager(c);
        File home = new File(root.getRootDir(), "home"), dest = new File(home, RootFS.USER + "-" + CONTAINER);
        if (!dest.exists()) {
            Path stage = new File(home, ".prefix.installing").toPath();
            PlayerFiles.discardStaging(stage);
            Files.createDirectory(stage);
            try {
                Container newContainer = new Container(CONTAINER);
                newContainer.setRootDir(stage.toFile());
                newContainer.setName("Granny Legacy");
                newContainer.setDrives("D:" + drive.getAbsolutePath());
                newContainer.setScreenSize("960x540");
                if (!mgr.extractContainerPatternFile(WineInfo.MAIN_WINE_INFO.identifier(), stage.toFile()))
                    throw new IOException("Wine profile setup failed. Check free internal storage.");
                newContainer.saveData();
                for (String p : new String[]{".container", ".wine/system.reg", ".wine/user.reg", ".wine/drive_c/windows/system32/ntdll.dll", ".wine/drive_c/windows/system32/kernel32.dll"})
                    if (Files.size(stage.resolve(p)) == 0) throw new IOException("Incomplete Windows profile: " + p);
                Files.move(stage, dest.toPath(), StandardCopyOption.ATOMIC_MOVE);
            } finally { PlayerFiles.discardStaging(stage); }
            mgr = new ContainerManager(c);
        }
        Container container = mgr.getContainerById(CONTAINER);
        if (container == null || !("D:"+drive.getAbsolutePath()).equals(container.getDrives()))
            throw new IOException("Cannot open the existing save profile. Nothing was reset.");
        return container;
    }

    private GameSetup() {}
}
