import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'EngLes'))

from test_generator_app.app import create_app
from test_generator_app.models.database_manager import get_db_connection

app = create_app()

def migrate_database():
    with app.app_context():
        conn = get_db_connection()
        cursor = conn.cursor()
        
        try:
            # Добавляем колонку user_id в существующую таблицу
            cursor.execute("ALTER TABLE user_attempts ADD COLUMN user_id INTEGER")
            print("✅ Колонка user_id успешно добавлена в таблицу user_attempts")
            
            # Устанавливаем значение по умолчанию для существующих записей
            # (например, для администратора с ID=1)
            cursor.execute("UPDATE user_attempts SET user_id = 1 WHERE user_id IS NULL")
            print("✅ Существующие записи обновлены")
            
            conn.commit()
            
        except Exception as e:
            print(f"❌ Ошибка при миграции: {e}")
            conn.rollback()
        
        conn.close()

if __name__ == '__main__':
    migrate_database()