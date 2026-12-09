"""Delete every lesson in ONE category, with a backup. Preview by default.

  python tools/delete_category_lessons.py --category 지문자            # preview
  python tools/delete_category_lessons.py --category 지문자 --apply    # backup, then delete
  python tools/delete_category_lessons.py --category 일상 --drop-category --apply
                                                                       # also remove the category

The category name must match exactly, so "지문자" never touches "ASL · 지문자".
Stop python app.py before --apply. Deletes the lessons, their gesture rows and their
user progress, the same rows the Admin Delete button removes.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402
import pymysql  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--category', required=True, help='exact category name, e.g. 지문자')
    ap.add_argument('--drop-category', action='store_true',
                    help='also delete the (then empty) category row itself')
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    conn = pymysql.connect(host=getattr(config, 'MYSQL_HOST', 'localhost'), user=config.MYSQL_USER,
                           password=getattr(config, 'MYSQL_PASSWORD', ''), database=config.MYSQL_DB,
                           charset='utf8mb4')
    cur = conn.cursor()
    cur.execute("""SELECT l.lesson_id, l.sign_name FROM LESSONS l
                   JOIN CATEGORIES c ON c.category_id = l.category_id
                   WHERE c.name = %s ORDER BY l.lesson_id""", (args.category,))
    lessons = cur.fetchall()
    if not lessons:
        print(f'No lessons in category "{args.category}". Nothing to do.')
        if args.drop_category and args.apply:
            cur.execute('DELETE FROM CATEGORIES WHERE name = %s', (args.category,))
            conn.commit()
            print(f'Category row "{args.category}" removed ({cur.rowcount} row).')
        return
    ids = [row[0] for row in lessons]
    print(f'Category "{args.category}": {len(ids)} lessons')
    for lesson_id, name in lessons:
        print(f'  {lesson_id}\t{name}')
    marks = ','.join(['%s'] * len(ids))
    cur.execute(f'SELECT COUNT(*) FROM USER_PROGRESS WHERE lesson_id IN ({marks})', ids)
    print(f'User progress rows that would go with them: {cur.fetchone()[0]}')
    if not args.apply:
        print('\nPreview only. Add --apply to back up and delete these lessons.')
        return

    backup = {}
    for table in ('LESSONS', 'GESTURE_DATA', 'USER_PROGRESS'):
        cur.execute(f'SELECT * FROM {table} WHERE lesson_id IN ({marks})', ids)
        columns = [d[0] for d in cur.description]
        backup[table] = [dict(zip(columns, [str(v) if v is not None else None for v in row]))
                         for row in cur.fetchall()]
    folder = ROOT / 'lesson_transfer_backups'
    folder.mkdir(exist_ok=True)
    path = folder / f'deleted_{args.category}_{time.strftime("%Y%m%dT%H%M%S")}.json'
    path.write_text(json.dumps(backup, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'Backup written: {path}')

    cur.execute(f'DELETE FROM USER_PROGRESS WHERE lesson_id IN ({marks})', ids)
    cur.execute(f'DELETE FROM GESTURE_DATA WHERE lesson_id IN ({marks})', ids)
    cur.execute(f'DELETE FROM LESSONS WHERE lesson_id IN ({marks})', ids)
    if args.drop_category:
        cur.execute('DELETE FROM CATEGORIES WHERE name = %s', (args.category,))
        print(f'Category row "{args.category}" removed.')
    conn.commit()
    print(f'DELETED {len(ids)} lessons from "{args.category}". Restart python app.py.')


if __name__ == '__main__':
    main()
