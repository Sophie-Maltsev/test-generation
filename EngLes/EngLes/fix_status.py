import sqlite3
import os

db_path = "test_generator_app/database/quiz_database.db"
if not os.path.exists(db_path):
    db_path = os.path.join(os.path.dirname(__file__), db_path)

try:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    cur.execute("UPDATE questions SET status = 'approved' WHERE status IS NULL")
    print(f"Обновлено вопросов: {cur.rowcount}")
    
    cur.execute("UPDATE topics SET status = 'approved' WHERE status IS NULL")
    print(f"Обновлено тем: {cur.rowcount}")
    
    conn.commit()
    conn.close()
    print("Готово")
except Exception as e:
    print(f"Ошибка: {e}")
    print("Убедитесь, что вы находитесь в правильной папке и база данных существует.")