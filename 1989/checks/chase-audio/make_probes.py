"""Make two quiet, original and distinguishable WAVs. No game, network, codecs or samples needed."""
import argparse
from array import array
from pathlib import Path
import sys
import wave

RATE=22050
BEAT=RATE//2
SEQUENCES={'Lantern-Rise.wav':(330,440,660,None), 'Lantern-Fall.wav':(660,440,330,None)}

def samples(notes):
    out=array('h');duration=BEAT*3//4
    for hz in notes:
        for i in range(BEAT):
            if hz is None or i>=duration:
                out.append(0);continue
            phase=(i*hz)%RATE
            tri=RATE-4*abs(phase-RATE//2)
            # 25 ms attack, decay to zero, peak amplitude < 1/8 full scale.
            attack=min(i,RATE//40);decay=duration-i
            out.append(tri*3550*attack*decay//(RATE*(RATE//40)*duration))
    if sys.byteorder!='little':out.byteswap()
    return out.tobytes()

def write(out):
    out.mkdir(parents=True,exist_ok=True)
    for name,notes in SEQUENCES.items():
        with (out/name).open('xb') as file, wave.open(file,'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(samples(notes))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('new_output_folder',type=Path);write(p.parse_args().new_output_folder)
