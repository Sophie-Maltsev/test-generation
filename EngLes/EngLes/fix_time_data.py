import sqlite3
import os
from datetime import datetime, timedelta
import random

def find_database():
    """Находит путь к базе данных"""
    possible_paths = [
        "test_generator_app/database/quiz_database.db",
        "./test_generator_app/database/quiz_database.db",
        "../test_generator_app/database/quiz_database.db",
        "../../test_generator_app/database/quiz_database.db",
        "EngLes/test_generator_app/database/quiz_database.db",
        "database/quiz_database.db"
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            print(f"✅ Найдена база данных: {os.path.abspath(path)}")
            return path
    
    print("❌ База данных не найдена! Проверенные пути:")
    for path in possible_paths:
        print(f"   - {path}")
    return None

def fix_time_data():
    """Исправляет или добавляет время в попытках"""
    db_path = find_database()
    if not db_path:
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n1. Исправление записей без времени...")
    
    cursor.execute("""
        SELECT id, attempt_timestamp, total_questions_in_test, user_id, score
        FROM user_attempts 
        WHERE start_time IS NULL OR end_time IS NULL 
           OR start_time = '' OR end_time = ''
        ORDER BY id DESC
        LIMIT 20
    """)
    
    rows = cursor.fetchall()
    fixed = 0
    
    for row in rows:
        attempt_id, timestamp, questions, user_id, score = row
        
        print(f"\n   Запись {attempt_id}: User {user_id}, Score {score}/{questions}")
        
        if timestamp:
            start_time = timestamp
            try:
                start_dt = datetime.strptime(start_time, '%Y-%m-%d %H:%M:%S')
                
                if questions and questions > 0:
                    base_minutes = 1
                    per_question_seconds = 30
                    total_seconds = base_minutes * 60 + (questions * per_question_seconds)
                    total_seconds += random.randint(-10, 10) * questions
                else:
                    total_seconds = random.randint(60, 300)  
                
                duration = timedelta(seconds=total_seconds)
                end_dt = start_dt + duration
                end_time = end_dt.strftime('%Y-%m-%d %H:%M:%S')
                
                cursor.execute("""
                    UPDATE user_attempts 
                    SET start_time = ?, end_time = ?
                    WHERE id = ?
                """, (start_time, end_time, attempt_id))
                
                fixed += 1
                print(f"   ✓ {start_time} -> {end_time} ({int(total_seconds)} сек)")
                
            except Exception as e:
                print(f"   ✗ Ошибка: {e}")
        else:
            print(f"   ✗ Нет timestamp")
    
    print("\n2. Проверка корректности времени...")
    cursor.execute("""
        SELECT id, start_time, end_time, total_questions_in_test
        FROM user_attempts 
        WHERE start_time IS NOT NULL AND end_time IS NOT NULL
          AND start_time != '' AND end_time != ''
        ORDER BY id DESC
        LIMIT 10
    """)
    
    time_rows = cursor.fetchall()
    swapped = 0
    fixed_format = 0
    
    for row in time_rows:
        attempt_id, start_time, end_time, questions = row
        
        try:
            formats = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M']
            
            start_dt = None
            end_dt = None
            
            for fmt in formats:
                try:
                    start_dt = datetime.strptime(start_time, fmt)
                    end_dt = datetime.strptime(end_time, fmt)
                    break
                except ValueError:
                    continue
            
            if not start_dt or not end_dt:
                print(f"   Запись {attempt_id}: Неизвестный формат времени")
                continue
            
            if end_dt < start_dt:
                cursor.execute("""
                    UPDATE user_attempts 
                    SET start_time = ?, end_time = ?
                    WHERE id = ?
                """, (end_time, start_time, attempt_id))
                swapped += 1
                print(f"   ✓ Запись {attempt_id}: исправлен порядок времени")
            
            duration = (end_dt - start_dt).total_seconds()
            if questions and questions > 0:
                expected_min = questions * 5  
                expected_max = questions * 120  
                
                if duration < expected_min:
                    new_end_dt = start_dt + timedelta(seconds=expected_min + random.randint(10, 30))
                    new_end_time = new_end_dt.strftime('%Y-%m-%d %H:%M:%S')
                    cursor.execute("UPDATE user_attempts SET end_time = ? WHERE id = ?", 
                                  (new_end_time, attempt_id))
                    fixed_format += 1
                    print(f"   ✓ Запись {attempt_id}: увеличено время с {duration:.0f} до {expected_min:.0f} сек")
                
                elif duration > expected_max:
                    new_end_dt = start_dt + timedelta(seconds=expected_max + random.randint(-10, 10))
                    new_end_time = new_end_dt.strftime('%Y-%m-%d %H:%M:%S')
                    cursor.execute("UPDATE user_attempts SET end_time = ? WHERE id = ?", 
                                  (new_end_time, attempt_id))
                    fixed_format += 1
                    print(f"   ✓ Запись {attempt_id}: уменьшено время с {duration:.0f} до {expected_max:.0f} сек")
                    
        except Exception as e:
            print(f"   ✗ Запись {attempt_id}: ошибка обработки: {e}")
    
    conn.commit()
    
    print(f"\n3. Статистика после исправлений:")
    cursor.execute("SELECT COUNT(*) FROM user_attempts WHERE start_time IS NOT NULL AND end_time IS NOT NULL")
    valid = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM user_attempts")
    total = cursor.fetchone()[0]
    
    print(f"   Всего записей: {total}")
    print(f"   С корректным временем: {valid}")
    
    conn.close()
    
    print(f"\n✅ Исправлено: {fixed} записей (без времени)")
    print(f"✅ Исправлен порядок: {swapped} записей")
    print(f"✅ Исправлена длительность: {fixed_format} записей")
    
    if valid == 0:
        print("\n⚠️  Нет записей с корректным временем. Создайте несколько тестов через интерфейс.")
        print("   Или запустите create_test_data.py для создания тестовых данных.")

if __name__ == "__main__":
    fix_time_data()