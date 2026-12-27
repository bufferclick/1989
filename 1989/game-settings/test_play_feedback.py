import unittest
from play_feedback import prioritize


def call(method,target,mode=1):
    return dict(m_MethodName=method,m_Target=dict(m_FileID=0,m_PathID=target),m_Mode=mode,m_Arguments={'m_FloatArgument':1.})


class PlayOrder(unittest.TestCase):
    def test_does_not_drop_or_reorder_navigation(self):
        nav=[call('SetActive',76),call('SetActive',58),call('OnClickPlay',4240),call('SetActive',7000)]
        script=call('OnClickSound',4240);volume=call('set_volume',2102,4);direct=call('Play',2102)
        stock=nav[:2]+[script,volume]+nav[2:];self.assertEqual(prioritize(stock,direct),[volume,direct,*nav]);self.assertIn(script,stock)
        for args in [(stock+[script],direct),(stock,call('Play',77)),(nav+[script,call('set_volume',17,4)],direct)]:
            with self.assertRaises(ValueError):prioritize(*args)
