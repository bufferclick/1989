"""Protocol tests, not device receipts: never let an interrupted handoff pass as a cold take."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from cold_launch import start_take


class Take(unittest.TestCase):
    def device(self, *, cold=32, missing=None):
        active=['game'];pid=[19];events=[]
        def hit(label):
            events.append(label)
            if label==missing:raise RuntimeError('unmatched')
        def shell(*args):
            if args==('pidof','game'):return str(pid[0])
            assert args==('input','keyevent','KEYCODE_HOME');hit('home');active[0]='com.android.launcher3'
        def start(pkg,activity):
            self.assertEqual(active[0],'com.android.launcher3');hit('start');active[0]=pkg;pid[0]=cold
        base=SimpleNamespace(REFS=Path('refs'),TITLE=(),foreground=lambda:active[0],start=start,get_frame=lambda pkg,label,*a,**kw:hit(label))
        r=SimpleNamespace(base=base,shell=shell,STATS_ACTIVITY='StatsActivity')
        intro=SimpleNamespace(HUD='hud',STICK=(),tap=lambda pkg,x,y:hit('play'),frame=lambda pkg,label,*a:hit(label))
        return r,intro,events

    def test_installer_and_restart_are_separate(self):
        r,intro,events=self.device()
        self.assertEqual(start_take(r,intro,'game','B1',19,True),dict(fromScreen='installer-options',fromPid=19,coldPid=32))
        self.assertEqual(events,['B1-installer-title.png','play','B1-installer-options','home','start','B1-title.png'])

    def test_second_lower_detail_take_begins_in_first_cold_hud(self):
        r,intro,events=self.device();start_take(r,intro,'game','B2',19,False)
        self.assertEqual(events,['B2-before-cold','home','start','B2-title.png'])
        with patch('cold_launch.record_stop'),self.assertRaises(AssertionError):start_take(r,intro,'game','B2',19,False)

    def test_a_failed_start_is_not_recovered_or_counted(self):
        for missed,starts in [('A2-installer-title.png',0),('A2-installer-options',0),('A2-title.png',1)]:
            with self.subTest(missed=missed):
                r,intro,events=self.device(missing=missed)
                with patch('cold_launch.record_stop') as diag,self.assertRaisesRegex(RuntimeError,'unmatched'):
                    start_take(r,intro,'game','A2',19,True)
                diag.assert_called_once();self.assertEqual(events.count('start'),starts);self.assertEqual(events.count('home'),starts)
        r,intro,events=self.device(cold=19)
        with patch('cold_launch.record_stop'),self.assertRaisesRegex(AssertionError,'reused'):
            start_take(r,intro,'game','A1',19,True)


if __name__=='__main__':unittest.main()
