import unittest
from focused_title import producer_handoff


class FocusedTitleTest(unittest.TestCase):
    events = ['Native Play branch active','Focused title output 100 110 150','Play branch signalled','Play branch ready']

    def test_requires_three_successive_producer_milestones_and_real_handoff(self):
        self.assertEqual(producer_handoff(self.events),dict(first=100,asked=110,afterReply=150))
        for middle in ('Focused title output 0 1 2','Focused title output 100 100 150','Focused title output 100 150 140',
                       'Focused title output 100 125', 'Play branch signalled'):
            with self.subTest(middle=middle),self.assertRaises(AssertionError):
                producer_handoff([self.events[0],middle,*self.events[2:]])

    def test_timeout_plain_launch_and_spliced_launches_are_not_stats_receipts(self):
        for events in (self.events[1:],self.events[:1]+self.events[2:],self.events+self.events,
                       self.events[::-1],self.events[:-1]+['Fail open without Play signal']):
            with self.subTest(events=events),self.assertRaises(AssertionError):producer_handoff(events)
