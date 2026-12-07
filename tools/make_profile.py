"""Create or update a static recognition profile from a reference-experiment export.

Reads the JSON that the reference experiment page exports (five reference captures),
recomputes the mean of the ten joint angles with gesture_utils.average(), and adds a
profile entry to recognition/static_profiles.json in the same format as the existing
ones (angles method, slope 1, threshold 70 by default).

Run from the project root, inside the venv. It PREVIEWS by default; add --apply to write.
    python tools/make_profile.py experiment_F.json
    python tools/make_profile.py experiment_F.json --apply
    python tools/make_profile.py experiment_F.json --lesson-id 23 --apply
"""
import argparse
import json
import shutil
import sys
import math
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import gesture_utils as gu  # noqa: E402
import static_recognition as sr  # noqa: E402

PROFILE_PATH = ROOT / 'recognition' / 'static_profiles.json'
# Fingertip pairs for --tip-contact (MediaPipe tips: thumb 4, index 8, middle 12, ring 16, little 20).
TIP_PAIRS = {'thumb-index': (4, 8), 'thumb-middle': (4, 12), 'thumb-ring': (4, 16), 'thumb-little': (4, 20),
             # Crossed fingers (R): the middle fingertip lies over the index finger's middle joint.
             'middle-tip-index-pip': (12, 6), 'index-tip-middle-pip': (8, 10),
             # Reach of the index fingertip from the wrist (X: the hooked finger is held out, not tucked in).
             'wrist-index-tip': (0, 8),
             # Thumb tucked between the fingers (N): thumb tip stays close to the middle finger's base joint.
             'thumb-middle-base': (4, 9),
             # P rests the thumb on the middle finger's middle joint; Q holds it away (separates P from Q).
             'thumb-middle-pip': (4, 10)}
BACKUP_DIR = ROOT / 'lesson_transfer_backups'


def tip_gap(points, pair):
    """Gap between two fingertips in palm-length units (same measure the app uses)."""
    n = gu.normalize(points)
    return math.sqrt(sum((n[pair[0]][k] - n[pair[1]][k]) ** 2 for k in ('x', 'y', 'z')))


SPREAD_FEATURES = ('index_middle_gap', 'middle_ring_gap')


def spread_limits(refs, margin, features=SPREAD_FEATURES):
    """Lower limits for finger spread: smallest reference gap minus a provisional margin."""
    minima = {k: min(gu.hand_shape_features(r['landmarks'])[k] for r in refs) for k in features}
    limits = {k: v - margin for k, v in minima.items()}
    if any(v <= 0 for v in limits.values()):
        raise ValueError('Spread margin %.2f is larger than the smallest reference gap %s; '
                         'use a smaller --spread-margin.' % (margin, minima))
    return minima, limits


