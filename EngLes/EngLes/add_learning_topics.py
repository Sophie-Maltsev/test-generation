# add_learning_topics.py
import sqlite3
import os

db_path = "test_generator_app/database/quiz_database.db"

if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    topics = ["Алгебра", "Геометрия", "География", "Русский язык", "Английский язык",
              "Физика", "Химия", "Литература", "История", "Астрономия", "Право", "Социология"]
    for t in topics:
        cur.execute("INSERT OR IGNORE INTO topics (name, class_id) VALUES (?, 1)", (t,))
    conn.commit()
    conn.close()
    print("Темы обучения добавлены.")
else:
    print("База данных не найдена.")