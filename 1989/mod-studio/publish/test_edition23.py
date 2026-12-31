import unittest
from upgrade_pair import POPULATED_FROM, player_update_title
from automatic import required_workflows
from release import build_outputs


class Edition23(unittest.TestCase):
    def test_installed_binary_draws_the_offer(self):
        self.assertEqual(player_update_title('26.15'), 'Update 1989?')
        self.assertEqual(player_update_title('26.22'), 'New update available')
        self.assertEqual(player_update_title('26.23'), 'new upd available')

    def test_retains_qualification_on_the_correct_predecessor(self):
        self.assertEqual(POPULATED_FROM['26.23'], '26.22')
        self.assertIn('populated-save-retention', build_outputs('26.23')[1])
        self.assertEqual(required_workflows('26.23'),required_workflows('26.22')|{'touch-mods':'.github/workflows/1989-touch-mods.yml'})
