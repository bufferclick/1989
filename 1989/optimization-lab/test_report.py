import unittest
from metrics import summarize
from report import compare

class Report(unittest.TestCase):
    def test_four_windows_including_stalls(self):
        data, conditions = {}, {}
        for i, key in enumerate(('A1', 'B1', 'B2', 'A2')):
            s = [1 + n * (i + 1) * 10**8 for n in range(160)]
            data[key] = s
            conditions[key] = dict(summarize(s), limit='finite 144', limitText='FPS Limit (144)', pauseObservedMs=[10, 15, 20])
        record = dict(conditions=conditions, restored=True)
        text = compare(record,data)
        self.assertIn('not uncapped',text); self.assertIn('off 4.00 FPS; on 4.00 FPS',text)
        with self.assertRaises(ValueError):compare(record|{'restored':False},data)
        conditions['A1']['limit']='uncapped'
        with self.assertRaises(ValueError):compare(record,data)
        conditions['A1']['limit']='finite 144';data['A1'][-1]+=10**8
        with self.assertRaises(ValueError):compare(record,data)

if __name__=='__main__':unittest.main()
