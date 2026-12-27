import unittest
from picker_task import task_of


class PickerTaskTest(unittest.TestCase):
    def test_does_not_use_a_background_or_similarly_named_app(self):
        dump='''topResumedActivity=ActivityRecord{b24 u0 app.player/.Home t47}
        mResumedActivity: ActivityRecord{b24 u0 app.player/.Home t47}
        Hist #0: ActivityRecord{61c u0 app.game/.Unity t23}
        '''
        self.assertEqual(task_of(dump,'app.player'),47)
        for p in ('app.game','app','app.player.rehearsal'):
            with self.assertRaises(ValueError):task_of(dump,p)
        with self.assertRaises(ValueError):task_of(dump+'topResumedActivity=ActivityRecord{15c u0 app.player/.Home t24}','app.player')
