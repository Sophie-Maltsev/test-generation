import sqlite3
import os

db_path = "test_generator_app/database/quiz_database.db"
full_path = os.path.join(os.path.dirname(__file__), db_path)

print(f"Проверяем базу данных: {full_path}")
print(f"Файл существует: {os.path.exists(full_path)}")

if not os.path.exists(full_path):
    print("❌ Файл базы данных не найден!")
    exit()

conn = sqlite3.connect(full_path)
cursor = conn.cursor()

print("\n" + "="*50)
print("СТРУКТУРА ТАБЛИЦЫ users:")
print("="*50)
cursor.execute("PRAGMA table_info(users)")
columns = cursor.fetchall()

if not columns:
    print("❌ Таблица 'users' не найдена!")
else:
    for col in columns:
        print(f"  ID: {col[0]}, Имя: {col[1]:<20}, Тип: {col[2]:<10}, Nullable: {col[3]}, Default: {col[4]}, PK: {col[5]}")
    
    # Проверяем наличие колонки avatar_filename
    has_avatar_column = any(col[1] == 'avatar_filename' for col in columns)
    print(f"\n{'✅' if has_avatar_column else '❌'} Колонка 'avatar_filename' {'присутствует' if has_avatar_column else 'отсутствует'}")

# Проверяем данные пользователей
print("\n" + "="*50)
print("ДАННЫЕ ПОЛЬЗОВАТЕЛЕЙ:")
print("="*50)
try:
    cursor.execute("SELECT id, username, email, avatar_filename FROM users")
    users = cursor.fetchall()
    
    if not users:
        print("Нет пользователей в таблице.")
    else:
        for user in users:
            print(f"  ID: {user[0]:<3} | Username: {user[1]:<15} | Email: {user[2]:<25} | Avatar: {user[3] if user[3] else 'нет'}")
except Exception as e:
    print(f"❌ Ошибка при чтении данных: {e}")

# Проверяем все таблицы в БД
print("\n" + "="*50)
print("ВСЕ ТАБЛИЦЫ В БАЗЕ ДАННЫХ:")
print("="*50)
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = cursor.fetchall()
for table in tables:
    print(f"  - {table[0]}")

conn.close()