"""Regression controls for the claim that Export/Reset didn't start Unity."""
import unittest
from repair_upgrade import settings_activity_only


class SettingsActivityTest(unittest.TestCase):
    game = 'app.buffer.n1989.grannylegacy.modded'
    launcher = 'app.buffer.n1989.game.StatsActivity'

    def event(self, activity, event='wm_create_activity'):
        return f'I/{event}( 488): [0,42,8,{self.game}/{activity},null,null,null,0]'

    def test_requires_a_game_owned_document_activity(self):
        settings = self.event('app.buffer.n1989.game.SettingsFileActivity')
        settings_activity_only(settings, self.game, self.launcher)
        with self.assertRaises(AssertionError):
            settings_activity_only(settings.replace(self.game+'/', 'other.app/'), self.game, self.launcher)

    def test_rejects_a_unity_launch_even_if_the_document_activity_returned(self):
        doc = self.event('app.buffer.n1989.game.SettingsFileActivity')
        for activity in (self.launcher, 'com.unity3d.player.UnityPlayerActivity'):
            with self.subTest(activity=activity), self.assertRaises(AssertionError):
                settings_activity_only(doc+'\n'+self.event(activity,'wm_resume_activity'), self.game, self.launcher)


class PlayerUpgradeIdentityTest(unittest.TestCase):
    def test_rejects_relabelling_the_issued_player_or_same_code_new_edition(self):
        from repair_upgrade import check_players
        old=dict(package='app.buffer.n1989.player',versionName='26.20',versionCode=26020,signerSha256=['0'*64],sha256='1'*64,bytes=150)
        candidate=old|dict(sha256='2'*64,versionName='26.21',versionCode=26021)
        check_players(old,candidate,old,'26.21')
        for patch in [dict(versionCode=26020),dict(versionName='26.20'),dict(package=old['package']+'.fixture'),dict(signerSha256=['3'*64]),dict(sha256=old['sha256'])]:
            with self.subTest(patch=patch),self.assertRaises(AssertionError):check_players(old,candidate|patch,old,'26.21')
        with self.assertRaises(AssertionError):check_players(old|dict(bytes=149),candidate,old,'26.21')
