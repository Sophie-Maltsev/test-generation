import sqlite3

db_path = "test_generator_app/database/quiz_database.db"
conn = sqlite3.connect(db_path)
cur = conn.cursor()
cur.execute("PRAGMA foreign_keys=ON")
cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='answers'")
row = cur.fetchone()
if row:
    print(row[0])
else:
    print("Таблица answers не найдена")
conn.close()