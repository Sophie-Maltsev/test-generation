import sqlite3
import os

def fix_user_attempts_table():
    """Исправляет таблицу user_attempts, делая user_id nullable"""
    
    db_paths = [
        "test_generator_app/database/quiz_database.db",
        "EngLes/test_generator_app/database/quiz_database.db",
        "../test_generator_app/database/quiz_database.db"
    ]
    
    db_path = None
    for path in db_paths:
        if os.path.exists(path):
            db_path = path
            print(f"✅ Найдена база данных: {db_path}")
            break
    
    if not db_path:
        db_dir = "test_generator_app/database"
        os.makedirs(db_dir, exist_ok=True)
        db_path = os.path.join(db_dir, "quiz_database.db")
        print(f"📁 Создаю новую базу данных: {db_path}")
    
    print(f"🔧 Исправление таблицы user_attempts...")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA foreign_keys=OFF")
        
        cursor.execute("PRAGMA table_info(user_attempts)")
        columns = cursor.fetchall()
        
        print("Текущие столбцы таблицы user_attempts:")
        for col in columns:
            print(f"  {col[1]} - {'NOT NULL' if col[3] else 'NULLABLE'}")
        
        print("\n🔄 Создаю новую таблицу...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_attempts_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,  -- Теперь может быть NULL
                test_instance_id INTEGER NOT NULL,
                score INTEGER,
                total_questions_in_test INTEGER,
                start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                end_time DATETIME,
                attempt_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (test_instance_id) REFERENCES generated_tests (id) ON DELETE CASCADE
            )
        """)
        
        try:
            cursor.execute("""
                INSERT INTO user_attempts_new 
                (id, user_id, test_instance_id, score, total_questions_in_test, 
                 start_time, end_time, attempt_timestamp)
                SELECT 
                id, user_id, test_instance_id, score, total_questions_in_test,
                start_time, end_time, attempt_timestamp
                FROM user_attempts
            """)
            print("✅ Данные скопированы из старой таблицы")
        except sqlite3.Error as e:
            print(f"ℹ️ Старая таблица пуста или не существует: {e}")
        
        cursor.execute("DROP TABLE IF EXISTS user_attempts")
        
        cursor.execute("ALTER TABLE user_attempts_new RENAME TO user_attempts")
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                selected_answer_id INTEGER NOT NULL,
                is_correct INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (attempt_id) REFERENCES user_attempts (id) ON DELETE CASCADE,
                FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE,
                FOREIGN KEY (selected_answer_id) REFERENCES answers (id) ON DELETE CASCADE
            )
        """)
        
        cursor.execute("PRAGMA foreign_keys=ON")
        
        conn.commit()
        conn.close()
        
        print("\n🎉 Таблица user_attempts успешно исправлена!")
        print("   • user_id теперь может быть NULL (для анонимных пользователей)")
        print("   • Таблица user_answers создана/проверена")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("ИСПРАВЛЕНИЕ БАЗЫ ДАННЫХ - user_attempts.user_id")
    print("=" * 60)
    fix_user_attempts_table()
    print("\n📝 Инструкция по запуску:")
    print("1. Запустите сервер Flask:")
    print("   cd \"C:\\Users\\Admin\\Downloads\\EngLes1\\EngLes\"")
    print("   .\\.venv\\Scripts\\Activate")
    print("   $env:FLASK_APP = \"EngLes.test_generator_app.app:create_app()\"")
    print("   flask run")
    print("2. Откройте http://127.0.0.1:5000/")