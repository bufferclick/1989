import json,unittest
from pathlib import Path
from feature_evidence import checks_for,observed


class Edition21(unittest.TestCase):
    def test_new_gates_not_retroactive(self):
        self.assertEqual(set(checks_for('26.21'))-set(checks_for('26.20')),{'menu-interaction','song-files'})
        src=Path(__file__).resolve().parents[2]/'checks/results/mod-studio/v26.20/new-features.json'
        rows=json.loads(src.read_bytes());old=rows['native-catalogue']['observation'];observed('native-catalogue',old|dict(edition='26.21'))
        for kind,key in [('boot-check','renderedCaption'),('better-controls','presetFaces')]:
            row=rows[kind]['observation'];observed(kind,row)
            with self.assertRaises(ValueError):observed(kind,row|dict(edition='26.21'))
        with self.assertRaises(ValueError):observed('native-catalogue',old|dict(edition='26.21',editionFiles=[]))

    def test_song_gate_uses_downmix_and_audible_no_input_control(self):
        press={'rate':44100,'peak':.91,'beforeTap':.04,'atMs':1700,'rightChannelPeak':.98}
        c={k:dict(press) for k in ('Play','Mod Menu','Close')};c['noTap']={'peak':.06,'fixtureTitleWindows':43}
        r=dict(edition='26.21',clicks=c,clickChannel='stereo downmix',mediaLevel=[5,15],
            selected=dict(title='MP3 in .bin',background='FLAC',chase='AAC in M4A'),
            cancelAndBadKeptTitle=True,spiderClipRestored=True,allClicksMatched=True,
            audible=dict(customTitle=43,customBedroom=46,retainedTitle=40))
        observed('song-files',r)
        for change in [dict(clicks=c|{'Play':press|{'peak':.44}}),dict(clicks=c|{'noTap':{'peak':.04,'fixtureTitleWindows':0}}),dict(mediaLevel=[0,15])]:
            with self.assertRaises(ValueError):observed('song-files',r|change)

    def test_historical_archive_contract_and_new_reader(self):
        from retention_evidence import retention
        from release import build_outputs
        root=Path(__file__).resolve().parents[2]
        self.assertNotIn('populated-save-retention',build_outputs('26.20')[1]);self.assertEqual(build_outputs('26.21')[1]['populated-save-retention'],'build')
        s={'beforeOwned':True,'publicExportWithoutUnity':True,'oldHostUnchanged':True,'staleInstallerRejected':True,'oldHostExportOnly':True,'afterOwned':True,'coldPlayable':True,'resetKeptExport':True,'partialKeptOwnership':True,'source':'a'*40,'run':32,'oldPlayer':'1'*64,'devPlayer':'2'*64,'fromEdition':'26.20','toEdition':'26.21','matchingExportedEntries':38,'beforeBalance':937,'afterBalance':937,'partialBalance':852,'oldSavedRenderer':'Vulkan','newSelectedRenderer':'Auto','resetFrom':'OpenGL ES 3','resetTo':'Auto','gamePackage':'app.buffer.n1989.grannylegacy.modded','gameSigner':['3'*64],'oldGame':'4'*64,'newGame':'5'*64}
        def check(row):
            return retention(lambda _:[dict(title='Populated 26.20 repair upgrade',annotation_level='notice',message=json.dumps(row))],43,dict(name='populated-save-retention',expired=False,size_in_bytes=48,digest='sha256:'+'6'*64,id=44),s['source'],32,dict(sha256=s['oldPlayer'],versionName='26.20'),dict(sha256=s['devPlayer'],versionName='26.21',signerSha256=['7'*64]))
        self.assertEqual(check(s)['observation'],s)
        for change in [dict(coldPlayable=False),dict(toEdition='26.20'),dict(source='b'*40),dict(afterBalance=0),dict(newGame=s['oldGame'])]:
            with self.assertRaises(ValueError):check(s|change)
