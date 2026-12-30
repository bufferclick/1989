"""Same-process title handoffs. A scene receipt cannot pass a Play or Shop frame matcher."""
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


def native_handoff(lines):
    # No requirement for the one-shot activation animation on this path. A
    # surface resize may invalidate a Locate before Confirm. Never accept a
    # timeout, a Stats route, or a touch delivered before the strip was removed.
    order = ['Native title located','Native title confirmed','Play branch signalled','Play branch ready','First native touch']
    events = [s for s in lines if s in order or s == 'Fail open without Play signal' or s.startswith('Focused title output ')]
    assert events[-5:] == order and all(s == order[0] for s in events[:-5]), ('Incomplete native first touch', events)
    return order


def read(r, pid, *, native=False):
    assert re.fullmatch(r'[1-9]\d*', pid) and r.base.foreground()==r.COPY and r.shell('pidof',r.COPY)==pid
    trace = r.adb('logcat','-d','--pid',pid,'-v','raw','RotoStartup:D','*:S').splitlines()
    return dict(pid=int(pid),events=native_handoff(trace)) if native else producer_handoff(trace)
