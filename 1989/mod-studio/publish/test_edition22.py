"""An issued 26.21 receipt cannot certify a live layout or v26.22 playback."""
import json, unittest
from pathlib import Path
from feature_evidence import observed, audition_comparison, all_six_appearance
from repair_upgrade import check_players
from retention_evidence import retention

ROOT=Path(__file__).resolve().parents[2]/'checks/results/mod-studio/v26.21'

class Edition22(unittest.TestCase):
    def test_boot_failure_observer_keeps_listener_but_not_arbitrary_logs(self):
        from read_game_frame import loading_events,handoff_state
        from types import SimpleNamespace
        from unittest.mock import Mock
        stages=['Loading panel attached to game','Title listener running','Loading caption cleared scene 1298','Native title located',
                'Focused title output 12 13 19','Fail open without Play signal']
        self.assertEqual(loading_events(['other output']+stages+['Focused title output 12 13 19 extra','Loading caption cleared touch debug','Loading caption cleared OTHER 5']),stages)
        r=SimpleNamespace(COPY='game',base=SimpleNamespace(foreground=lambda:'game'),shell=Mock(return_value='109'),adb=Mock())
        handoff_state(r,'108',installer=False,boot='stats');r.adb.assert_not_called()

    def test_feature_gates_do_not_relabel_public_proof(self):
        rows=json.loads((ROOT/'new-features.json').read_bytes())
        for kind in ('better-controls','song-files','menu-interaction','boot-check'):
            public=rows[kind]['observation'];observed(kind,public)
            with self.subTest(kind=kind),self.assertRaises((ValueError,KeyError)):
                observed(kind,public|dict(edition='26.22'))

    def test_text_only_boot_requires_both_recordings_and_both_first_plays(self):
        base=json.loads((ROOT/'new-features.json').read_bytes())['boot-check']['observation']
        paths=('skipped','without-stats');starts=dict.fromkeys(('signed','signedWithoutStats'),{'captionRevealed':True})
        plain=base|dict(edition='26.22',loadingPresentation='caption-only',captionOnlyFrames=dict.fromkeys(paths,3),
                        firstPlayAtReady=dict.fromkeys(paths,True),coldObservations=starts)
        observed('boot-check',plain)
        for change in [dict(captionOnlyFrames={'skipped':3}),dict(captionOnlyFrames=dict.fromkeys(paths,0)),
                       dict(coldObservations=starts|{'signed':{'activityPanel':True}}),dict(firstPlayAtReady=dict.fromkeys(paths,False)),
                       dict(loadingStrip=dict.fromkeys(paths,[8,72]))]:
            with self.subTest(change=change),self.assertRaises(ValueError):observed('boot-check',plain|change)
        # Historical receipts do not contain the independent caption deadline.
        with self.assertRaises(ValueError):observed('boot-check',plain|dict(edition='26.24'))
        hands={'reason':'deadline','visibleMs':4500,'beforeFirstTouch':True}
        current={k:v|dict(handsFree=hands) for k,v in starts.items()}
        observed('boot-check',plain|dict(edition='26.24',coldObservations=current))
        for broken in ({},hands|dict(reason='touch'),hands|dict(beforeFirstTouch=False),hands|dict(visibleMs=23000)):
            with self.subTest(broken=broken),self.assertRaises(ValueError):
                observed('boot-check',plain|dict(coldObservations=current|{'signedWithoutStats':{'captionRevealed':True,'handsFree':broken}}))
        # Still able to read an observation from before the source-only revert.
        old=base|dict(edition='26.22',coldObservations=dict.fromkeys(starts,{'activityPanel':True}),
                      firstPlayAtReady=dict.fromkeys(paths,True),loadingStrip=dict.fromkeys(paths,[8,72]))
        observed('boot-check',old)

    def test_apply_to_all_requires_both_readings_on_each_face(self):
        six={k:[155,65] for k in ('Move','Pause','Crouch','Interact','Drop','Use')}
        def check(values):all_six_appearance(dict(scale=155,opacity=65,appliedAppearance=values))
        check(six)
        for name in six:
            for wrong in (six|{name:[100,65]},six|{name:[155,100]},{k:v for k,v in six.items() if k!=name}):
                with self.subTest(name=name,wrong=wrong),self.assertRaises(ValueError):check(wrong)

    def test_silent_or_partly_mixed_output_is_not_a_working_original(self):
        quiet=dict(title=0,background=0)
        choice=dict(before=quiet,mixedWindows=0,longest=dict(title=0,background=19),stock=dict(peak=.08))
        original=dict(before=quiet,longest=quiet,audible=26,stock=dict(peak=.98,beforeTap=.03,atMs=2300),fromMs=1410,playing=dict(windows=20,longest=quiet))
        ab=dict(selected=choice,original=original,titleAroundPage=[39,42],stopStockPeak=.03,
                stop=dict(stock=dict(peak=.03),longest=quiet|dict(chase=0),tail=dict(windows=20,audible=0)))
        def check(**change):audition_comparison(dict(installedAndPendingLabels=True,auditions=ab|change))
        check()
        for change in (dict(original=original|dict(audible=0)),dict(original=original|dict(longest=quiet|dict(title=2))),
                       dict(original=original|dict(playing=dict(windows=18,longest=quiet))),dict(selected=choice|dict(mixedWindows=1)),
                       dict(titleAroundPage=[42,0]),dict(stopStockPeak=.96),dict(stop=ab['stop']|dict(tail=dict(windows=20,audible=1))),
                       dict(selected=choice|dict(longest=dict(title=2,background=19)))):
            with self.subTest(change=change),self.assertRaises(ValueError):check(**change)

    def test_budget_gate_requires_a_distinct_cold_process_after_the_correct_screen(self):
        from release import check_budget_proof
        previous=json.loads((ROOT/'benchmark.json').read_bytes());manager=json.loads((ROOT/'record.json').read_bytes())['manager']|dict(versionName='26.22')
        def check(row):check_budget_proof(row,manager,row['source'],row['run'])
        with self.assertRaises(ValueError):check(previous)
        starts={k:dict(fromScreen='prior-hud' if k=='B2' else 'installer-options',fromPid=i*2+1,coldPid=i*2+2) for i,k in enumerate(('A1','B1','B2','A2'))}
        starts['B2']['fromPid']=starts['B1']['coldPid']
        with self.assertRaisesRegex(ValueError,'producer receipt'):check(previous|dict(launches=starts))
        states={k:previous['conditions'][k]|dict(firstPlayOutput=dict(first=i*10+1,asked=i*10+2,afterReply=i*10+3)) for i,k in enumerate(starts)}
        current=previous|dict(launches=starts,conditions=states);check(current)
        for k,change in [('B1',dict(fromScreen='foreground')),('A2',dict(coldPid=starts['A2']['fromPid'])),('B2',dict(fromPid=99))]:
            with self.subTest(k=k),self.assertRaises(ValueError):check(current|dict(launches=starts|{k:starts[k]|change}))
        for receipt in (states['A1']['firstPlayOutput'],dict(first=20,asked=20,afterReply=21),dict(first=0,asked=1,afterReply=2),dict(first=True,asked=2,afterReply=3),None):
            with self.subTest(receipt=receipt),self.assertRaisesRegex(ValueError,'producer receipt'):
                check(current|dict(conditions=states|{'B2':states['B2']|dict(firstPlayOutput=receipt)}))

    def test_requires_actual_public_predecessor_and_retained_gles_choice(self):
        public=json.loads((ROOT/'record.json').read_bytes())['manager']
        candidate=public|dict(versionCode=26022,versionName='26.22',sha256='a'*64)
        check_players(public,candidate,public,'26.22')
        with self.assertRaises(AssertionError):check_players(public|dict(versionCode=26020),candidate,public,'26.22')
        src=json.loads((ROOT/'populated-save.json').read_bytes())
        row=src|dict(fromEdition='26.21',toEdition='26.22',oldPlayer=public['sha256'],devPlayer=candidate['sha256'],oldHostExportOnly=False,oldSavedRenderer='OpenGL ES 3',newSelectedRenderer='OpenGL ES 3')
        art=dict(name='populated-save-retention',expired=False,size_in_bytes=1024,digest='sha256:'+'c'*64,id=75)
        def read(value):return retention(lambda _:[dict(title='Populated 26.21 repair upgrade',annotation_level='notice',message=json.dumps(value))],76,art,src['source'],src['run'],public,candidate)
        self.assertEqual(read(row)['observation'],row)
        for change in [dict(oldHostExportOnly=True),dict(newSelectedRenderer='Auto'),dict(afterOwned=False),dict(fromEdition='26.20')]:
            with self.subTest(change=change),self.assertRaises(ValueError):read(row|change)
