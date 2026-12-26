"""Does Android allow the actual delivered 26.8 candidate to update the released 26.7 in place?

Disposable emulator only. Exercise the ordinary package installer, record its real decision and
what stayed installed. No game, keystore, uninstall, data edit, or change to the verifier.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from stock_info import inspect

APP = 'app.buffer.n1989'
OLD_SHA = 'a2f6765018dec353641996322712d4c9b7b497d424de66ab2573f9fdcde7c828'
RESULT = Path(__file__).resolve().parent / 'results/manager/v26.8'


def adb(*args):
    return subprocess.check_output(['adb', *args], text=True, timeout=70).strip()


def installed():
    info = adb('shell', 'dumpsys', 'package', APP)
    code = int(re.search(r'\bversionCode=(\d+)\b', info)[1])
    version = re.search(r'\bversionName=([^\s]+)', info)[1]
    paths = adb('shell', 'pm', 'path', APP).splitlines()
    assert len(paths) == 1 and paths[0].startswith('package:/data/app/') and paths[0].endswith('/base.apk')
    digest = adb('shell', 'sha256sum', paths[0].removeprefix('package:')).split()[0]
    return {'version': version, 'versionCode': code, 'sha256': digest}


def observe(inputs, out):
    assert adb('shell', 'getprop', 'ro.kernel.qemu') == '1' and adb('shell', 'getprop', 'ro.build.version.sdk') == '34'
    packages = set(adb('shell', 'pm', 'list', 'packages').splitlines())
    assert packages.isdisjoint('package:' + p for p in [APP, APP + '.updatecheck', 'com.OmegaMegaGigalIntel.GrannyLegacy'])
    tools = Path(os.environ['ANDROID_HOME']) / 'build-tools/35.0.0'
    manifest = json.loads((RESULT / 'latest.json').read_text())
    assert manifest['package'] == APP and manifest['version'] == '26.8' and manifest['channel'] == 'preview'
    identities = {}
    for v, code, digest in [('26.7', 26007, OLD_SHA), ('26.8', 26008, manifest['sha256'])]:
        apk = inputs / f'1989.{v}.apk'
        assert hashlib.sha256(apk.read_bytes()).hexdigest() == digest
        info = inspect(tools/'aapt', tools/'apksigner', apk)
        assert (info['package'], info['versionName'], info['versionCode']) == (APP, v, code)
        identities[v] = {k:info[k] for k in ('versionName','versionCode','bytes','sha256','signerSha256')}
    assert identities['26.7']['signerSha256'] != identities['26.8']['signerSha256']
    assert 'Success' in adb('install', str(inputs/'1989.26.7.apk'))
    before = installed()
    assert before == {'version': '26.7', 'versionCode': 26007, 'sha256': OLD_SHA}
    attempt = subprocess.run(['adb', 'install', '-r', str(inputs/'1989.26.8.apk')], capture_output=True, text=True, timeout=90)
    # Never count a network problem, stale version, missing file or other install failure as this result.
    msg = (attempt.stdout + '\n' + attempt.stderr).strip()
    assert attempt.returncode != 0 and 'INSTALL_FAILED_UPDATE_INCOMPATIBLE' in msg and 'signatures do not match' in msg.lower(), msg[-600:]
    after = installed()
    assert after == before
    result = {'api':34, 'package':APP, 'inputs':identities, 'before':before,
              'attempt':'Android package replacement; no uninstall', 'androidResult':'INSTALL_FAILED_UPDATE_INCOMPATIBLE',
              'signaturesDoNotMatch':True, 'after':after, 'gameInstalled':False}
    out.mkdir(parents=True, exist_ok=True)
    (out/'migration.json').write_text(json.dumps(result, indent=2)+'\n')
    print('::notice title=Official 26.7 migration observation::'+json.dumps(result,separators=(',',':')))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('inputs', type=Path); cli.add_argument('out', type=Path)
    args = cli.parse_args(); observe(args.inputs, args.out)
