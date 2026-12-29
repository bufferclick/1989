"""Classifier calibration, not a substitute for sound from the running game."""
import math, struct, subprocess, tempfile, unittest
from pathlib import Path
from tone_monitor import RATE, TONES, classify, sample, read_output


NATURAL=dict.fromkeys(TONES,1.)


class MonitorTest(unittest.TestCase):
    @staticmethod
    def reading(fn,pitches=NATURAL):return classify(b''.join(struct.pack('<h',int(fn(i/RATE))) for i in range(RATE)),pitches)['longest']

    def test_rejects_silence_and_a_single_matching_note(self):
        for fn in (lambda t:0, lambda t:3030*math.sin(2*math.pi*330*t)):
            self.assertEqual(self.reading(fn),dict.fromkeys(TONES,0))

    def test_finds_only_selected_pair_after_mixer_downmix(self):
        for key,hz in TONES.items():
            stats=self.reading(lambda t:(sample(hz,0,t)+sample(hz,1,t))*.3+240*math.cos(2*math.pi*120*t))
            self.assertEqual(stats,dict.fromkeys(TONES,0)|{key:10})

    def test_background_uses_the_authored_pitch_not_an_arbitrary_nearby_note(self):
        pitches=NATURAL | {'background':1.3}
        shifted=lambda t:sample(330,0,1.3*t)
        self.assertEqual(self.reading(shifted,pitches),dict.fromkeys(TONES,0)|{'background':10})
        self.assertEqual(self.reading(shifted),dict.fromkeys(TONES,0))
        self.assertEqual(self.reading(lambda t:sample(330,0,t),pitches),dict.fromkeys(TONES,0))
        self.assertEqual(self.reading(lambda t:3000*math.sin(2*math.pi*429*t),pitches),dict.fromkeys(TONES,0))

    def test_selected_over_a_still_playing_title_is_not_an_isolated_preview(self):
        raw=b''.join(struct.pack('<h',sample(680,0,i/RATE)+sample(330,0,i/RATE)) for i in range(RATE))
        self.assertEqual(classify(raw,NATURAL,compare_title=True)['mixedWindows'],10)

    def test_reads_only_the_audio_stream_of_a_webm(self):
        from imageio_ffmpeg import get_ffmpeg_exe
        pcm=b''.join(struct.pack('<hh',sample(680,0,i/32000),sample(680,1,i/32000)) for i in range(64000))
        with tempfile.TemporaryDirectory() as tmp:
            webm=Path(tmp)/'output.webm'
            subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-f','s16le','-ac','2','-ar','32000','-i','pipe:0',
                            '-c:a','libvorbis',str(webm)],input=pcm,check=True,timeout=10)
            stats=read_output(webm,NATURAL)
        self.assertGreaterEqual(stats['longest']['title'],18)
        self.assertEqual((stats['longest']['background'],stats['longest']['chase']),(0,0))
