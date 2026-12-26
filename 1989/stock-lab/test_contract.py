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

from text_labels import calibrate, tmp_field

def label(text, offset=80):
    raw=text.encode();return bytes(offset)+struct.pack('<I',len(raw))+raw+bytes(-len(raw)%4+16)

class CalibrationTests(unittest.TestCase):
    def test_real_screen_witnesses_required(self):
        labels=[label(s) for s in ('PLAY','Shop','QUIT')]
        self.assertEqual(calibrate(labels),(80,['play','quit','shop']))
        self.assertEqual(calibrate(labels[:2]+[labels[0]]),(None,[]))
        self.assertEqual(calibrate(labels+[label(s,100) for s in ('SHOP','Volume','Back')]),(None,[]))
    def test_exact_field(self):
        self.assertEqual(tmp_field(label('  <b>abc</b>  '),80),'abc')
        self.assertIsNone(tmp_field(label('Play'),84))
        self.assertIsNone(tmp_field(label('Play')[:-16]+b'!'*16,80))

from widget_map import parse_slider

class SliderTests(unittest.TestCase):
    def test_constrained_standard_range(self):
        raw=b'\0'*88+struct.pack('<iqiqiffIf',0,7,0,9,0,0,5,1,2)+b'\0'*4
        tree={7:'Fill',9:'Handle'}
        self.assertEqual(parse_slider(raw,tree),{'minimum':0.,'maximum':5.,'wholeNumbers':True,'initialValue':2.})
        self.assertIsNone(parse_slider(raw,{9:'Handle'}))
        self.assertIsNone(parse_slider(raw,{7:'Fill',9:'SomeRoot'}))
        self.assertIsNone(parse_slider(raw+raw,tree))

from player_guides import guide_name,read_guide

class GuideTests(unittest.TestCase):
    def test_positive_names_only(self):
        self.assertTrue(guide_name('Custom Music Instructions.txt'))
        for name in ('config','README.dll','Shader','Music','LoginHelp.txt','../Readme'):
            self.assertFalse(guide_name(name))
    def test_plain_short_input_wording_only(self):
        def enc(s):return struct.pack('<I',len(s))+s+bytes(-len(s)%4)
        self.assertEqual(read_guide(enc(b'Hello!\nUse a file.\nhttps://example.org/file'),0),['Use a file.'])
        self.assertIsNone(read_guide(enc(b'MZ\0\x01\x02'),0))
        self.assertIsNone(read_guide(enc(b'{"path":"test.wav"}'),0))
