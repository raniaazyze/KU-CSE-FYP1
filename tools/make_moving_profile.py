"""Build a moving-sign (J / Z) profile from recordings made on static/dtw_experiment.html.

Record on that page with the sign name set (J or Z): one reference, 5+ more "Correct motion"
attempts (vary speed and size a little) and 4+ "Wrong motion" attempts (the look-alikes:
a plain wave, the shape without the motion, the other letter). Export the JSON, then:

  python tools/make_moving_profile.py --sign Z --files experiments/data/Z_dtw_experiment.json
  python tools/make_moving_profile.py --sign Z --files ... --apply      # writes the profile

Preview is the default. The slope is chosen so the boundary between the worst correct attempt
and the best wrong one scores 50. Every number is tuned on the recordings you give it, so it
is provisional until checked on new recordings.
"""
import argparse
import json
import math
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import moving_signs as ms  # noqa: E402
from gesture_utils import LandmarkError  # noqa: E402

DEFAULT_TIPS = {'J': 20, 'Z': 8}


def load(files):
    correct, wrong = [], []
    for name in files:
        data = json.loads(Path(name).read_text(encoding='utf-8'))
        tag = Path(name).stem
        if data.get('reference'):
            correct.append((f'{tag}:reference', data['reference']['landmarks']))
        for i, t in enumerate(data.get('tests', []), 1):
            (correct if t.get('label') == 'correct' else wrong).append((f'{tag}:#{i}', t['landmarks']))
    return correct, wrong


def analyse(items, tip, rejected):
    out = []
    for label, frames in items:
        try:
            path, extent = ms.tip_path(frames, tip)
            out.append(dict(label=label, path=path, extent=extent, shape=ms.shape_vector(frames), frames=len(frames)))
        except LandmarkError as error:
            print(f'  unscorable {label}: {error}')
            rejected.append(label)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--sign', required=True, help='J or Z (any moving letter)')
    ap.add_argument('--files', nargs='+', required=True)
    ap.add_argument('--tip', type=int, help='landmark that draws the path (default J=20, Z=8)')
    ap.add_argument('--record-seconds', type=float, default=3.0)
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    sign = args.sign.strip().upper()
    tip = args.tip if args.tip is not None else DEFAULT_TIPS.get(sign)
    if tip is None:
        sys.exit('Give --tip for this sign.')
    correct_raw, wrong_raw = load(args.files)
    bad_correct, bad_wrong = [], []
    correct, wrong = analyse(correct_raw, tip, bad_correct), analyse(wrong_raw, tip, bad_wrong)
    if bad_wrong:
        print(f'  ({len(bad_wrong)} wrong recording(s) had no motion at all: the app rejects these automatically)')
    if bad_correct:
        print(f'  WARNING: {len(bad_correct)} correct recording(s) were unscorable and are left out')
    if len(correct) < 3:
        sys.exit(f'Need at least 3 usable correct recordings (reference + correct tests); have {len(correct)}.')

    def best(item, pool):
        return min(ms.path_distance(item['path'], o['path']) for o in pool)

    loo = [best(c, [o for o in correct if o is not c]) for c in correct]
    wrong_d = [best(w, correct) for w in wrong]
    worst_ok = max(loo)
    if wrong_d and min(wrong_d) > worst_ok:
        boundary = (worst_ok + min(wrong_d)) / 2
        status = 'separable'
    elif wrong_d:
        boundary = worst_ok * 1.1
        status = 'OVERLAP: some wrong attempts are as close as correct ones. Record more or change the wrong set.'
    else:
        boundary = worst_ok * 1.3
        status = 'no wrong attempts recorded: boundary is a guess'
    slope = round(50 / boundary, 2)
    shape_loo = [min(math.dist(c['shape'], o['shape']) for o in correct if o is not c) for c in correct]
    shape_limit = round(max(shape_loo) * 1.5 + 0.25, 3)
    extents = [c['extent'] for c in correct]
    profile = dict(tip=tip, slope=slope, threshold=50, record_seconds=args.record_seconds,
                   paths=[[[round(x, 4), round(y, 4)] for x, y in c['path']] for c in correct],
                   shapes=[[round(v, 4) for v in c['shape']] for c in correct], shape_limit=shape_limit,
                   min_extent=round(min(extents) * 0.7, 3), max_extent=round(max(extents) * 1.4, 3))

    print(f'Sign {sign}: tip landmark {tip}; {len(correct)} correct, {len(wrong)} wrong recordings')
    print(f'Correct (leave-one-out): path distance max {worst_ok:.3f}; shape distance max {max(shape_loo):.3f}')
    print(f'Wrong: path distance min {min(wrong_d):.3f}' if wrong_d else 'Wrong: none')
    print(f'Boundary distance {boundary:.3f} -> slope {slope}, threshold 50  [{status}]')
    print(f'Extent limits {profile["min_extent"]} to {profile["max_extent"]} (recorded extents {min(extents):.2f}-{max(extents):.2f}); shape limit {shape_limit}')
    print('\nPer-recording result with these settings (correct ones scored leave-one-out):')
    print(f'{"recording":32} {"kind":8} {"frames":>6} {"dist":>6} {"score":>5} {"shape":>6} {"extent":>6}  result')
    rows = [(c, 'correct', d, s) for c, d, s in zip(correct, loo, shape_loo)]
    for w, d in zip(wrong, wrong_d):
        rows.append((w, 'wrong', d, min(math.dist(w['shape'], c['shape']) for c in correct)))
    for item, kind, d, sd in rows:
        score = round(max(0, 100 - slope * d))
        ext_ok = profile['min_extent'] <= item['extent'] <= profile['max_extent']
        passed = score >= 50 and sd <= shape_limit and ext_ok
        bad = passed != (kind == 'correct')
        print(f'{item["label"][:32]:32} {kind:8} {item["frames"]:6} {d:6.3f} {score:5} {sd:6.3f} {item["extent"]:6.2f}  '
              f'{"PASS" if passed else "fail"}{"   <-- WRONG DECISION" if bad else ""}')

    if not args.apply:
        print('\nPreview only. Add --apply to write recognition/moving_profiles.json.')
        return
    target = ms.MOVING_PROFILE_PATH
    data = {'schema_version': 1, 'signs': {}}
    if target.exists():
        backup = ROOT / 'lesson_transfer_backups'
        backup.mkdir(exist_ok=True)
        shutil.copy2(target, backup / f'moving_profiles_{time.strftime("%Y%m%d_%H%M%S")}.json')
        data = json.loads(target.read_text(encoding='utf-8'))
    data['signs'][sign] = profile
    target.write_text(json.dumps(data, indent=1), encoding='utf-8')
    print(f'\nWrote {sign} to {target}. Restart python app.py.')


if __name__ == '__main__':
    main()
