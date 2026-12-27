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
