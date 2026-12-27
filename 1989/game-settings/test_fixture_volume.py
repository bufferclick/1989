import os
import unittest
from unittest.mock import Mock,patch
from tone_monitor import fixture_volume


class FixtureVolume(unittest.TestCase):
    @patch.dict(os.environ, RUNNER_ENVIRONMENT='github-hosted')
    def test_nonmuted_readback_without_setting_the_volume(self):
        device=Mock();device.shell.side_effect=['1','volume is 5 in range [0..15]']
        self.assertEqual(fixture_volume(device),(5,15))
        device.shell.assert_called_with('cmd','media_session','volume','--stream','3','--get')
        for bad in ('volume is 0 in range [0..15]','volume is 16 in range [0..15]','unavailable'):
            device.shell.side_effect=['1',bad]
            with self.assertRaises(RuntimeError):fixture_volume(device)

    @patch.dict(os.environ,RUNNER_ENVIRONMENT='github-hosted')
    def test_no_volume_command_on_a_handset(self):
        device=Mock();device.shell.return_value='0'
        with self.assertRaises(AssertionError):fixture_volume(device)
        device.shell.assert_called_once_with('getprop','ro.kernel.qemu')
