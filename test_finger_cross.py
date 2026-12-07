"""Tests for the finger-crossing check used by R. Run: python -m unittest test_finger_cross -v"""
import unittest

import gesture_utils as gu
import static_recognition as sr
from test_tip_contact import hand, comparison


def with_tips(index_x, middle_x):
    """Synthetic hand (palm length 1, palm axis along +y). Index tip (8) and middle tip (12)
    are moved sideways; the knuckles stay at x = -0.3 and 0.0."""
    pts = hand(0.0)
    pts[8] = dict(pts[8], x=index_x)
    pts[12] = dict(pts[12], x=middle_x)
    return pts


SETTINGS = {'enabled': True, 'maximum_ratio': 0.55}


class FingerCrossCheck(unittest.TestCase):
    def test_ratio_is_one_when_tips_keep_the_knuckle_order(self):
        self.assertAlmostEqual(sr.finger_cross_ratio(with_tips(-0.3, 0.0)), 1.0, places=6)

    def test_ratio_is_zero_when_the_tips_meet(self):
        self.assertAlmostEqual(sr.finger_cross_ratio(with_tips(-0.15, -0.15)), 0.0, places=6)

    def test_ratio_is_negative_when_crossed(self):
        self.assertLess(sr.finger_cross_ratio(with_tips(-0.1, -0.2)), 0.0)

    def test_mirrored_hand_gives_the_same_ratio(self):
        straight = with_tips(-0.3, 0.0)
        mirrored = [dict(p, x=-p['x']) for p in straight]
        self.assertAlmostEqual(sr.finger_cross_ratio(straight), sr.finger_cross_ratio(mirrored), places=6)

    def test_crossed_fingers_pass(self):
        r = sr.apply_finger_cross_check(with_tips(0.1, -0.1), comparison(), SETTINGS)
        self.assertTrue(r['cross_check_passed'])
        self.assertTrue(r['passed'])

    def test_uncrossed_fingers_fail_and_cap_the_score(self):
        r = sr.apply_finger_cross_check(with_tips(-0.3, 0.0), comparison(score=95), SETTINGS)
        self.assertFalse(r['cross_check_passed'])
        self.assertEqual(r['score'], 69)
        self.assertFalse(r['passed'])

    def test_a_failed_angle_score_still_fails(self):
        r = sr.apply_finger_cross_check(with_tips(0.1, -0.1), comparison(score=40), SETTINGS)
        self.assertFalse(r['passed'])

    def test_invalid_settings_are_rejected(self):
        for bad in ({'maximum_ratio': None}, {'maximum_ratio': True}, {'maximum_ratio': float('nan')},
                    {'maximum_ratio': 0.5, 'tip_landmarks': [8, 8]}, {'maximum_ratio': 0.5, 'base_landmarks': [5]}):
            settings = {'enabled': True}
            settings.update(bad)
            with self.assertRaises(gu.LandmarkError):
                sr.apply_finger_cross_check(with_tips(0.1, -0.1), comparison(), settings)

    def test_knuckles_too_close_cannot_be_measured(self):
        pts = with_tips(0.1, -0.1)
        pts[5] = dict(pts[5], x=pts[9]['x'])
        with self.assertRaises(gu.LandmarkError):
            sr.apply_finger_cross_check(pts, comparison(), SETTINGS)


class UncrossedCheck(unittest.TestCase):
    """Minimum ratio: the fingers must stay uncrossed (for U and V)."""
    MINIMUM = {'enabled': True, 'minimum_ratio': 0.5}

    def test_uncrossed_fingers_pass(self):
        r = sr.apply_finger_cross_check(with_tips(-0.3, 0.0), comparison(), self.MINIMUM)
        self.assertTrue(r['passed'])
        self.assertNotIn('cross_maximum_ratio', r)
        self.assertEqual(r['cross_minimum_ratio'], 0.5)

    def test_crossed_fingers_fail_and_cap_the_score(self):
        r = sr.apply_finger_cross_check(with_tips(0.1, -0.1), comparison(score=95), self.MINIMUM)
        self.assertFalse(r['passed'])
        self.assertEqual(r['score'], 69)

    def test_band_and_invalid_limits(self):
        band = {'enabled': True, 'minimum_ratio': 0.5, 'maximum_ratio': 1.5}
        self.assertTrue(sr.apply_finger_cross_check(with_tips(-0.3, 0.0), comparison(), band)['passed'])
        self.assertFalse(sr.apply_finger_cross_check(with_tips(-0.15, -0.15), comparison(), band)['passed'])
        for bad in ({'minimum_ratio': 2.0, 'maximum_ratio': 1.0}, {'minimum_ratio': True}, {}):
            with self.assertRaises(gu.LandmarkError):
                sr.apply_finger_cross_check(with_tips(-0.3, 0.0), comparison(), dict(enabled=True, **bad))
