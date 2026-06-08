import sqlite3
import os
from datetime import datetime

db_path = os.path.join(os.path.dirname(__file__), 'test_generator_app', 'database', 'quiz_database.db')
conn = sqlite3.connect(db_path)
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE questions ADD COLUMN created_at DATETIME")
    print("✅ created_at добавлена в questions (NULL)")
except Exception as e:
    print(f"Ошибка при добавлении в questions: {e}")

try:
    cur.execute("ALTER TABLE topics ADD COLUMN created_at DATETIME")
    print("✅ created_at добавлена в topics (NULL)")
except Exception as e:
    print(f"Ошибка при добавлении в topics: {e}")

# Заполняем существующие записи текущей датой
now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
cur.execute("UPDATE questions SET created_at = ? WHERE created_at IS NULL", (now,))
print(f"Обновлено вопросов: {cur.rowcount}")
cur.execute("UPDATE topics SET created_at = ? WHERE created_at IS NULL", (now,))
print(f"Обновлено тем: {cur.rowcount}")

conn.commit()
conn.close()
print("Готово")