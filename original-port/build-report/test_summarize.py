import unittest

from summarize import player_errors


class SummaryTest(unittest.TestCase):
    def test_separate_editor_from_account_output(self):
        lines = [
            "FileNotFoundException: ignored before build",
            'Using project path "p"',
            "error CS1234: compiler detail",
            "ORIGINAL_PORT_IMPORT_OK: three scenes",
            "Player Settings: This option is not supported on Android",
            "Authentication failed: access token error",
            "BuildFailedException: password",
            "Error building Player: 3 errors",
            "Returning personal license seat",
            "error CS5555: other output",
        ]
        self.assertCountEqual(
            player_errors(lines),
            [
                "error CS1234: compiler detail",
                "Compiler error codes: CS1234",
                "Error building Player: 3 errors",
                "Player Settings: This option is not supported on Android",
            ],
        )
