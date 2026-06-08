# check_time_data.py
import sqlite3
conn = sqlite3.connect("test_generator_app/database/quiz_database.db")
cursor = conn.cursor()
cursor.execute("SELECT id, user_id, start_time, end_time, total_questions_in_test FROM user_attempts ORDER BY id DESC LIMIT 10")
for row in cursor.fetchall():
    print(row)
conn.close()