import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
import lesson_transfer as lt  # noqa: E402

FIELDS = lt.FIELDS


def bundle(sign):
    lesson = {'sign_name': sign, 'difficulty': 'hard', 'video_url': None, 'image_url': None,
              'description': 'd', 'hint': 'h'}
    return {'format': 'fyp-static-lesson', 'version': 1, 'kind': 'moving',
            'identity': {'language': 'ASL', 'category': 'Fingerspelling', 'sign_name': sign},
            'category_description': 'x', 'lesson': lesson, 'assets': []}


class FakeCursor:
    def __init__(self, row):
        self.row, self.last = row, None

    def execute(self, sql, params=None):
        self.last = sql

    def fetchall(self):
        return [self.row] if 'FROM LESSONS' in (self.last or '') else []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, row):
        self.row = row

    def cursor(self):
        return FakeCursor(self.row)


class MovingBundleTests(unittest.TestCase):
    def test_moving_bundle_needs_no_static_reference(self):
        for sign in ('J', 'Z'):
            self.assertIs(lt.validate_bundle(bundle(sign))['kind'], 'moving')

    def test_unknown_moving_sign_is_rejected(self):
        with self.assertRaises(ValueError):
            lt.validate_bundle(bundle('Q'))

    def test_export_of_moving_lesson_writes_bundle_without_gesture(self):
        import json, tempfile
        row = ('J', 'hard', None, None, 'desc', 'hint', 'Fingerspelling', 'cat')
        with tempfile.TemporaryDirectory() as out:
            lt.export_lessons(FakeConnection(row), [49], 'ASL', out)
            files = list(Path(out).glob('ASL__J__*.json'))
            self.assertEqual(len(files), 1)
            data = json.loads(files[0].read_text(encoding='utf-8'))
            self.assertEqual(data['kind'], 'moving')
            self.assertNotIn('gesture', data)


if __name__ == '__main__':
    unittest.main()
