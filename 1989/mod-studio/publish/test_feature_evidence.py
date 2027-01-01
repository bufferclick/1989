import json
from pathlib import Path
import unittest
from unittest.mock import patch
from feature_evidence import CHECKS,checks_for,announce,check_selection,observed,contact_readback

class Features(unittest.TestCase):
    def test_skins_need_different_live_silhouettes(self):
        narrow=dict(foregroundAreas=[380,400,395,401],frames=4,changedShapePixels=67)
        e=dict(physicsAndAnimationObjects=64,otherOriginalObjectsChecked=500,apks={k:f'{i:064x}' for i,k in enumerate(('original','narrow','wide','empty','restored','disabled'))},views=dict(empty=dict(frames=6,foregroundAreas=[0,3,0,0,1,2],samplePixels=160*144),narrow=narrow,restored=narrow,wide=narrow|dict(foregroundAreas=[610,630,627,590])))
        e['isolatedView']='upperBody';e['overview']=e['views']|dict(empty=e['views']['empty']|dict(foregroundAreas=[120]*6))
        observed('skin-device',e)
        for name,fill in [('views',66),('overview',350)]:
            with self.assertRaises(ValueError):observed('skin-device',e|{name:e[name]|dict(empty=e[name]['empty']|dict(foregroundAreas=[fill]*6))})
        with self.assertRaises(ValueError):observed('skin-device',e|dict(views=e['views']|dict(wide=narrow)))
        for v in [dict(foregroundAreas=[23040]*4),dict(changedShapePixels=6401),dict(foregroundAreas=[395.5]*4)]:
            with self.assertRaises(ValueError):observed('skin-device',e|dict(views=e['views']|dict(narrow=narrow|v)))

    def test_repair_evidence_needs_the_installed_attachments(self):
        records=Path(__file__).resolve().parents[2]/'checks/results/working-player/post-26.20'
        older=json.loads((records/'installed-model.json').read_bytes())['observation']
        newer=json.loads((records/'installed-six-parts.json').read_bytes())['reportedModel']
        observed('skin-device',older)  # Do not rewrite the evidence from the first run.
        future=older|dict(edition='26.21')
        with self.assertRaises(ValueError):observed('skin-device',future)
        observed('skin-device',older|dict(reportedModel=newer))
        parts=newer['parts']
        for bad in ({k:v for k,v in parts.items() if k!='eyes'},
                    parts|dict(prop=parts['prop']|dict(attachment='Bip01 Head')),
                    parts|dict(hat=parts['hat']|dict(vertices=0)),
                    parts|dict(body=parts['body']|dict(triangles=8192))):
            with self.assertRaises(ValueError):observed('skin-device',future|dict(reportedModel=newer|dict(parts=bad)))

    def test_same_source_offline_selection(self):
        source='b'*40;edition='26.18'
        rows={k:dict(run=n,job=10+n,artifact=20+n,digest='sha256:'+f'{n:064x}',observation=dict(run=n,source=source,edition=edition)) for n,k in enumerate(CHECKS,1)}
        with patch('feature_evidence.observed') as validate:
            check_selection(rows,source,edition);self.assertEqual(validate.call_count,len(CHECKS))
            for wrong in ({k:v for k,v in rows.items() if k!='skin-device'},
                          rows|{'skin-device':rows['boot-check']},
                          rows|{'skin-device':rows['skin-device']|dict(digest='')},
                          rows|{'skin-device':rows['skin-device']|dict(observation=rows['skin-device']['observation']|dict(source='f'*40))}):
                with self.assertRaises(ValueError):check_selection(wrong,source,edition)

    def test_need_real_signed_off_control(self):
        cold=dict(sampleHz=6,stockMatches=9,signedFrames=65,signedMatches=0);e=dict(unity=cold,withoutStats=cold,restored=cold|dict(signedMatches=8),emulatedBatteryC=[31.6,35.7],creditsUpdate=['1.0','1.1']);observed('boot-check',e)
        for key,k,value in [('unity','stockMatches',0),('withoutStats','signedMatches',1),('restored','signedMatches',0)]:
            with self.assertRaises(ValueError):observed('boot-check',e|{key:e[key]|{k:value}})
    def test_floating_stick_needs_mount_cancel_and_uninterrupted_gameplay(self):
        from copy import deepcopy
        idle=(210,522);walk=(210,498);moving=dict.fromkeys(('advancing','preCrouch','postCrouch','stillWalking'),walk);moving['walkEnded']=idle
        modes={};buttons=dict(nonOwnerPan=.75,lookTracks=dict(ownerLook=dict(dx=-12),afterLift=dict(dx=11)))
        for k,zone,target in [('stick','left',(492,570)),('both','right',(1010,536))]:
            down=dict.fromkeys(('left','normal','right'),idle);down[zone]=target
            modes[k]=dict(stick=dict(down=down,beforeCancel=target,cancelled=idle))
        modes['buttons']=dict(button=buttons);modes['both'].update(button=buttons,simultaneous=dict(postureChanged=True,heldCenters=moving,afterPostureScale=1.02,look=dict(pixels=13)))
        contact_readback(modes)
        with self.assertRaises(ValueError):contact_readback(modes,both_faces=True)
        for k in ('stick','both'):
            modes[k]['stick']['ring']=dict(rest=.93,mounted=.91,held=.54,beforeCancel=.92,restored=.90,duplicate=.02,leftBehind=.05)
        contact_readback(modes,both_faces=True)
        for key in ('mounted','held','duplicate','leftBehind','restored'):
            broken=deepcopy(modes);broken['both']['stick']['ring'][key]=.90 if key in ('duplicate','leftBehind') else .02
            with self.assertRaises(ValueError):contact_readback(broken,both_faces=True)
        for keys,bad in [(('stick','stick','down','left'),idle),(('both','stick','cancelled'),(1010,536)),(('buttons','button','nonOwnerPan'),12),
                         (('both','simultaneous','heldCenters','postCrouch'),idle),(('both','simultaneous','afterPostureScale'),1.0)]:
            broken=deepcopy(modes);item=broken
            for key in keys[:-1]:item=item[key]
            item[keys[-1]]=bad
            with self.assertRaises(ValueError):contact_readback(broken)

    def test_native_saved_origin_requires_actual_relocation_and_restoration(self):
        from feature_evidence import saved_origin_readback
        idle=[414,462];pts=dict.fromkeys(('rest','still','savedRestore'),idle)|dict(savedDown=[1009,535],savedHeld=[1010,507]);ring=dict(restored=.95,mounted=.94,duplicate=.02)
        good=dict(centres=pts,ring=ring,original=[210,522],edited=idle,heldScale=1.04);saved_origin_readback(good)
        for bad in (dict(edited=good['original']),dict(centres=pts|dict(savedRestore=[210,522])),dict(ring=ring|dict(duplicate=.92)),dict(heldScale=1.),dict(centres=pts|dict(savedHeld=pts['savedDown']))):
            with self.assertRaises(ValueError):saved_origin_readback(good|bad)

    def test_visible_move_and_negative_controls(self):
        e=dict(oldLocationIgnored=True,enlargedPauseResponded=True,stockEditorRestored=True,portableLayoutRestored=True,original=[63,60],coldEditor=[1070,455],moved=[1070,455],scale='Scale: 156%',opacity='Opacity: 70%');observed('better-controls',e)
        for bad in [dict(oldLocationIgnored=False),dict(moved=e['original']),dict(portableLayoutRestored=False),dict(scale='Scale: 100%')]:
            with self.assertRaises(ValueError):observed('better-controls',e|bad)
    def test_next_edition_requires_a_saved_game_position_not_just_a_baked_preset(self):
        preset=dict(edition='26.19',oldLocationIgnored=True,enlargedPauseResponded=True,stockEditorRestored=True,portableLayoutRestored=True,original=[63,60],coldEditor=[1070,455],moved=[1070,455],scale='Scale: 156%',opacity='Opacity: 70%')
        live=dict(apk='1'*64,coldApk='1'*64,stock=[209,522],moved=[414,462],cold=[413,462],reset=[209,522])
        observed('better-controls',preset|dict(sameApkPosition=live))
        with self.assertRaises(ValueError):observed('better-controls',preset)
        for patch in (dict(apk=''),dict(coldApk='2'*64),dict(moved=live['stock']),dict(reset=live['moved']),dict(cold=live['stock']),dict(moved=[0,float('nan')])):
            with self.assertRaises(ValueError):observed('better-controls',preset|dict(sameApkPosition=live|patch))

    def test_later_selections_add_mixed_game_and_native_catalogue(self):
        self.assertEqual(set(checks_for('26.18')),set(CHECKS))
        self.assertEqual(set(checks_for('26.19'))-set(CHECKS),{'mixed-profiles','native-catalogue'})
        root=Path(__file__).resolve().parents[3]
        mixed=json.loads((root/'1989/checks/results/working-player/controls-and-startup/mixed-layout.json').read_bytes())['observation']
        observed('mixed-profiles',mixed)
        for patch in (dict(restoredBundle=False),dict(sameSigner=False),dict(titleMaskIoU=.4),dict(selectedMesh=588),dict(enabled=mixed['enabled'][:-1]),dict(pauseSha256=mixed['hudSha256'])):
            with self.assertRaises(ValueError):observed('mixed-profiles',mixed|patch)
        good=json.loads((root/'1989/checks/results/mod-studio/v26.19/new-features.json').read_bytes())['native-catalogue']['observation']
        rows=good['retainedOrder']
        observed('native-catalogue',good)
        for patch in (dict(publishedModDetails=False),dict(unlistedLegacyKept=False),dict(verifiedPaths=good['verifiedPaths'][:1]),dict(retainedOrder=rows[::-1]),dict(retiredRowRemoved=False),dict(sharedDownloadsUnchanged=False),dict(websiteOlderReported=False),dict(verifiedDowngradeDisabled=False),dict(corruptFileRejected=False)):
            with self.assertRaises(ValueError):observed('native-catalogue',good|patch)

    def test_receipt_rechecks_source_and_observation(self):
        identity=dict(edition='26.18',source='a'*40,run=11)
        row=identity|dict(sensitivity=dict(group='decimals',differentThumb=466,importedThumb=566),layout=dict(sensitivityChosen=566,movedAt=[411,460]),differentStick=[564,550],restoredStick=[411,461],fullDocumentMatchedAfterColdLaunch=True,unknownKeyRejected=True)
        note=announce('settings-file',row,**identity)
        import json
        self.assertEqual(json.loads(note.removeprefix('::notice title=Portable global settings::')),row)
        for bad in [dict(source='b'*40),dict(run=12),dict(edition='26.17'),dict(fullDocumentMatchedAfterColdLaunch=False)]:
            with self.assertRaises(ValueError):announce('settings-file',row|bad,**identity)
    def test_transferred_stick_not_just_a_matching_file(self):
        e=dict(sensitivity=dict(group='decimals',differentThumb=466,importedThumb=566),layout=dict(sensitivityChosen=566,movedAt=[411,460]),differentStick=[564,550],restoredStick=[411,461],fullDocumentMatchedAfterColdLaunch=True,unknownKeyRejected=True);observed('settings-file',e)
        with self.assertRaises(ValueError):observed('settings-file',e|dict(differentStick=e['restoredStick']))
if __name__=='__main__':unittest.main()
