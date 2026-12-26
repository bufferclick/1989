"""Compare the normal last Start tap through the enabled HUD, not a faster-looking camera alone."""
import json,os,sys
from pathlib import Path
def run():
    here=Path(__file__).resolve().parents[1];sys.path[:0]=[str(here/'title-build/ci'),str(here/'mod-studio/ci'),str(here/'mod-studio/tools'),str(here/'wake-lab')]
    import device_test as base
    from wake_video import measure_gameplay
    from compare_video import analyze
    from read_wake import verify_clips

    root=Path(os.environ['RUNNER_TEMP']);out=root/'day-comparison';out.mkdir();base.OUT=out;stock=root/'granny-legacy-v1.3.3.apk';candidate=root/'timing-test.apk';base.install_stock(stock)
    c=base.identity(candidate);assert c['package']==base.COPY and c['signerSha256']!=[base.CERT];verify_clips(stock,candidate,False)
    assert 'Success' in base.adb('install',candidate,timeout=180);results={}
    for label,pkg in [('stock',base.GAME),('clock',c['package'])]:
        base.title(pkg,label+'-title.png');s=measure_gameplay(pkg,out,label);results[label]={**s,**analyze(out/s['recording'])};print('::notice title=Measured '+label+'::'+json.dumps(results[label],separators=(',',':')),flush=True)
    assert base.foreground()==c['package']
    (out/'timings.json').write_text(json.dumps(results,indent=2)+'\n')
    # Scene loading is noisy. Gate on the Day 1 -> actual joystick interval in the
    # recordings; measure_gameplay also requires a working pause control in both.
    assert results['clock']['secondsDayToHUD'] < 0.8 * results['stock']['secondsDayToHUD'], 'The clock did not materially shorten the playable handoff.'

if __name__=='__main__':
    import traceback
    try:run()
    except Exception:
        print('::error title=Game clock device check::'+(' | '.join(traceback.format_exc(limit=8).splitlines())[-3200:]).replace('%','%25'),flush=True);raise
