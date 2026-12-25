"""Optional, local Performance Stats trial on ONE USB-connected phone. No root, upload or APK installation."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import time

from metrics import summarize

GAME = 'app.buffer.n1989.grannylegacy.modded'
ORDER = ('A1', 'B1', 'B2', 'A2')


def adb(*args):
    return subprocess.check_output(['adb', '-d', *args], timeout=30, text=True).strip()


def shell(*args):
    return adb('shell', shlex.join(args))


def observations(battery, thermal):
    def number(pattern, text):
        m = re.search(pattern, text, flags=re.M | re.I)
        return int(m[1]) if m else None
    temp = number(r'^\s*temperature:\s*(-?\d+)\s*$', battery)
    return dict(batteryC=temp/10 if temp is not None else None,
                power={k.lower(): v.lower() == 'true' for k, v in re.findall(
                    r'^\s*(AC|USB|Wireless|Dock) powered:\s*(true|false)\s*$', battery, flags=re.M | re.I)},
                thermalStatus=number(r'^\s*Thermal Status:\s*([0-6])\s*$', thermal))


def sensors():
    obs = observations(shell('dumpsys', 'battery'), shell('dumpsys', 'thermalservice'))
    if obs['thermalStatus'] is not None and obs['thermalStatus'] >= 3:
        raise RuntimeError('Android reports severe thermal stress. Stop and let the phone cool.')
    return obs


def frame_log(pid):
    # No logcat -c. Only accept the numeric batches of this game process and this one log tag.
    text = adb('logcat', '-d', '-v', 'raw', '--pid', pid, 'RotoBench:D', '*:S')
    return [int(s) for line in text.splitlines() if re.fullmatch(r'(?:\d{8,}\s*)+', line.strip()) for s in line.split()]


def window(before, after):
    if not before or after.count(before[-1]) != 1:
        raise ValueError('No common frame boundary; tracing is off, the game restarted or the log rotated.')
    stamps = after[after.index(before[-1]):]
    stats = summarize(stamps)  # Also refuses too few timestamps, backward time or no settled window.
    if not 19 <= stats['seconds'] <= 32:
        raise ValueError('Incomplete 24-second frame window. Do not use this take.')
    return stamps, stats


def verify_profile(take):
    package = shell('pm', 'path', GAME)
    if not re.fullmatch(r'package:/data/app/[^\s]+/base\.apk', package):
        raise ValueError('Need the default 1989-signed game installed in one base APK.')
    data = shell('unzip', '-p', package.removeprefix('package:'), 'assets/1989-game.properties').splitlines()
    expected = 'optimized=' + ('true' if take.startswith('B') else 'false')
    if expected not in data or 'meter=true' not in data:
        raise ValueError('The installed game does not match this take. Check Performance Stats and GO, then re-sign.')
    focus = re.search(r'mCurrentFocus=Window\{[^\n}]*? ([\w.]+)/', shell('dumpsys', 'window', 'displays'))
    if not focus:
        focus = re.search(r'(?:topResumedActivity|mResumedActivity)[^\n}]*? ([\w.]+)/', shell('dumpsys', 'activity', 'activities'))
    if not focus or focus[1] != GAME:
        raise ValueError('The signed game must be in the foreground, in Day 1 gameplay.')
    pid = shell('pidof', GAME)
    if not re.fullmatch(r'[1-9]\d*', pid):
        raise ValueError('No single running game process')
    return pid


def session(folder, limit):
    if shell('getprop', 'ro.kernel.qemu') == '1' or adb('get-state') != 'device':
        raise ValueError('This trial needs one authorized physical USB device, not an emulator.')
    before_tag = shell('getprop', 'log.tag.RotoBench'); caption = f'FPS Limit ({limit})'
    folder.mkdir(parents=True, exist_ok=False)
    instructions = ('Turn GO off; sign and install the game update.', 'Turn GO on; sign and install the update.',
                    'Keep GO on; cold-launch the same installed game without signing again.', 'Turn GO off; sign and install the update to restore stock graphics.')
    totals = {'A': [0, 0], 'B': [0, 0]}
    power = previous_pid = None
    print('Keep the same phone, power source, brightness, game settings and scene. Stop on a thermal warning.')
    try:
        shell('setprop', 'log.tag.RotoBench', 'DEBUG')
        for take, instruction in zip(ORDER, instructions):
            print(f'\n{take}: {instruction} Keep Performance Stats on. Start with the phone cool.\n'
                  f'Cold-launch the game, check {caption} in Visuals, then enter the same Day 1 view and hold still.')
            if input('At the HUD, type the exact caption you saw: ').strip() != caption:
                raise ValueError('Different FPS setting; stopping without an A/B claim.')
            pid = verify_profile(take); start = sensors()
            if pid == previous_pid:
                raise ValueError('Expected a cold game process for each take.')
            if power is not None and power != start['power']:
                raise ValueError('Charging state changed between takes.')
            power, previous_pid = start['power'], pid
            time.sleep(4)
            mark = frame_log(pid)
            if not mark:
                raise ValueError('No Stats trace. Cold-launch the 26.17+ signed game after the tag is enabled.')
            time.sleep(12); mid = sensors(); time.sleep(12)
            stamps, stats = window(mark, frame_log(pid)); end = sensors()
            if verify_profile(take) != pid or not start['power'] == mid['power'] == end['power']:
                raise ValueError('Game process, focus or power source changed during the take.')
            record = dict(take=take, limit=caption, limitCheck='user-confirmed caption', profile=take.startswith('B'),
                          sensors=[start, mid, end], timestamps=stamps, frames=stats)
            (folder/(take+'.json')).write_text(json.dumps(record, indent=2)+'\n')
            count = totals[take[0]]; count[0] += len(stamps)-1; count[1] += stamps[-1]-stamps[0]
            print(f"{stats['fps']:.2f} FPS; p95 {stats['p95Ms']:.2f} ms. Battery °C: {start['batteryC']} → {end['batteryC']}. Saved {take}.")
    finally:
        shell('setprop', 'log.tag.RotoBench', before_tag)
    off, on = [n*1e9/t for n, t in totals.values()]
    message = f'{caption} (not uncapped): off {off:.2f} FPS; on {on:.2f} FPS ({100*(on/off-1):+.1f}%).'
    (folder/'result.txt').write_text(message+'\nBattery temperature is not SoC temperature. Physical touch latency was not measured.\n')
    print(message + " Close and reopen the game to stop the diagnostic trace.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_folder', type=Path, help='Local output folder; must not already exist')
    parser.add_argument('--limit', choices=('30','60','90','120','144'), default='144', help='Same stock numeric limit for all four takes')
    args = parser.parse_args()
    try:
        session(args.new_folder, args.limit)
    except (KeyboardInterrupt, EOFError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Trial stopped: {error}. No completed comparison.\n')
