"""Landings in a run_game_vr.py report: what happens when the swing hands the hero back to the game.

    python -B tools/analyze_landings.py <report.json> [...]

A landing is a swing sample where the swing stops owning the body on the ground (swing_samples owned 1 -> 0 with
grounded 1; zips, wall moves and the game's own moves hand over in the air and are counted apart). For each: the
speed the swing carried in (horizontal, and down), the game's speed in the next second, the stall (until the game
moves the body faster than 3 m/s again, or 1.5 s), and A (XInput 0x1000 in samples' pad_buttons): when it was
first pressed after touchdown and whether a jump followed (the body rising faster than 3 m/s within 0.6 s).

The three sample lists fill under different conditions, so they are matched by their qpc (10 MHz), never by
index (an index match put Oct 19's landings 1.1-1.25 s back, mid-swing). Pad samples carry a qpc from Oct 21
2026 on; in older reports the A columns are left out. Samples come about every 50 ms.

With LANDING ROLL on (reports from Oct 22 2026 on, include/spidy/landing_roll.hpp) a `roll` column says what
it did: `s` the game had the roll's forward stick at the hand-over, `c` the movement module saw the game's land
check for it, `f` it showed that check a younger Fall state (the swing chain had kept the game in its Fall over
6 s, which is the stop-dead hard impact), `H` the game made it a hard impact all the same; `-` none of it.
A landing that took the game's roll and run moves on at once: its stall is under 0.3 s.
"""
import bisect
import collections
import json
import math
import statistics
import sys

A = 0x1000
QPC = 1e7


def horizontal(v):
    return math.hypot(v[0], v[2])


WHY = ((2, 'no window'), (4, 'option off'), (8, 'not steering'), (16, 'calibrating'), (32, 'on a wall'),
       (64, 'own stick'), (128, 'walking'), (256, 'no way to send'))


def landings(report):
    swing, motion = report['swing_samples'], report['motion_samples']
    pads = [s for s in report.get('samples', []) if 'qpc' in s]
    motion_t = [m['qpc'] for m in motion]
    pad_t = [p['qpc'] for p in pads]
    out = []
    for i in range(1, len(swing)):
        if not (swing[i - 1]['owned'] == 1 and swing[i]['owned'] == 0):
            continue
        if not swing[i]['grounded']:
            out.append(None)  # handed over in the air
            continue
        t0 = swing[i]['qpc']
        # Until the swing owns the body again, at most 1.5 s.
        end = t0 + 1.5 * QPC
        for j in range(i + 1, len(swing)):
            if swing[j]['owned'] == 1:
                end = min(end, swing[j]['qpc'])
                break
        before = [swing[j] for j in range(max(0, i - 3), i)]
        carried = max(horizontal(s['velocity']) for s in before)
        down = max(-s['velocity'][1] for s in before)
        stall, after, rising = None, [], []
        for m in motion[bisect.bisect_right(motion_t, t0):bisect.bisect_right(motion_t, end)]:
            t = (m['qpc'] - t0) / QPC
            speed = horizontal(m['velocity'])
            if stall is None and speed > 3:
                stall = t
            if t <= 1:
                after.append(speed)
            rising.append((t, m['velocity'][1]))
        press = jumped = None
        if pads:
            for p in pads[bisect.bisect_right(pad_t, t0 - .2 * QPC):bisect.bisect_right(pad_t, end)]:
                if int(p.get('pad_buttons', '0x0'), 16) & A:
                    press = (p['qpc'] - t0) / QPC
                    break
            if press is not None:
                jumped = next((t for t, vy in rising if press <= t <= press + .6 and vy > 3), None)
        roll = None
        if swing[i].get('landing', 0) & 2:
            # The swing counts its hand-over in the step it lets go; the movement module counts the game's
            # land check, which runs in the steps around it.
            stick = swing[i].get('landing_sticks', 0) > swing[i - 1].get('landing_sticks', 0)
            near = motion[max(0, bisect.bisect_left(motion_t, t0 - .25 * QPC) - 1):
                          bisect.bisect_right(motion_t, t0 + .5 * QPC)]
            seen = {k: (near[-1].get(k, 0) - near[0].get(k, 0)) if near else 0
                    for k in ('landings', 'freshened', 'hard_impacts')}
            roll = (('s' if stick else '') + ('c' if seen['landings'] else '') + ('f' if seen['freshened'] else '')
                    + ('H' if seen['hard_impacts'] else '')) or '-'
            # What held the stick back (Data::landing >> 8, from Oct 22 2026's second build on).
            why = swing[i].get('landing', 0) >> 8
            if why and not why & 1:
                roll += ' (' + ','.join(name for bit, name in WHY if why & bit) + ')'
        out.append({'t': (t0 - swing[0]['qpc']) / QPC, 'carried': carried, 'down': down,
                    'stall': stall if stall is not None else (end - t0) / QPC, 'after': max(after, default=0),
                    'press': press, 'jumped': jumped, 'height': swing[i]['position'][1], 'pads': bool(pads),
                    'roll': roll})
    return out


