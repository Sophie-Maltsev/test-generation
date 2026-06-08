import sqlite3
conn = sqlite3.connect("test_generator_app/database/quiz_database.db")
cur = conn.cursor()
cur.execute("SELECT id, name, class_id, status, created_by FROM topics WHERE class_id = 2")
for row in cur.fetchall():
    print(f"ID: {row[0]}, Название: {row[1]}, class_id: {row[2]}, status: {row[3]}, created_by: {row[4]}")
conn.close()