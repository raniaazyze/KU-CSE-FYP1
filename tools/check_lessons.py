import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "import config" works from tools/
import config, pymysql
conn = pymysql.connect(host=getattr(config, 'MYSQL_HOST', 'localhost'),
                       user=config.MYSQL_USER,
                       password=getattr(config, 'MYSQL_PASSWORD', ''),
                       database=config.MYSQL_DB, charset='utf8mb4')
cur = conn.cursor()
cur.execute("""SELECT c.name, l.lesson_id, l.sign_name, COUNT(g.lesson_id)
               FROM LESSONS l JOIN CATEGORIES c ON c.category_id = l.category_id
               LEFT JOIN GESTURE_DATA g ON g.lesson_id = l.lesson_id
               GROUP BY c.name, l.lesson_id, l.sign_name
               ORDER BY c.name, l.sign_name""")
for row in cur.fetchall():
    print(row)
conn.close()
