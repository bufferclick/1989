"""Disposable-device receipt for the Stats display handoff. Counters cannot pass Play."""
import re


def producer_handoff(lines):
    pattern = r'Focused title output (\d{1,20}) (\d{1,20}) (\d{1,20})'
    keys = {'Native Play branch active', 'Play branch signalled', 'Play branch ready', 'Fail open without Play signal'}
    events = [s for s in lines if s in keys or s.startswith('Focused title output ')]
    assert len(events) == 4 and events[0] == 'Native Play branch active' and events[2:] == [
        'Play branch signalled', 'Play branch ready'], ('Missing or ambiguous first Stats handoff', events)
    match = re.fullmatch(pattern, events[1]); assert match, 'No focused producer/scene reply'
    first, asked, following = map(int, match.groups())
    assert 0 < first < asked < following, 'Replayed or out-of-order game buffers'
    return dict(first=first, asked=asked, afterReply=following)


def read(r, pid):
    assert re.fullmatch(r'[1-9]\d*', pid) and r.base.foreground()==r.COPY and r.shell('pidof',r.COPY)==pid
    trace = r.adb('logcat','-d','--pid',pid,'-v','raw','RotoStartup:D','*:S')
    return producer_handoff(trace.splitlines())
