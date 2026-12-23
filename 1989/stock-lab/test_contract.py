import struct
import unittest
from plain_scenes import select, Unsupported
from ui_contract import final_ugui_text

def plain(archive_flags=0x40,block_flags=0):
    data=b'abcdMEDIA';toc=bytes(16)+struct.pack('>IIIH',1,len(data),len(data),block_flags)+struct.pack('>I',2)
    toc+=struct.pack('>QQI',0,4,4)+b'level0\0'+struct.pack('>QQI',4,5,0)+b'audio.resource\0'
    lead=b'UnityFS\0'+struct.pack('>I',7)+b'5.x.x\x002022.3.50f1\0';n=(len(lead)+20+15)//16*16
    head=lead+struct.pack('>QIII',n+len(toc)+len(data),len(toc),len(toc),archive_flags)
    return head.ljust(n,b'\0')+toc+data

class ContractTests(unittest.TestCase):
    def test_only_selected_bank(self):self.assertEqual(select(plain())[0],{'level0':b'abcd'})
    def test_unsupported(self):
        for b in (plain(0x440),plain(block_flags=0x100),plain()[:-1],b'other\0'):
            with self.assertRaises(Unsupported):select(b)
    def test_label_bounds(self):
        s=b'Custom Chase Music';encoded=b'\xff'*32+struct.pack('<I',len(s))+s+b'\0\0';self.assertEqual(final_ugui_text(encoded),s.decode())
        for b in (s,encoded+b'junk',encoded[:-1]+b'?'):self.assertIsNone(final_ugui_text(b))