def build_entry(data, path, slope, threshold, hand_override=None, tip_contact=None, tip_margin=0.1,
                spread_check=False, spread_margin=0.05, spread_features=SPREAD_FEATURES,
                together_check=False, together_margin=0.1, tip_apart=None,
                cross_check=False, cross_margin=0.18):
    refs = data.get('references')
    if not isinstance(refs, list) or len(refs) != 5:
        raise ValueError('Expected exactly 5 reference captures in "references"; found %s.'
                         % (len(refs) if isinstance(refs, list) else 'none'))
    hands = {r.get('hand') for r in refs if r.get('hand')}
    hand = hand_override or (data.get('referenceHand') or (hands.pop() if len(hands) == 1 else None))
    if hand not in ('right', 'left'):
        raise ValueError('Could not tell whether the references are right or left hand.')
    if not hand_override and len({r.get('hand') for r in refs if r.get('hand')} - {hand}):
        raise ValueError('The five references mix right and left hands. Recapture them with one hand.')
    angles = gu.average([r['landmarks'] for r in refs], 'angles')['angles']
    if any(not 0 <= a <= 180 for a in angles) or len(angles) != 10:
        raise ValueError('Computed angles are invalid.')
    stored = (data.get('average') or {}).get('angles')
    if isinstance(stored, list) and len(stored) == 10:
        worst = max(abs(a - b) for a, b in zip(angles, stored))
        if worst > 0.5:
            raise ValueError('Recomputed angles differ from the file\'s own average by %.2f degrees; '
                             'the export may be inconsistent.' % worst)
    sign = (data.get('average') or {}).get('sign_name') or (data.get('original') or {}).get('sign_name')
    if not sign:
        raise ValueError('The export has no sign name.')
    entry = {
        'enabled': True,
        'sign_name': sign,
        'method': 'angles',
        'slope': slope,
        'threshold': threshold,
        'reference': {'angles': angles, 'reference_method': 'mean_joint_angles'},
        'reference_hand': hand,
        'capture_count': 5,
        'source': 'Five reference captures from %s' % path.name,
        'evaluation_scope': '%s-hand %s profile from five captures; not yet validated against '
                            'look-alike wrong poses.' % (hand.capitalize(), sign),
    }
    if tip_contact:
        pair = TIP_PAIRS[tip_contact]
        gaps = [tip_gap(r['landmarks'], pair) for r in refs]
        maximum = max(gaps)
        entry['tip_contact_check'] = {
            'enabled': True,
            'version': 1,
            'name': tip_contact.replace('-', '_') + '_tip_gap',
            'landmarks': list(pair),
            'upper_limit': maximum + tip_margin,
            'reference_maxima': maximum,
            'additive_margin': tip_margin,
            'construction': 'Largest %s tip gap across the five references plus a provisional margin, '
                            'in palm-length units.' % tip_contact,
            'validation_scope': 'Limit built from the five references only; fresh-data evaluation pending.',
        }
    if tip_apart:
        if tip_contact:
            raise ValueError('Use either --tip-contact or --tip-apart, not both.')
        pair = TIP_PAIRS[tip_apart]
        gaps = [tip_gap(r['landmarks'], pair) for r in refs]
        minimum = min(gaps)
        lower = minimum - tip_margin
        if lower <= 0:
            raise ValueError('Margin %.2f is larger than the smallest reference gap %.3f; '
                             'use a smaller --tip-margin.' % (tip_margin, minimum))
        entry['tip_contact_check'] = {
            'enabled': True,
            'version': 1,
            'name': tip_apart.replace('-', '_') + '_tip_gap',
            'landmarks': list(pair),
            'lower_limit': lower,
            'reference_minima': minimum,
            'additive_margin': tip_margin,
            'construction': 'Smallest %s tip gap across the five references minus a provisional margin, '
                            'in palm-length units (the tips must stay apart).' % tip_apart,
            'validation_scope': 'Limit built from the five references only; fresh-data evaluation pending.',
        }
    if cross_check:
        ratios = [sr.finger_cross_ratio(r['landmarks']) for r in refs]
        entry['finger_cross_check'] = {
            'enabled': True,
            'version': 1,
            'tip_landmarks': [8, 12],
            'base_landmarks': [5, 9],
            'additive_margin': cross_margin,
            'validation_scope': 'Limit built from the five references only; checked on development tests, '
                                'fresh-data evaluation pending.',
        }
        note = ('Index/middle fingertip separation divided by knuckle separation, measured across the palm. '
                'About +1 uncrossed, about 0 when the tips meet, negative when crossed. ')
        if cross_check == 'uncrossed':
            low = min(ratios)
            entry['finger_cross_check'].update(
                minimum_ratio=low - cross_margin, reference_minima=low,
                construction=note + 'Smallest value across the five references minus a provisional margin.')
        else:
            high = max(ratios)
            entry['finger_cross_check'].update(
                maximum_ratio=high + cross_margin, reference_maxima=high,
                construction=note + 'Largest value across the five references plus a provisional margin.')
    if spread_check:
        minima, limits = spread_limits(refs, spread_margin, spread_features)
        entry['shape_checks'] = {
            'enabled': True,
            'version': 3,
            'lower_limits': limits,
            'reference_extrema': {k + '_min': v for k, v in minima.items()},
            'additive_margins': {k + '_lower': spread_margin for k in spread_features},
            'construction': 'Smallest index-middle and middle-ring fingertip gap across the five references '
                            'minus a provisional margin, in wrist-to-middle-MCP (palm) units.',
            'validation_scope': 'Limits built from the five references only; fresh-data evaluation pending.',
        }
    if together_check:
        maxima = {'index_middle_gap': max(gu.hand_shape_features(r['landmarks'])['index_middle_gap'] for r in refs)}
        uppers = {k: v + together_margin for k, v in maxima.items()}
        checks = entry.setdefault('shape_checks', {
            'enabled': True, 'version': 3,
            'validation_scope': 'Limits built from the five references only; fresh-data evaluation pending.'})
        checks['upper_limits'] = uppers
        checks['reference_maxima'] = {k + '_max': v for k, v in maxima.items()}
        checks['additive_margins_upper'] = {k + '_upper': together_margin for k in maxima}
        checks['construction_upper'] = ('Largest index-middle fingertip gap across the five references plus a '
                                        'provisional margin, in palm units (keeps the two fingers together).')
    return entry


