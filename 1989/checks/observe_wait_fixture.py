"""Only in the disposable emulator checkout, add the engine-thread wait observer."""
import argparse
import os
from pathlib import Path

HERE=Path(__file__).resolve().parent
J=HERE.parent/'performance-lab/android/src/app/buffer/n1989/game'

def prepare():
    assert os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and os.environ.get('TITLE_WAIT_COVERAGE')=='disposable-fixture'
    path=J/'StatsActivity.java';code=path.read_text();anchor='boolean handled=super.dispatchTouchEvent(event);';assert code.count(anchor)==1
    path.write_text(code.replace(anchor,anchor+'\n        if(traceFirstEnd && action==android.view.MotionEvent.ACTION_UP && !titleReady) TitleWait.afterTouch();'))
    target=J/'TitleWait.java';assert not target.exists();target.write_bytes((HERE/'fixtures/TitleWait.java.in').read_bytes())

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prepare',required=True,action='store_true');parser.parse_args();prepare()