def main(paths):
    every = []
    for path in paths:
        with open(path, encoding='utf-8') as f:
            found = landings(json.load(f))
        air = sum(l is None for l in found)
        found = [l for l in found if l is not None]
        every += found
        timed = found and found[0]['pads']
        rolls = any(l['roll'] is not None for l in found)
        print(f'{path}: {len(found)} landings ({air} handovers in the air left out)'
              + ('' if timed or not found else '; no pad times in this report, A left out'))
        print('    time  carried  down  stall  best in 1 s' + ('   A at  jumped' if timed else '') + '  height'
              + ('  roll' if rolls else ''))
        for l in found:
            row = f"  {l['t']:6.1f}  {l['carried']:6.1f}  {l['down']:5.1f}  {l['stall']:5.2f}  {l['after']:11.1f}"
            if timed:
                press = f"{l['press']:+.2f}" if l['press'] is not None else '    -'
                jumped = f"{l['jumped']:+.2f}" if l['jumped'] is not None else ('     no' if l['press'] is not None
                                                                                else '      -')
                row += f"  {press}  {jumped}"
            row += f"  {l['height']:6.1f}"
            if rolls:
                row += f"  {l['roll'] or ''}"
            print(row)
    fast = [l for l in every if l['carried'] > 10]
    if fast:
        print(f"\nLandings carried in faster than 10 m/s: {len(fast)}; carried median "
              f"{statistics.median(l['carried'] for l in fast):.1f} m/s; best speed in the next second median "
              f"{statistics.median(l['after'] for l in fast):.1f}; still for median "
              f"{statistics.median(l['stall'] for l in fast):.2f} s")
        pressed = [l for l in fast if l['press'] is not None]
        if pressed:
            print(f"A pressed: {len(pressed)}, a jump followed {sum(l['jumped'] is not None for l in pressed)}; "
                  f"pressed at median {statistics.median(l['press'] for l in pressed):+.2f} s")
        rolling = [l for l in fast if l['roll'] is not None]
        if rolling:
            moved = [l for l in rolling if l['stall'] < .3]
            print(f"Landing roll on: {len(rolling)}; the game kept moving (stall under 0.3 s) on {len(moved)}, "
                  f"stopped on {len(rolling) - len(moved)}; stick sent {sum('s' in l['roll'] for l in rolling)}, "
                  f"land check seen {sum('c' in l['roll'] for l in rolling)}, made younger "
                  f"{sum('f' in l['roll'] for l in rolling)}, hard impact anyway "
                  f"{sum('H' in l['roll'] for l in rolling)}")
        held = collections.Counter(part for l in rolling if '(' in l['roll']
                                   for part in l['roll'].split('(', 1)[1].rstrip(')').split(','))
        if held:
            print('Stick held back by: ' + ', '.join(f'{name} {n}' for name, n in held.most_common()))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