def db_sign_name(lesson_id):
    """Best effort: the sign name this lesson has in the local database, or None."""
    try:
        import config, pymysql
        conn = pymysql.connect(host=getattr(config, 'MYSQL_HOST', 'localhost'), user=config.MYSQL_USER,
                               password=getattr(config, 'MYSQL_PASSWORD', ''), database=config.MYSQL_DB,
                               charset='utf8mb4')
        try:
            cur = conn.cursor()
            cur.execute('SELECT sign_name FROM LESSONS WHERE lesson_id = %s', (lesson_id,))
            row = cur.fetchone()
            return row[0] if row else ''
        finally:
            conn.close()
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+', type=Path)
    ap.add_argument('--lesson-id', type=int, help='Override the lesson ID stored in the export.')
    ap.add_argument('--hand', choices=('right', 'left'), help='Override the hand recorded in the file, '
                    'for example if the page labelled your right hand as left.')
    ap.add_argument('--tip-contact', choices=sorted(TIP_PAIRS),
                    help='Also require these two fingertips to touch (for example thumb-index for F).')
    ap.add_argument('--cross-check', nargs='?', const='crossed', choices=('crossed', 'uncrossed'),
                    help='Finger crossing check on index and middle: "crossed" (the default if no value is '
                         'given) for R, "uncrossed" for U and V.')
    ap.add_argument('--cross-margin', type=float, default=0.18,
                    help='Margin added to the largest reference crossing ratio (default 0.18).')
    ap.add_argument('--tip-apart', choices=sorted(TIP_PAIRS),
                    help='Require these two fingertips to stay APART (lower limit), for example thumb-middle for T.')
    ap.add_argument('--tip-margin', type=float, default=0.1,
                    help='Margin added to the largest reference tip gap (palm lengths, default 0.1).')
    ap.add_argument('--spread-check', action='store_true',
                    help='Also require the fingers to stay spread (for W, V, 4 ...): lower limits on the '
                         'index-middle and middle-ring fingertip gaps.')
    ap.add_argument('--spread-margin', type=float, default=0.05,
                    help='Margin subtracted from the smallest reference gap (palm lengths, default 0.05).')
    ap.add_argument('--spread-features', nargs='+', choices=SPREAD_FEATURES, default=list(SPREAD_FEATURES),
                    help='Which gaps the spread check uses (default both; use index_middle_gap for V).')
    ap.add_argument('--together-check', action='store_true',
                    help='Require the index and middle fingers to stay together (for U): upper limit on the '
                         'index-middle fingertip gap.')
    ap.add_argument('--together-margin', type=float, default=0.1,
                    help='Margin added to the largest reference index-middle gap (palm lengths, default 0.1).')
    ap.add_argument('--slope', type=float, default=1)
    ap.add_argument('--threshold', type=float, default=70)
    ap.add_argument('--overwrite', action='store_true', help='Replace an existing profile for that lesson.')
    ap.add_argument('--no-db-check', action='store_true')
    ap.add_argument('--apply', action='store_true', help='Write changes. Without this, only preview.')
    args = ap.parse_args()
    if len(args.files) > 1 and args.lesson_id is not None:
        sys.exit('--lesson-id can only be used with one file.')

    document = json.loads(PROFILE_PATH.read_text(encoding='utf-8'))
    if document.get('schema_version') != 1 or not isinstance(document.get('lessons'), dict):
        sys.exit('Unexpected recognition/static_profiles.json format; nothing changed.')

    planned, problems, datas = [], [], {}
    for path in args.files:
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            lesson_id = args.lesson_id if args.lesson_id is not None else data.get('lesson_id')
            if not isinstance(lesson_id, int):
                raise ValueError('No lesson_id in the file; pass --lesson-id.')
            entry = build_entry(data, path, args.slope, args.threshold, args.hand, args.tip_contact, args.tip_margin,
                                args.spread_check, args.spread_margin, tuple(args.spread_features),
                                args.together_check, args.together_margin, args.tip_apart,
                                args.cross_check or False, args.cross_margin)
            datas[lesson_id] = data
            if not args.no_db_check:
                local = db_sign_name(lesson_id)
                if local is None:
                    print('  note: could not check the database for lesson %d (continuing).' % lesson_id)
                elif local != entry['sign_name']:
                    raise ValueError('Lesson %d is "%s" in your database but the file is for "%s". '
                                     'Check the lesson ID.' % (lesson_id, local or '(missing)', entry['sign_name']))
            existing = document['lessons'].get(str(lesson_id))
            if existing and not args.overwrite:
                raise ValueError('Lesson %d already has a profile (sign "%s"). Use --overwrite to replace it.'
                                 % (lesson_id, existing.get('sign_name')))
            planned.append((lesson_id, entry, 'UPDATE' if existing else 'ADD'))
        except (ValueError, KeyError, gu.LandmarkError, json.JSONDecodeError, OSError) as exc:
            problems.append('%s: %s' % (path.name, exc))

    for lesson_id, entry, action in planned:
        print('%s lesson %d  sign %s  hand %s  slope %g  threshold %g'
              % (action, lesson_id, entry['sign_name'], entry['reference_hand'], entry['slope'], entry['threshold']))
        print('    angles: ' + ', '.join('%.0f' % a for a in entry['reference']['angles']))
        fc = entry.get('finger_cross_check')
        if fc:
            if 'maximum_ratio' in fc:
                print('    finger cross ratio: reference max %.3f + margin %.2f -> maximum %.3f'
                      % (fc['reference_maxima'], fc['additive_margin'], fc['maximum_ratio']))
            else:
                print('    finger cross ratio: reference min %.3f - margin %.2f -> minimum %.3f'
                      % (fc['reference_minima'], fc['additive_margin'], fc['minimum_ratio']))
        tc = entry.get('tip_contact_check')
        if tc and 'upper_limit' in tc:
            print('    tip contact %s: reference max gap %.3f + margin %.2f -> upper limit %.3f'
                  % (tc['name'], tc['reference_maxima'], tc['additive_margin'], tc['upper_limit']))
        elif tc:
            print('    tip apart %s: reference min gap %.3f - margin %.2f -> lower limit %.3f'
                  % (tc['name'], tc['reference_minima'], tc['additive_margin'], tc['lower_limit']))
        tests = datas[lesson_id].get('tests', [])
        if tests:
            print('    angle-only test scores (pass = score >= %g; worst = finger with the largest error):' % entry['threshold'])
            for i, t in enumerate(tests, 1):
                try:
                    r = gu.compare(t['landmarks'], entry['reference'], 'angles', entry['slope'], entry['threshold'])
                except (KeyError, gu.LandmarkError):
                    continue
                worst = max(r['finger_errors'], key=r['finger_errors'].get)
                tc = entry.get('tip_contact_check')
                extra, final = '', r['passed']
                if fc:
                    try:
                        ratio = sr.finger_cross_ratio(t['landmarks'])
                    except gu.LandmarkError:
                        ratio = float('nan')
                    ok = (ratio <= fc.get('maximum_ratio', float('inf'))
                          and ratio >= fc.get('minimum_ratio', float('-inf')))
                    extra += '  cross %.2f%s' % (ratio, '' if ok else ' *')
                    final = final and ok
                if tc:
                    gap = tip_gap(t['landmarks'], tuple(tc['landmarks']))
                    ok = gap <= tc.get('upper_limit', float('inf')) and gap >= tc.get('lower_limit', 0)
                    extra = '  gap %.3f%s' % (gap, '' if ok else ' *')
                    final = final and ok
                print('      #%-3d %-9s %-6s %3d %-4s worst %-6s%s%s'
                      % (i, t.get('label', '?'), t.get('hand', '?'), r['score'],
                         'PASS' if r['passed'] else 'fail', worst, extra,
                         ('  => FINAL ' + ('PASS' if final else 'fail')) if (tc or fc) else ''))
        sc = entry.get('shape_checks')
        if sc:
            low, up = sc.get('lower_limits', {}), sc.get('upper_limits', {})
            if low:
                print('    spread check lower limits: ' + ', '.join('%s %.3f' % kv for kv in low.items()))
            if up:
                print('    together check upper limits: ' + ', '.join('%s %.3f' % kv for kv in up.items()))
            print('    saved tests (gap values; * = would fail the spread check):')
            for i, t in enumerate(datas[lesson_id].get('tests', []), 1):
                try:
                    f = gu.hand_shape_features(t['landmarks'])
                except (KeyError, gu.LandmarkError):
                    continue
                bad = (any(f[k] < v for k, v in low.items()) or any(f[k] > v for k, v in up.items()))
                print('      #%-3d %-8s %-6s im %.3f  mr %.3f %s'
                      % (i, t.get('label', '?'), t.get('hand', '?'), f['index_middle_gap'], f['middle_ring_gap'],
                         '*' if bad else ''))
    for p in problems:
        print('PROBLEM ' + p)
    if problems:
        sys.exit('Nothing was written because of the problems above.')
    if not args.apply:
        print('PREVIEW ONLY: nothing changed. Repeat with --apply to write.')
        return
    BACKUP_DIR.mkdir(exist_ok=True)
    backup = BACKUP_DIR / ('static_profiles_%s.json' % time.strftime('%Y%m%d_%H%M%S'))
    shutil.copy2(PROFILE_PATH, backup)
    for lesson_id, entry, _ in planned:
        document['lessons'][str(lesson_id)] = entry
    PROFILE_PATH.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Written. Backup of the old file: %s' % backup.name)


if __name__ == '__main__':
    main()
