import unittest
from older_evidence import check,GAME


class OlderSigning(unittest.TestCase):
    def test_an_x86_sign_is_not_an_install_or_a_new_source(self):
        source='1'*40
        row=dict(api=26,source=source,run=3,edition='26.22',sourcePicker=True,modSource='Files',mods=['Performance Stats','Fast Intro'],twoModVerifiedInstaller=True,freeBeforeSign=1200000000,player='2'*64,ramKiB=1450000,verifiedHeapBytes=384*1024**2,heldJavaBytes=288*1024**2,unreservedHeapBytes=96*1024**2,abis=['x86'],installSkipped='No ARM game ABI on this AVD')
        check(row,26,source,3,'26.22')
        for change in (dict(api=30,sourcePicker=False),dict(abis=['arm64-v8a']),dict(source='3'*40),dict(ramKiB=4000000),dict(heldJavaBytes=0),dict(unreservedHeapBytes=128*1024**2),dict(freeBeforeSign=2_000_000_000),dict(twoModVerifiedInstaller=False),dict(install={})):
            with self.subTest(change=change),self.assertRaises((ValueError,KeyError)):check(row|change,change.get('api',26),source,3,'26.22')
        first=dict(package=GAME,firstInstallTime='t',apk='3'*64,signer='4'*64,config=['meter=true','introMode=true','saturation=1.0']);last=first|dict(apk='5'*64,config=first['config'][:2]+['saturation=2.0'])
        arm=row|dict(abis=['x86_64','arm64-v8a'],api=30,sourcePicker=False,modSource='catalogue',install=first,update=last);del arm['installSkipped'];check(arm,30,source,3,'26.22')
        for change in (dict(signer='6'*64),dict(firstInstallTime='new install'),dict(apk=first['apk']),dict(config=first['config'])):
            with self.subTest(change=change),self.assertRaises(ValueError):check(arm|dict(update=last|change),30,source,3,'26.22')
