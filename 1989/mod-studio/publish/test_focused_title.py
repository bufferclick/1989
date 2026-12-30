import unittest
from focused_title import producer_handoff, native_handoff


class FocusedTitleTest(unittest.TestCase):
    events = ['Native title located','Native title confirmed','Native Play branch active','Focused title output 100 110 150','Play branch signalled','Play branch ready']

    def test_requires_three_successive_producer_milestones_and_real_handoff(self):
        self.assertEqual(producer_handoff(self.events),dict(first=100,asked=110,afterReply=150))
        for middle in ('Focused title output 0 1 2','Focused title output 100 100 150','Focused title output 100 150 140',
                       'Focused title output 100 125', 'Play branch signalled'):
            with self.subTest(middle=middle),self.assertRaises(AssertionError):
                producer_handoff([*self.events[:3],middle,*self.events[4:]])

    def test_timeout_plain_launch_and_spliced_launches_are_not_stats_receipts(self):
        for events in (self.events[1:],self.events[:1]+self.events[2:],self.events[2:],self.events[:3]+self.events[4:],self.events+self.events,
                       self.events[::-1],self.events[:-1]+['Fail open without Play signal']):
            with self.subTest(events=events),self.assertRaises(AssertionError):producer_handoff(events)


class NativeHandoffTest(unittest.TestCase):
    events = ['Native title located','Native title confirmed','Play branch signalled','Play branch ready','First native touch']

    def test_requires_a_scene_confirmation_before_the_actual_first_touch(self):
        good=self.events
        self.assertEqual(native_handoff(['Native Play branch active',*good]),good)
        self.assertEqual(native_handoff([good[0],*good]),good)  # surface replacement
        for bad in (good[1:],good[:-1],good[:1]+good[2:],good[:-2]+good[-2:][::-1],good+good,
                    ['Fail open without Play signal',*good],['Focused title output 10 11 12',*good]):
            with self.subTest(bad=bad),self.assertRaises(AssertionError):native_handoff(bad)
