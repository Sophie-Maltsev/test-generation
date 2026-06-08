import sqlite3
import os

db_path = r"C:\Users\Admin\Downloads\EngLes1\EngLes\EngLes\test_generator_app\database\quiz_database.db"

def migrate_database():
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]
        
        print("Существующие колонки в таблице users:")
        for col in columns:
            print(f"  - {col}")
        
        if 'avatar_filename' not in columns:
            print("\nДобавляем колонку avatar_filename...")
            cursor.execute("ALTER TABLE users ADD COLUMN avatar_filename TEXT DEFAULT NULL")
            conn.commit()
            print("✅ Колонка avatar_filename успешно добавлена!")
        else:
            print("\n✅ Колонка avatar_filename уже существует.")
        
        # Проверяем структуру таблицы после миграции
        cursor.execute("PRAGMA table_info(users)")
        print("\nОбновленная структура таблицы users:")
        for col in cursor.fetchall():
            print(f"  - {col[1]} ({col[2]})")
            
        conn.close()
        
    except Exception as e:
        print(f"❌ Ошибка при миграции: {e}")

if __name__ == "__main__":
    migrate_database()