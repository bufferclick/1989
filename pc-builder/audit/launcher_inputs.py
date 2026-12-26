"""Read only the Android package code and the reported default cursor's import settings.

Never print a project settings file, path from a user PC, signing details or an environment.
Run on the independently hash-checked original input ZIP; no game code execution.
"""

import hashlib
import re
import sys
import zipfile


def audit(path):
    with zipfile.ZipFile(path) as z:
        settings = z.read("ProjectSettings/ProjectSettings.asset").decode("utf-8-sig")
        code = re.findall(r"(?m)^  AndroidBundleVersionCode: (-?\d+)\r?$", settings)
        cursors = re.findall(
            r"(?m)^  defaultCursor: (\{fileID: -?\d+(?:, guid: [0-9a-f]{32}, type: \d+)?\})\r?$",
            settings,
        )
        meta = z.read("Assets/Texture2D/MousePointer2.png.meta")
        text = meta.decode("utf-8-sig")
        fields = re.findall(
            r"(?m)^\s*(guid|enableMipMap|isReadable|textureType|alphaIsTransparency|buildTarget|textureFormat|textureCompression|overridden): ([\w-]+)\r?$",
            text,
        )
        templates = [n for n in z.namelist() if n.endswith("/launcherTemplate.gradle")]
        print(
            f"::notice title=Launcher inputs::AndroidBundleVersionCode={code}; defaultCursor={cursors}; custom launcher templates={len(templates)}"
        )
        print(
            f"::notice title=Cursor import::before SHA-256={hashlib.sha256(meta).hexdigest()}; {fields}"
        )


if __name__ == "__main__":
    audit(sys.argv[1])
