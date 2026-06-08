import sqlite3
import os
from datetime import datetime

def test_time_data():
    """Проверяем данные о времени в базе"""
    
    possible_paths = [
        "test_generator_app/database/quiz_database.db",
        "./test_generator_app/database/quiz_database.db",
        "../test_generator_app/database/quiz_database.db",
        "../../test_generator_app/database/quiz_database.db",
        "EngLes/test_generator_app/database/quiz_database.db",
        "database/quiz_database.db"
    ]
    
    db_path = None
    for path in possible_paths:
        if os.path.exists(path):
            db_path = path
            print(f"✅ Найдена база данных: {os.path.abspath(path)}")
            break
    
    if not db_path:
        print("❌ База данных не найдена! Проверенные пути:")
        for path in possible_paths:
            print(f"   - {path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("=" * 60)
    print("ПРОВЕРКА ДАННЫХ О ВРЕМЕНИ В БАЗЕ ДАННЫХ")
    print("=" * 60)
    
    cursor.execute("PRAGMA table_info(user_attempts)")
    columns = cursor.fetchall()
    print("\n1. Структура таблицы user_attempts:")
    for col in columns:
        print(f"   {col[1]} - {col[2]} {'NOT NULL' if col[3] else 'NULLABLE'}")
    
    cursor.execute("SELECT COUNT(*) FROM user_attempts")
    total = cursor.fetchone()[0]
    print(f"\n2. Всего попыток: {total}")
    
    cursor.execute("SELECT COUNT(*) FROM user_attempts WHERE start_time IS NOT NULL AND end_time IS NOT NULL")
    with_time = cursor.fetchone()[0]
    print(f"   С указанием времени: {with_time}")
    
    print("\n3. Примеры записей с временем:")
    cursor.execute("""
        SELECT id, user_id, start_time, end_time, total_questions_in_test, 
               score, attempt_timestamp
        FROM user_attempts 
        WHERE start_time IS NOT NULL AND end_time IS NOT NULL
        LIMIT 5
    """)
    
    rows = cursor.fetchall()
    if rows:
        for row in rows:
            print(f"   ID: {row[0]}, User: {row[1]}")
            print(f"     Start: {row[2]}")
            print(f"     End: {row[3]}")
            print(f"     Questions: {row[4]}, Score: {row[5]}")
            print(f"     Timestamp: {row[6]}")
            
            if row[2] and row[3]:
                try:
                    formats = ['%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M', '%d.%m.%Y %H:%M:%S']
                    start = None
                    end = None
                    
                    for fmt in formats:
                        try:
                            start = datetime.strptime(row[2], fmt)
                            end = datetime.strptime(row[3], fmt)
                            break
                        except ValueError:
                            continue
                    
                    if start and end:
                        duration = (end - start).total_seconds()
                        print(f"     Длительность: {duration:.1f} сек")
                        if row[4]:
                            per_question = duration / row[4] if row[4] > 0 else 0
                            print(f"     На вопрос: {per_question:.1f} сек")
                    else:
                        print(f"     Ошибка: Неизвестный формат времени")
                except Exception as e:
                    print(f"     Ошибка расчета: {e}")
            else:
                print(f"     Время отсутствует")
            print()
    else:
        print("   Нет записей с указанием времени")
    
    print("4. Проверка функции JULIANDAY:")
    cursor.execute("""
        SELECT 
            start_time,
            end_time,
            JULIANDAY(end_time) as julian_end,
            JULIANDAY(start_time) as julian_start,
            (JULIANDAY(end_time) - JULIANDAY(start_time)) * 86400.0 as duration_sqlite
        FROM user_attempts 
        WHERE start_time IS NOT NULL AND end_time IS NOT NULL
        LIMIT 3
    """)
    
    julian_rows = cursor.fetchall()
    if julian_rows:
        for row in julian_rows:
            print(f"   Start: {row[0]}, End: {row[1]}")
            print(f"     Julian Start: {row[3] if row[3] else 'NULL'}, End: {row[2] if row[2] else 'NULL'}")
            print(f"     SQLite Duration: {row[4] if row[4] else 'NULL'} сек")
    else:
        print("   Нет данных для проверки JULIANDAY")
    
    print("\n5. Проверка данных для рейтинга скорости:")
    cursor.execute("""
        SELECT 
            COUNT(*) as total_users,
            COUNT(DISTINCT ua.user_id) as users_with_attempts,
            AVG(ua.score * 100.0 / ua.total_questions_in_test) as avg_score_percent
        FROM users u
        LEFT JOIN user_attempts ua ON u.id = ua.user_id
    """)
    
    stats = cursor.fetchone()
    print(f"   Всего пользователей: {stats[0]}")
    print(f"   Пользователей с попытками: {stats[1]}")
    print(f"   Средний балл: {stats[2]:.2f}%")
    
    conn.close()

if __name__ == "__main__":
    test_time_data()