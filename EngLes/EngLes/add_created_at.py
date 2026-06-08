import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'test_generator_app', 'database', 'quiz_database.db')
conn = sqlite3.connect(db_path)
cur = conn.cursor()

try:
    cur.execute("ALTER TABLE questions ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP")
    print("✅ created_at добавлена в questions")
except Exception as e:
    print(f"Ошибка или колонка уже существует: {e}")

try:
    cur.execute("ALTER TABLE topics ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP")
    print("✅ created_at добавлена в topics")
except Exception as e:
    print(f"Ошибка или колонка уже существует: {e}")

conn.commit()
conn.close()