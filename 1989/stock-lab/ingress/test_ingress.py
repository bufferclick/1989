import struct
import unittest
from markers import ACTIONS,Unsupported,classify,dex,literal_table


def make_dex(values):
    data=bytearray(112+4*len(values));data[:8]=b'dex\n039\0';struct.pack_into('<II',data,56,len(values),112)
    for i,s in enumerate(values):
        assert len(s)<128;struct.pack_into('<I',data,112+4*i,len(data));data+=bytes([len(s)])+s+b'\0'
    struct.pack_into('<III',data,32,len(data),112,0x12345678);return bytes(data)


def make_managed(values):
    base=64;tab=b'';pool=b''
    for value in values:
        tab+=struct.pack('<II',len(value),len(pool));pool+=value
    return struct.pack('<6I',0xfab11baf,29,base,len(tab),base+len(tab),len(pool)).ljust(base,b'\0')+tab+pool


class PublicInputTests(unittest.TestCase):
    def test_dex_exact_not_substring(self):
        k=b'android.intent.action.OPEN_DOCUMENT';result=dex(make_dex([k,b'Landroid/app/Activity;',k+b'_unused',b'example'+k]))
        self.assertEqual(result['picker'],[k.decode()]);self.assertEqual(result['controlMatches'],['Landroid/app/Activity;']);self.assertEqual(result['stringIds'],4)
        self.assertEqual(dex(make_dex([b'pre'+k]))['picker'],[])

    def test_managed_detects_prompt_label_and_specific_contract(self):
        result=literal_table(make_managed([b'Chase Music (default)',b'Select a music file',b'overlay/menu/subtitle.txt',b'Enter a seed',b'prefix:overlay/menu/subtitle.txt']))
        self.assertEqual(result['literalsIndexed'],5);self.assertEqual(result['specificContract'],['overlay/menu/subtitle.txt'])
        self.assertEqual(result['fileWording'],['Select a music file']);self.assertEqual(result['chaseLabels'],['Chase Music (default)']);self.assertEqual(result['seedPrompts'],['Enter a seed'])

    def test_no_private_or_diagnostic_output(self):
        for text in (b'Select an account file',b'Copy password to a file',b'Select a file at https://example.com/test',b'Failed to open audio file',b'Open /Android/data/foo/music.wav',b'Enter debug seed',b'\xff\0Open a file'):
            self.assertIsNone(classify(text))
        self.assertEqual(classify(b'<i>Chase Music (Classic)</i>'),('chaseLabels','Chase Music (Classic)'))

    def test_bad_format_is_unknown_not_absence(self):
        with self.assertRaises(Unsupported):dex(bytes(512))
        bad=bytearray(make_dex([b'word']));bad[112:116]=b'\xff'*4
        with self.assertRaises(Unsupported):dex(bad)
        for bad in (b'other',bytes(128),make_managed([b'play'])[:-1]):
            with self.assertRaises(Unsupported):literal_table(bad)
        bad=bytearray(make_managed([b'play']));struct.pack_into('<I',bad,68,50)
        with self.assertRaises(Unsupported):literal_table(bad)
