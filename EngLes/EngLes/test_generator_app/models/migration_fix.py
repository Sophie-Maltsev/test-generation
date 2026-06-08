import sqlite3
import os

def run_fix():
    """Исправляет базу данных для работы тестов"""
    
    db_path = "test_generator_app/database/quiz_database.db"
    
    if not os.path.exists(db_path):
        print("❌ База данных не найдена!")
        return
    
    print("🔧 Исправление базы данных...")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(user_attempts);")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'start_time' not in columns:
            print("➕ Добавляю start_time...")
            cursor.execute("ALTER TABLE user_attempts ADD COLUMN start_time DATETIME;")
        
        if 'end_time' not in columns:
            print("➕ Добавляю end_time...")
            cursor.execute("ALTER TABLE user_attempts ADD COLUMN end_time DATETIME;")
        
        print("🔄 Обновляю записи...")
        cursor.execute("""
            UPDATE user_attempts 
            SET start_time = attempt_timestamp,
                end_time = datetime(attempt_timestamp, '+5 minutes')
            WHERE start_time IS NULL OR end_time IS NULL;
        """)
        
        conn.commit()
        conn.close()
        
        print("✅ База данных исправлена!")
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    run_fix()