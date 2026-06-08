import sqlite3
import os
from EngLes.test_generator_app.config import DATABASE_PATH

def run_migration():
    """Выполняет миграцию для добавления полей времени в таблицу user_attempts"""
    
    if not os.path.exists(DATABASE_PATH):
        print(f"❌ Файл базы данных не найден: {DATABASE_PATH}")
        print("Сначала запустите приложение для создания базы данных.")
        return
    
    print(f"📊 Начинаю миграцию базы данных: {DATABASE_PATH}")
    
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA foreign_keys = ON;")
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user_attempts';")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            print("❌ Таблица user_attempts не существует. Сначала запустите init-db.")
            conn.close()
            return
        
        cursor.execute("PRAGMA table_info(user_attempts);")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'start_time' not in columns:
            print("➕ Добавляю столбец start_time...")
            cursor.execute("ALTER TABLE user_attempts ADD COLUMN start_time DATETIME;")
        else:
            print("✅ Столбец start_time уже существует")
        
        if 'end_time' not in columns:
            print("➕ Добавляю столбец end_time...")
            cursor.execute("ALTER TABLE user_attempts ADD COLUMN end_time DATETIME;")
        else:
            print("✅ Столбец end_time уже существует")
        
        print("🔄 Обновляю существующие записи...")
        cursor.execute("""
            UPDATE user_attempts 
            SET start_time = attempt_timestamp 
            WHERE start_time IS NULL;
        """)
        updated_count = cursor.rowcount
        print(f"✅ Обновлено {updated_count} записей")
        
        cursor.execute("PRAGMA table_info(user_attempts);")
        print("\n📋 Структура таблицы user_attempts после миграции:")
        print("-" * 50)
        for column in cursor.fetchall():
            print(f"  {column[1]} ({column[2]}) - {'NOT NULL' if column[3] else 'NULL'}")
        
        print("\n🔨 Создаю индекс для ускорения запросов...")
        try:
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_user_attempts_time 
                ON user_attempts (start_time, end_time);
            """)
            print("✅ Индекс создан")
        except sqlite3.OperationalError as e:
            print(f"ℹ️  Индекс уже существует или не может быть создан: {e}")
        
        print("\n📊 Примеры записей после миграции:")
        cursor.execute("""
            SELECT id, user_id, start_time, end_time, score, total_questions_in_test 
            FROM user_attempts 
            ORDER BY id DESC 
            LIMIT 3;
        """)
        sample_records = cursor.fetchall()
        for record in sample_records:
            print(f"  ID: {record[0]}, User: {record[1]}, Start: {record[2]}, End: {record[3]}, Score: {record[4]}/{record[5]}")
        
        conn.commit()
        conn.close()
        
        print("\n🎉 Миграция успешно завершена!")
        print("Теперь система может измерять время прохождения тестов.")
        
    except sqlite3.Error as e:
        print(f"❌ Ошибка при выполнении миграции: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()

def check_database_status():
    """Проверяет текущее состояние базы данных"""
    if not os.path.exists(DATABASE_PATH):
        print(f"❌ База данных не найдена: {DATABASE_PATH}")
        print("Сначала запустите приложение для создания базы данных:")
        print("  flask --app EngLes.test_generator_app.app:create_app() init-db")
        return False
    
    try:
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user_attempts';")
        if not cursor.fetchone():
            print("❌ Таблица user_attempts не найдена.")
            print("Сначала запустите инициализацию базы данных:")
            print("  flask --app EngLes.test_generator_app.app:create_app() init-db")
            conn.close()
            return False
        
        cursor.execute("PRAGMA table_info(user_attempts);")
        columns = [column[1] for column in cursor.fetchall()]
        
        print("\n📋 Текущая структура таблицы user_attempts:")
        print("-" * 50)
        for column in columns:
            print(f"  • {column}")
        
        missing_columns = []
        for column in ['start_time', 'end_time']:
            if column not in columns:
                missing_columns.append(column)
        
        if missing_columns:
            print(f"\n⚠️  Отсутствуют столбцы: {', '.join(missing_columns)}")
            print("Требуется выполнить миграцию.")
            return False
        else:
            print("\n✅ Все необходимые столбцы присутствуют")
            return True
            
    except sqlite3.Error as e:
        print(f"❌ Ошибка при проверке базы данных: {e}")
        return False
    finally:
        if 'conn' in locals():
            conn.close()

def main():
    """Главная функция миграции"""
    print("=" * 60)
    print("🛠️  Миграция базы данных для добавления полей времени")
    print("=" * 60)
    
    if check_database_status():
        print("\n✅ База данных уже содержит необходимые поля.")
        print("Миграция не требуется.")
    else:
        print("\n⚠️  База данных требует миграции.")
        response = input("Выполнить миграцию? (y/n): ")
        if response.lower() in ['y', 'да', 'yes']:
            run_migration()
        else:
            print("❌ Миграция отменена.")

if __name__ == "__main__":
    main()