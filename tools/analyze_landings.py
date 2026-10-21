"""Landings in a run_game_vr.py report: what happens when the swing hands the hero back to the game.

    python -B tools/analyze_landings.py <report.json> [...]

A landing is a sample where the swing stops owning the body on the ground (swing_samples owned 1 -> 0 with
grounded 1; zips, wall moves and the game's own moves hand over in the air and are counted apart). For each: the
speed the swing carried in (horizontal, and down), the game's speed after, the stall (until the game moves the
body faster than 3 m/s again, or 1.5 s), and A (XInput 0x1000 in samples' pad_buttons): when it was first
pressed after touchdown and whether a jump followed (the game's body rising faster than 3 m/s within 0.6 s).
Samples come about every 50 ms, so times are good to about that.
"""
import json
import math
import statistics
import sys

A = 0x1000


def horizontal(v):
    return math.hypot(v[0], v[2])


def landings(report):
    swing, motion, frames = report['swing_samples'], report['motion_samples'], report['samples']
    n = min(len(swing), len(motion), len(frames))
    out = []
    for i in range(1, n):
        if not (swing[i - 1]['owned'] == 1 and swing[i]['owned'] == 0):
            continue
        if not swing[i]['grounded']:
            out.append(None)  # handed over in the air
            continue
        t0 = swing[i]['qpc']
        # What the swing carried in: its fastest of the last three samples it owned.
        before = [swing[j] for j in range(max(0, i - 3), i)]
        carried = max(horizontal(s['velocity']) for s in before)
        down = max(-s['velocity'][1] for s in before)
        stall = None
        after_speed = []
        press = jumped = None
        for j in range(i + 1, n):
            t = (swing[j]['qpc'] - t0) / 1e7
            if t > 1.5 or swing[j]['owned'] == 1:
                break
            if stall is None and horizontal(motion[j]['velocity']) > 3:
                stall = t
            if t <= 1:
                after_speed.append(horizontal(motion[j]['velocity']))
            buttons = int(frames[j].get('pad_buttons', '0x0'), 16)
            if press is None and buttons & A:
                press = t
            if press is not None and jumped is None and t - press <= .6 and motion[j]['velocity'][1] > 3:
                jumped = t
        out.append({'t': (t0 - swing[0]['qpc']) / 1e7, 'carried': carried, 'down': down,
                    'stall': stall if stall is not None else 1.5,
                    'after': max(after_speed) if after_speed else 0, 'press': press, 'jumped': jumped,
                    'height': motion[i]['position'][1]})
    return out


def main(paths):
    every = []
    for path in paths:
        with open(path, encoding='utf-8') as f:
            found = landings(json.load(f))
        air = sum(l is None for l in found)
        found = [l for l in found if l is not None]
        every += found
        print(f'{path}: {len(found)} landings ({air} handovers in the air left out)')
        print('    time  carried  down  stall  best after 1 s  A at   jumped   height')
        for l in found:
            press = f"{l['press']:+.2f}" if l['press'] is not None else '   -'
            jumped = f"{l['jumped']:+.2f}" if l['jumped'] is not None else ('  no' if l['press'] is not None else '   -')
            print(f"  {l['t']:6.1f}  {l['carried']:6.1f}  {l['down']:5.1f}  {l['stall']:5.2f}"
                  f"  {l['after']:13.1f}  {press}  {jumped}  {l['height']:6.1f}")
    fast = [l for l in every if l['carried'] > 10]
    if fast:
        pressed = [l for l in fast if l['press'] is not None]
        print(f"\nLandings carried in faster than 10 m/s: {len(fast)}; carried median "
              f"{statistics.median(l['carried'] for l in fast):.1f} m/s; best speed in the next second median "
              f"{statistics.median(l['after'] for l in fast):.1f}; still for median "
              f"{statistics.median(l['stall'] for l in fast):.2f} s")
        if pressed:
            print(f"A pressed within 1.5 s: {len(pressed)}, a jump followed {sum(l['jumped'] is not None for l in pressed)}"
                  f"; pressed at median {statistics.median(l['press'] for l in pressed):+.2f} s")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
