"""Tests for moving-sign (J/Z) scoring. Run: python -m unittest test_moving_signs -v"""
import unittest
import moving_signs as ms
from gesture_utils import LandmarkError
from test_dtw_sequences import hand

TIP = 8


def frames_for(path, still=3):
    """Synthetic frames whose index tip follows `path` (palm length is exactly 1)."""
    out = []
    for x, y in [path[0]] * still + list(path) + [path[-1]] * still:
        f = hand(0.5)
        f[TIP]['x'], f[TIP]['y'] = x, y
        out.append(f)
    return out


def z_path(n=14, size=1.0):
    legs = [((0, 0), (size, 0)), ((size, 0), (0, size)), ((0, size), (size, size))]
    pts = []
    for (a, b) in legs:
        for k in range(n):
            t = k / n
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return pts


def line_path(n=30):
    return [(k * 0.05, 0.0) for k in range(n)]


def make_profile(paths, shapes=None):
    refs = [ms.tip_path(frames_for(p), TIP)[0] for p in paths]
    extent = [ms.tip_path(frames_for(p), TIP)[1] for p in paths]
    return dict(tip=TIP, slope=250, threshold=50, paths=refs,
                shapes=shapes or [ms.shape_vector(frames_for(paths[0]))], shape_limit=0.5,
                min_extent=min(extent) * 0.6, max_extent=max(extent) * 1.6)


class MovingSigns(unittest.TestCase):
    def test_same_path_scores_high(self):
        profile = make_profile([z_path()])
        result = ms.compare_moving(frames_for(z_path()), profile)
        self.assertTrue(result['passed'])
        self.assertGreaterEqual(result['score'], 90)

    def test_slower_attempt_still_passes(self):
        profile = make_profile([z_path(14)])
        result = ms.compare_moving(frames_for(z_path(24)), profile)
        self.assertTrue(result['passed'])

    def test_waiting_before_and_after_does_not_matter(self):
        profile = make_profile([z_path()])
        result = ms.compare_moving(frames_for(z_path(), still=12), profile)
        self.assertTrue(result['passed'])

    def test_wrong_path_fails(self):
        profile = make_profile([z_path()])
        result = ms.compare_moving(frames_for(line_path()), profile)
        self.assertFalse(result['passed'])

    def test_tiny_motion_fails_extent(self):
        profile = make_profile([z_path()])
        result = ms.compare_moving(frames_for(z_path(size=0.3)), profile)
        self.assertFalse(result['passed'])
        self.assertFalse(result['extent_ok'])

    def test_wrong_hand_shape_fails(self):
        profile = make_profile([z_path()], shapes=[[9, 9, 9, 9, 9]])
        result = ms.compare_moving(frames_for(z_path()), profile)
        self.assertFalse(result['shape_ok'])
        self.assertFalse(result['passed'])

    def test_no_motion_is_unscorable(self):
        with self.assertRaises(LandmarkError):
            ms.tip_path(frames_for([(0.5, 0.5)] * 10), TIP)

    def test_too_few_frames(self):
        with self.assertRaises(LandmarkError):
            ms.tip_path(frames_for(z_path())[:3], TIP)


if __name__ == '__main__':
    unittest.main()
