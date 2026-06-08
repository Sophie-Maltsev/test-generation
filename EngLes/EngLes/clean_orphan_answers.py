import sqlite3

conn = sqlite3.connect("test_generator_app/database/quiz_database.db")
cur = conn.cursor()
cur.execute("DELETE FROM answers WHERE question_id NOT IN (SELECT id FROM questions)")
print(f"Удалено сиротских ответов: {cur.rowcount}")
conn.commit()
conn.close()