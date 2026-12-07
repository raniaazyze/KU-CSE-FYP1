import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "import config" works from tools/
import config, pymysql
conn = pymysql.connect(host=getattr(config, 'MYSQL_HOST', 'localhost'), user=config.MYSQL_USER,
                       password=getattr(config, 'MYSQL_PASSWORD', ''), database=config.MYSQL_DB, charset='utf8mb4')
cur = conn.cursor()
cur.execute("SELECT * FROM CATEGORIES")
print([d[0] for d in cur.description])
for row in cur.fetchall():
    print(row)
conn.close()
