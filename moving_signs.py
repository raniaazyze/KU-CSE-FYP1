"""Moving-sign (J, Z) scoring: DTW on the fingertip path plus a hand-shape check.

A moving letter is judged by two things: (1) the path drawn by one fingertip (pinky for J,
index for Z), compared with recorded reference paths using dynamic time warping, and
(2) the hand shape held during the motion (pinky-only for J, index-only for Z).
Profiles live in recognition/moving_profiles.json, keyed by sign name so they work
on every laptop regardless of local lesson IDs. All thresholds are tuned on development
recordings by tools/make_moving_profile.py and are provisional.
"""
import json
import math
from pathlib import Path

from gesture_utils import LandmarkError, dtw_distance, fingertip_distances, validate

MOVING_PROFILE_PATH = Path(__file__).resolve().parent / 'recognition' / 'moving_profiles.json'
RESAMPLE_POINTS = 32
STILL_TRIM = 0.2      # palm lengths a tip must travel before the motion counts as started
MIN_FRAMES = 6


def load_moving_profiles(path=MOVING_PROFILE_PATH):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {}
    if data.get('schema_version') != 1 or not isinstance(data.get('signs'), dict):
        raise ValueError('Unsupported moving_profiles.json format.')
    return data['signs']


def moving_profile_for(sign_name, path=MOVING_PROFILE_PATH):
    return load_moving_profiles(path).get(str(sign_name).strip().upper())


def _xy(point):
    return (point['x'], point['y']) if isinstance(point, dict) else (point[0], point[1])


def _xyz(point):
    return (point['x'], point['y'], point['z']) if isinstance(point, dict) else tuple(point[:3])


def tip_path(frames, tip):
    """Path of one fingertip in palm-length units, centred on its own average, with the
    still beginning and end trimmed, resampled to a fixed number of points.
    Returns (path, extent) where extent is the diagonal of the path's bounding box."""
    if not isinstance(frames, list) or len(frames) < MIN_FRAMES:
        raise LandmarkError(f'The motion needs at least {MIN_FRAMES} frames with a visible hand. Try again slowly.')
    palms, raw = [], []
    for frame in frames:
        values = validate(frame)
        # 3D palm length: the flat (x, y) length collapses when the hand tilts toward the camera.
        palms.append(math.dist(_xyz(values[0]), _xyz(values[9])))
        raw.append(_xy(values[tip]))
    palms.sort()
    palm = palms[len(palms) // 2]
    if palm < 1e-6:
        raise LandmarkError('Palm measurement is too small. Show your whole hand and try again.')
    pts = [(x / palm, y / palm) for x, y in raw]
    # Trim the still lead-in and tail so waiting before or after the sign does not count.
    def far(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1]) > STILL_TRIM
    first = next((i for i, p in enumerate(pts) if far(p, pts[0])), None)
    last = next((i for i in range(len(pts) - 1, -1, -1) if far(pts[i], pts[-1])), None)
    if first is None or last is None or last - first < 3:
        raise LandmarkError('No clear motion was detected. Make the whole movement, slowly, with your hand in view.')
    pts = pts[max(0, first - 1):min(len(pts), last + 2)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    extent = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    pts = [(x - cx, y - cy) for x, y in pts]
    return _resample(pts, RESAMPLE_POINTS), extent


def _resample(pts, n):
    if len(pts) == 1:
        return [pts[0]] * n
    out = []
    for k in range(n):
        pos = k * (len(pts) - 1) / (n - 1)
        i = min(int(pos), len(pts) - 2)
        t = pos - i
        out.append((pts[i][0] * (1 - t) + pts[i + 1][0] * t, pts[i][1] * (1 - t) + pts[i + 1][1] * t))
    return out


def shape_vector(frames):
    """Average of the five fingertip open/closed features over the motion."""
    vectors = [fingertip_distances(f) for f in frames]
    return [sum(v[k] for v in vectors) / len(vectors) for k in range(5)]


def path_distance(path_a, path_b):
    return dtw_distance([list(p) for p in path_a], [list(p) for p in path_b])


def compare_moving(frames, profile):
    """Score a recorded motion against a moving-sign profile. Returns the same keys the
    static analyzer uses (score, passed) plus the numbers behind the decision."""
    path, extent = tip_path(frames, profile['tip'])
    distance = min(path_distance(path, ref) for ref in profile['paths'])
    score = round(max(0, 100 - profile['slope'] * distance))
    threshold = profile['threshold']
    shape = shape_vector(frames)
    shape_distance = min(math.dist(shape, ref) for ref in profile['shapes'])
    shape_ok = shape_distance <= profile['shape_limit']
    extent_ok = profile['min_extent'] <= extent <= profile['max_extent']
    if not shape_ok or not extent_ok:
        score = min(score, math.ceil(threshold) - 1)
    return dict(method='moving-path', score=score, passed=score >= threshold and shape_ok and extent_ok,
                threshold=threshold, path_distance=distance, extent=extent,
                shape_distance=shape_distance, shape_limit=profile['shape_limit'],
                shape_ok=shape_ok, extent_ok=extent_ok, frames=len(frames))
