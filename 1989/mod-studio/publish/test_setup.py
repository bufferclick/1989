"""Exercise the owner setup with inert dummy bytes and no network, credentials, keystore access or key generation."""
import base64,contextlib,importlib.util,io,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('setup_player',Path(__file__).with_name('setup-player-key.py'));setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)

class SetupTests(unittest.TestCase):
    def test_release_signing_has_no_fallback(self):
        # Run the actual shell entrypoints without a real key, SDK or keystore.
        root=Path(__file__).resolve().parents[3]
        ci=root/'1989/mod-studio/ci'
        with tempfile.TemporaryDirectory() as td:
            (Path(td)/'studio').mkdir()
            env={'PATH':os.defpath,'RUNNER_TEMP':td,'ANDROID_HOME':td}
            for script,args,extra,reason in [
                ('sign-player.sh',[],{},'Stable player signing identity missing'),
                ('sign-player.sh',[],{'PLAYER_STABLE':'false'},'Stable player signing identity missing'),
                ('sign-player.sh',['--device-test-only'],{'PLAYER_SIGNING':'inert test value'},'Invalid test signing mode'),
                ('sign-player.sh',['--preview-only'],{},'Invalid test signing mode'),
                ('build.sh',['--preview-only'],{},'Unknown player build mode'),
            ]:
                with self.subTest(script=script,args=args,reason=reason):
                    result=subprocess.run(['bash',ci/script,*args],cwd=root,env=env|extra,capture_output=True,text=True)
                    self.assertNotEqual(result.returncode,0);self.assertIn(reason,result.stderr)
                    self.assertEqual(list((Path(td)/'studio').iterdir()),[])

    def test_safety_and_handoff(self):
        for state in ('listed','existing-file','new','restore'):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as c:
                path=Path(folder)/'my.p12';calls=[];pw='fixture password only';dummy=b'not-a-real-key'
                if state in ('restore','existing-file'):path.write_bytes(dummy)
                def read(args,**kw):
                    if args[:2]==['gh','api']:
                        self.assertIn('--paginate',args);return 'ANDROID_PLAYER_SIGNING\n' if state=='listed' else 'UNRELATED_NAME\n'
                    self.assertIn('-list',args);return 'Entry type: PrivateKeyEntry'
                def run(args,**kw):
                    self.assertNotIn(pw,args);calls.append(args[:2])
                    if args[0]=='keytool':self.assertFalse(path.exists());path.write_bytes(dummy)
                    else:
                        self.assertEqual(args,['gh','secret','set','ANDROID_PLAYER_SIGNING','--repo','bufferclick/1989'])
                        secret=json.loads(kw['input']);self.assertEqual(secret['alias'],'player');self.assertEqual(secret['password'],pw);self.assertEqual(base64.b64decode(secret['store']),dummy)
                c.enter_context(patch.object(sys,'argv',['setup',str(path)]+(['--existing'] if state=='restore' else [])));c.enter_context(patch.object(sys.stdin,'isatty',return_value=True));c.enter_context(patch.object(setup.shutil,'which',return_value='/installed'));c.enter_context(patch.object(setup.getpass,'getpass',return_value=pw));c.enter_context(patch.object(subprocess,'check_output',side_effect=read));c.enter_context(patch.object(subprocess,'run',side_effect=run));c.enter_context(patch.object(setup.os,'umask',return_value=0o077));c.enter_context(contextlib.redirect_stdout(io.StringIO()))
                if state in ('listed','existing-file'):
                    with self.assertRaises(SystemExit):setup.main()
                    self.assertEqual(calls,[])
                else:
                    setup.main();self.assertEqual(calls,([['keytool','-genkeypair']] if state=='new' else [])+[['gh','secret']])

if __name__=='__main__':unittest.main()
