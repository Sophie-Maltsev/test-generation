import sqlite3
conn = sqlite3.connect('test_generator_app/database/quiz_database.db')
cur = conn.cursor()
cur.execute("SELECT id, name, class_id, created_by, status, is_private FROM topics;")
for row in cur.fetchall():
    print(row)
conn.close()