import unittest
from bisect import bisect_right
from unittest.mock import patch

from display_rate import (
    capture,
    extend,
    package_layers,
    parse_history,
    stats,
    thermal_status,
)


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


class SustainedRate(unittest.TestCase):
    def test_match_package_not_sibling_or_prefix(self):
        names = (
            "SurfaceView[com.winlator/com.winlator.XServerDisplayActivity]#12\n"
            "com.winlator.other/Main\nmycom.winlator/Main\nother/Activity"
        )
        self.assertEqual(package_layers(names, "com.winlator"), names.splitlines()[:1])
        with self.assertRaises(ValueError):
            package_layers(names, "com.winlator;foo")

    def test_long_intervals_not_average_of_instantaneous_fps(self):
        times = [0, 10_000_000, 20_000_000, 120_000_000]
        s = stats(times, 100)
        self.assertEqual(
            (s["fps"], s["medianMs"], s["p95Ms"], s["worstMs"], s["over1_5Budgets"]),
            (25, 10, 100, 100, 1),
        )

    def test_report_first_and_last_minutes_excludes_stale_baseline(self):
        # Synthetic layer that slows from 60 to 30. A large stale pre-test gap
        # must not appear as a long frame; pre-existing history isn't gameplay.
        base = 90_000_000_000
        points = [base - 25_000_000_000 + i for i in range(5)]
        points += [base + round(i * 1e9 / 60) for i in range(1, 60 * 65 + 1)]
        points += [
            base + 65_000_000_000 + round(i * 1e9 / 30) for i in range(1, 30 * 65 + 1)
        ]
        clock = [0.0]

        def data(_):
            end = bisect_right(points, base + round(clock[0] * 1e9))
            return "8333333\n" + "\n".join(
                f"1 {t} 1" for t in points[max(0, end - 128) : end]
            )

        def advance(dt):
            clock[0] += dt

        with (
            patch("display_rate.sf", side_effect=data),
            patch("display_rate.time.monotonic", side_effect=lambda: clock[0]),
            patch("display_rate.time.sleep", side_effect=advance),
        ):
            result = capture("game-view", 130, 60)
        self.assertEqual(result["firstMinute"]["fps"], 60)
        self.assertEqual(result["lastMinute"]["fps"], 30)
        self.assertAlmostEqual(result["overall"]["fps"], 45, places=1)
        self.assertLess(result["overall"]["worstMs"], 34)

    def test_no_frames_is_not_refresh_rate(self):
        with (
            patch("display_rate.sf", return_value="8333333\n"),
            patch("display_rate.time.monotonic", side_effect=[0, 1, 6]),
            patch("display_rate.time.sleep"),
            self.assertRaisesRegex(ValueError, "No fresh presents"),
        ):
            capture("game", 600, 120)

    def test_only_aggregate_thermal_status(self):
        self.assertEqual(
            thermal_status("Sensors: UNKNOWN\n Thermal Status: 2\n"), "MODERATE"
        )
        self.assertEqual(thermal_status("Thermal Status: 0"), "NONE")
        self.assertIsNone(thermal_status("Temperature{mStatus=1}"))
        self.assertIsNone(thermal_status("Permission Denial"))
