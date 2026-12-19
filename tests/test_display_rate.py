import unittest

from display_rate import extend, parse_history


class PresentHistory(unittest.TestCase):
    def test_actuals_not_refresh_callbacks_or_pending(self):
        self.assertEqual(
            parse_history(
                "2777778\n1 2000 3\n2 1000 4\n1 2000 3\n0 0 0\n2 9223372036854775807 90"
            ),
            [1000, 2000],
        )
        with self.assertRaises(ValueError):
            parse_history("unknown layer")

    def test_only_new_presents_after_start(self):
        history = []
        for window in [
            [],
            [1000, 1500],
            [1000, 1500, 2000, 2500],
            [1500, 2000, 2500],
            [2500, 3000],
        ]:
            extend(history, window)
        self.assertEqual(history, [1500, 2000, 2500, 3000])

    def test_no_rate_across_replaced_or_wrapped_history(self):
        with self.assertRaises(ValueError):
            extend([1000, 1500], [2000, 2500])
        with self.assertRaises(ValueError):
            extend([1000, 1500], [500, 900])
