import unittest

from input_route import contact_route


class LandscapeReturn(unittest.TestCase):
    reader = "Viewport INTERNAL: displayId=0, uniqueId=local:1, port=0, orientation=1, logicalFrame=[0, 0, 960, 540], physicalFrame=[0, 0, 960, 540], deviceSize=[960, 540], isActive=[1]\n"
    window = " 2: name='game', id=132, displayId=0, inputConfig=0x0, alpha=1.00, touchableRegion=[0,0][540,960], ownerPid=21\n"

    def route(self, dump):
        return contact_route(dump, "game", 842, 462, 960, 540)

    def test_physical_region_contains_next_contact(self):
        self.assertEqual(self.route(self.reader + self.window), 1)
        self.assertIsNone(
            self.route(self.reader + self.window.replace("[540,960]", "[540,540]"))
        )

    def test_portrait_handoff_and_occluding_window_rejected(self):
        self.assertIsNone(
            self.route(
                self.reader.replace("orientation=1", "orientation=0") + self.window
            )
        )
        cover = self.window.replace("'game'", "'sink'").replace(
            "0x0", "NO_INPUT_CHANNEL"
        )
        self.assertIsNone(self.route(self.reader + cover + self.window))
        self.assertEqual(
            self.route(
                self.reader
                + cover.replace("NO_INPUT_CHANNEL", "NOT_TOUCHABLE")
                + self.window
            ),
            1,
        )
