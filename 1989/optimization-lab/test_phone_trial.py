import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import phone_trial as phone


class Phone(unittest.TestCase):
    def test_frames_only_since_marker_including_stalls(self):
        stamps = [10**10 + n * 10**9 for n in range(32)]
        captured, stats = phone.window(stamps[:8], stamps)
        self.assertEqual(captured, stamps[7:]); self.assertEqual(stats['seconds'], 24)
        for before, after in [(stamps[:1], stamps[3:]), (stamps[:1], stamps[:12]), (stamps[:8], stamps + stamps[7:9])]:
            with self.assertRaises(ValueError): phone.window(before, after)

    def test_unavailable_sensors_are_not_zero(self):
        self.assertEqual(phone.observations('', ''), dict(batteryC=None, power={}, thermalStatus=None))
        self.assertEqual(phone.observations('  USB powered: true\n  temperature: 336\n', 'Thermal Status: 2\n'),
                         dict(batteryC=33.6, power={'usb': True}, thermalStatus=2))
        with patch.object(phone, 'shell', side_effect=['temperature: 333', 'Thermal Status: 3']), self.assertRaises(RuntimeError):
            phone.sensors()

    def test_aborted_confirmation_restores_existing_tag(self):
        with tempfile.TemporaryDirectory() as d, patch.object(phone, 'shell', side_effect=['0','INFO','','']) as shell, \
             patch.object(phone, 'adb', return_value='device'), patch('builtins.print'), patch('builtins.input', return_value='Uncapped'):
            path = Path(d) / 'trial'
            with self.assertRaisesRegex(ValueError, 'Different FPS setting'): phone.session(path, '144')
            self.assertEqual(shell.call_args.args, ('setprop','log.tag.RotoBench','INFO'))
            self.assertFalse((path/'result.txt').exists())


if __name__ == '__main__': unittest.main()
