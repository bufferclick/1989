"""Apply our small integration to a clean pinned Winlator app checkout."""

import json
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
from relocate import NEW, OLD, PACKAGE, relocate

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ANDROID = "{http://schemas.android.com/apk/res/android}"


def replace(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f"Unexpected upstream layout: {path.name}: {old}")
    path.write_text(text.replace(old, new))


def configure(upstream):
    app = upstream / "app"
    main = app / "src/main"
    assets = main / "assets"
    java = main / "java/com/winlator"
    # AGP otherwise tries to deflate already compressed rootfs/driver archives
    # concurrently with a default 512 MB heap. Keep them seekable and bound workers.
    with (upstream / "gradle.properties").open("a") as props:
        props.write(
            "\norg.gradle.jvmargs=-Xmx3072m -XX:MaxMetaspaceSize=768m -Dfile.encoding=UTF-8\norg.gradle.workers.max=2\n"
        )
    replace(
        app / "build.gradle",
        "    lintOptions {",
        "    aaptOptions { noCompress 'tzst' }\n\n    lintOptions {",
    )
    # Namespace is kept for R, Java and JNI. Framework identity is separate.
    replace(
        app / "build.gradle",
        "applicationId 'com.winlator'",
        f"applicationId '{PACKAGE}'\n        ndk {{ abiFilters 'arm64-v8a' }}",
    )
    replace(app / "build.gradle", 'versionName "11.3"', 'versionName "1.0.3-a56.1"')
    replace(
        app / "build.gradle",
        "    buildTypes {",
        "    packagingOptions { jniLibs { useLegacyPackaging true } }\n\n    buildTypes {",
    )
    for path in (
        java / "core/AppUtils.java",
        main / "cpp/winlator/include/winlator.h",
        main / "cpp/gladiorenderer/include/gladio.h",
        main / "cpp/vortekrenderer/include/vortek.h",
    ):
        replace(path, OLD, NEW)
    replace(
        java / "core/FileUtils.java",
        '"com.winlator.FileProvider"',
        'activity.getPackageName()+".FileProvider"',
    )
    replace(
        java / "container/ContainerManager.java",
        "private boolean extractContainerPatternFile",
        "public boolean extractContainerPatternFile",
    )
    # A launch failure used to disappear inside ProcessHelper.exec(), leaving the
    # startup spinner running. Report the failure and return to the launcher.
    replace(
        java / "core/ProcessHelper.java",
        "catch (Exception e) {}\n        return pid;",
        """catch (Exception e) {
            android.util.Log.e("LegacyGuest", "Could not start guest process", e);
            if (terminationCallback != null) terminationCallback.call(-1);
        }
        return pid;""",
    )
    replace(
        java / "XServerDisplayActivity.java",
        "setTerminationCallback((status) -> exit());",
        """setTerminationCallback((status) -> runOnUiThread(() -> {
            if (status != 0) getSharedPreferences("game", MODE_PRIVATE).edit()
                .putString("lastExit", "The Windows compatibility session stopped (status " + status + ").").commit();
            exit();
        }));""",
    )
    # Menu mode uses absolute taps and no transparent hit targets. House mode
    # switches back to relative mouselook and the game's PC key bindings.
    replace(
        java / "XServerDisplayActivity.java",
        "if (profile != null) showInputControls(profile);",
        """if (profile != null && profile.id == 56) {
                    hideInputControls();
                    touchpadView.setMoveCursorToTouchpoint(true);
                    com.winlator.legacy.PadToggle.attach(this, rootView, enabled -> {
                        if (enabled) showInputControls(profile); else hideInputControls();
                        touchpadView.setMoveCursorToTouchpoint(!enabled);
                    });
                } else if (profile != null) showInputControls(profile);""",
    )
    ET.register_namespace("android", ANDROID[1:-1])
    p = main / "AndroidManifest.xml"
    tree = ET.parse(p)
    r = tree.getroot()
    for perm in r.findall("uses-permission"):
        if perm.attrib[ANDROID + "name"].endswith(
            (".WRITE_EXTERNAL_STORAGE", ".READ_EXTERNAL_STORAGE")
        ):
            r.remove(perm)
    application = r.find("application")
    application.set(
        ANDROID + "allowBackup", "false"
    )  # do not back up a multi-GB runtime
    activity = next(
        a
        for a in application.findall("activity")
        if a.get(ANDROID + "name") == "com.winlator.MainActivity"
    )
    activity.set(ANDROID + "exported", "false")
    launcher = ET.SubElement(
        application,
        "activity",
        {
            ANDROID + "name": "com.winlator.legacy.GameActivity",
            ANDROID + "exported": "true",
            ANDROID + "launchMode": "singleTop",
            ANDROID + "theme": "@android:style/Theme.Material.NoActionBar",
            ANDROID + "configChanges": activity.get(ANDROID + "configChanges"),
        },
    )
    flt = activity.find("intent-filter")
    activity.remove(flt)
    launcher.append(flt)
    application.find("provider").set(ANDROID + "authorities", PACKAGE + ".FileProvider")
    tree.write(p, encoding="utf-8", xml_declaration=True)
    res = main / "res"
    for strings in res.glob("values*/strings.xml"):
        replace(
            strings,
            '<string name="app_name">Winlator</string>',
            '<string name="app_name">Granny Legacy</string>',
        )
    for d in res.glob("mipmap-*dpi"):
        art = REPO / "app/src/main/res" / d.name / "ic_launcher.png"
        if not art.exists():
            continue
        for icon in ["ic_launcher.png", "ic_launcher_round.png"]:
            shutil.copyfile(art, d / icon)
        with (
            Image.open(REPO / "pc-builder/startup/GrannyForeground.png") as fg,
            Image.open(d / "ic_launcher_foreground.png") as prev,
        ):
            fg.resize(prev.size, Image.Resampling.LANCZOS).save(
                d / "ic_launcher_foreground.png"
            )
    for p in res.glob("mipmap-anydpi-v26/ic_launcher*.xml"):
        p.write_text(
            '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android"><background android:drawable="@android:color/black"/><foreground android:drawable="@mipmap/ic_launcher_foreground"/></adaptive-icon>\n'
        )
    shutil.copytree(HERE / "java", main / "java", dirs_exist_ok=True)
    prof = HERE / "granny.icp"
    profile_id = json.loads(prof.read_text())["id"]
    shutil.copyfile(prof, assets / f"inputcontrols/profiles/controls-{profile_id}.icp")
    shortcuts = assets / "legacy/shortcuts"
    shortcuts.mkdir(parents=True)
    for p in (HERE.parent / "a56/shortcuts").glob("*.desktop"):
        (shortcuts / p.name).write_text(
            p.read_text().rstrip() + f"\ncontrolsProfile={profile_id}\n"
        )
    shutil.copyfile(upstream / "LICENSE", assets / "legacy/Winlator-LICENSE.txt")
    shutil.copyfile(upstream / "README.md", assets / "legacy/Winlator-Credits.txt")
    relocate(assets)


if __name__ == "__main__":
    configure(Path(sys.argv[1]))
