"""Classifier calibration, not a substitute for sound from the running game."""
import math, struct, subprocess, tempfile, unittest
from pathlib import Path
from tone_monitor import RATE, TONES, classify, sample, read_output


class MonitorTest(unittest.TestCase):
    @staticmethod
    def reading(fn):return classify(b''.join(struct.pack('<h',int(fn(i/RATE))) for i in range(RATE)))['longest']

    def test_rejects_silence_and_a_single_matching_note(self):
        for fn in (lambda t:0, lambda t:3030*math.sin(2*math.pi*330*t)):
            self.assertEqual(self.reading(fn),dict.fromkeys(TONES,0))

    def test_finds_only_selected_pair_after_mixer_downmix(self):
        for key,hz in TONES.items():
            stats=self.reading(lambda t:(sample(hz,0,t)+sample(hz,1,t))*.3+240*math.cos(2*math.pi*120*t))
            self.assertEqual(stats,dict.fromkeys(TONES,0)|{key:10})

    def test_reads_only_the_audio_stream_of_a_webm(self):
        from imageio_ffmpeg import get_ffmpeg_exe
        pcm=b''.join(struct.pack('<hh',sample(680,0,i/32000),sample(680,1,i/32000)) for i in range(64000))
        with tempfile.TemporaryDirectory() as tmp:
            webm=Path(tmp)/'output.webm'
            subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-f','s16le','-ac','2','-ar','32000','-i','pipe:0',
                            '-c:a','libvorbis',str(webm)],input=pcm,check=True,timeout=10)
            stats=read_output(webm)
        self.assertGreaterEqual(stats['longest']['title'],18)
        self.assertEqual((stats['longest']['background'],stats['longest']['chase']),(0,0))
