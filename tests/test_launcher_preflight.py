import unittest
from unittest.mock import patch

from launch_timing import park_before_first_install_launch


class FirstLaunch(unittest.TestCase):
    game = "com.buffer.grannylegacyrm"
    home = "com.google.android.apps.nexuslauncher"

    def test_only_the_named_home_can_be_restarted(self):
        for owner in (self.home, self.game, self.home + ".other"):
            with (
                self.subTest(owner=owner),
                patch(
                    "launch_timing.park_on_launcher",
                    side_effect=[AssertionError("not settled"), None],
                ) as park,
                patch(
                    "launch_timing.focus",
                    return_value=f"mCurrentFocus=Window{{f12 u0 Application Not Responding: {owner}}}; mFocusedApp=...",
                ),
                patch("builtins.print"),
                patch("launch_timing.adb") as adb,
            ):
                if owner == self.home:
                    park_before_first_install_launch(self.game, self.home)
                    adb.assert_called_once_with("shell", "am", "force-stop", self.home)
                    self.assertEqual(park.call_count, 2)
                else:
                    with self.assertRaises(AssertionError):
                        park_before_first_install_launch(self.game, self.home)
                    adb.assert_not_called()
                    self.assertEqual(park.call_count, 1)
