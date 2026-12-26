"""Read only public APK identity, manifest and package-layout facts. No extraction or patching."""
import hashlib
import re
import subprocess
import zipfile

MANAGER = 'app.buffer.n1989'
GAME_PAGE = 'https://gamejolt.com/games/grannylegacy/1011593'
OFFICIAL_FILE = 'granny-legacy-v1.3.3.apk'
LISTED_BYTES = 301250979


def sha256(file):
    h = hashlib.sha256()
    with file.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def inspect(aapt, signer, file):
    def read(*command):
        return subprocess.check_output(command, text=True, errors='replace', timeout=150)
    certs = read(signer, 'verify', '--print-certs', file)
    fingerprints = re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([\da-fA-F]{64})$', certs, re.M)
    if not fingerprints:
        raise ValueError('No verified signer certificate')
    badging = read(aapt, 'dump', 'badging', file)
    fields = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']*)'", badging, re.M)
    if not fields or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+', fields[1]):
        raise ValueError('No valid Android package record')
    def value(pattern):
        match = re.search(pattern, badging, re.M)
        return match[1] if match else None
    manifest = read(aapt, 'dump', 'xmltree', file, 'AndroidManifest.xml')
    with zipfile.ZipFile(file) as z:
        names = z.namelist()
    libs = [n.split('/') for n in names if re.fullmatch(r'lib/[A-Za-z0-9_-]+/[^/]+\.so', n)]
    return dict(package=fields[1], versionCode=int(fields[2]), versionName=fields[3],
                bytes=file.stat().st_size, sha256=sha256(file), signerSha256=fingerprints,
                label=(value(r"^application-label:'(.*)'$") or "").replace("\\'", "'"), minSdk=value(r"^sdkVersion:'(\d+)'"),
                targetSdk=value(r"^targetSdkVersion:'(\d+)'"), launcher=value(r"^launchable-activity: name='([^']+)'"),
                packagedAbis=sorted({r[1] for r in libs}), unityLibrary=any(r[2]=='libunity.so' for r in libs),
                il2cppLibrary=any(r[2]=='libil2cpp.so' for r in libs),
                rotoMetadataNamePresent='"app.buffer.n1989.ROTO_API"' in manifest,
                menuSubtitleMetadataNamePresent='"app.buffer.n1989.MENU_SUBTITLE"' in manifest)
