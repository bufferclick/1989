import os
import unittest
from unittest.mock import Mock,patch
from tone_monitor import fixture_volume


class FixtureVolume(unittest.TestCase):
    @patch.dict(os.environ, RUNNER_ENVIRONMENT='github-hosted')
    @patch('time.sleep',return_value=None)
    def test_requires_readback_from_the_emulator(self,_):
        device=Mock()
        device.shell.side_effect=['1','ok','volume is 5 in range [0..15]','volume is 10 in range [0..15]']
        fixture_volume(device)
        self.assertEqual(device.shell.call_args.args,('cmd','media_session','volume','--stream','3','--get'))
        device.shell.side_effect=['1','ok']+['volume is 5 in range [0..15]']*6
        with self.assertRaises(RuntimeError):fixture_volume(device)

    @patch.dict(os.environ,RUNNER_ENVIRONMENT='github-hosted')
    def test_no_set_command_on_a_handset(self):
        device=Mock();device.shell.return_value='0'
        with self.assertRaises(AssertionError):fixture_volume(device)
        device.shell.assert_called_once_with('getprop','ro.kernel.qemu')
