import sqlite3
import os

db_path = "test_generator_app/database/quiz_database.db"

if not os.path.exists(db_path):
    print("❌ База данных не найдена по пути:", db_path)
    exit(1)

conn = sqlite3.connect(db_path)
cur = conn.cursor()

print("🔄 Начинаем миграцию...")

cur.execute("""
CREATE TABLE IF NOT EXISTS topic_classes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    class_id INTEGER NOT NULL,
    description TEXT,
    FOREIGN KEY (class_id) REFERENCES topic_classes (id) ON DELETE CASCADE,
    UNIQUE(name, class_id)
)
""")

cur.execute("INSERT OR IGNORE INTO topic_classes (id, name, description) VALUES (1, 'Обучение', 'Темы для обучения и проверки знаний')")
cur.execute("INSERT OR IGNORE INTO topic_classes (id, name, description) VALUES (2, 'Развлечение', 'Темы для развлекательных викторин')")

try:
    cur.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin'))")
    print("   - Добавлено поле role в users")
except sqlite3.OperationalError:
    print("   - Поле role уже существует в users")

try:
    cur.execute("ALTER TABLE generated_tests ADD COLUMN topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL")
    print("   - Добавлено поле topic_id в generated_tests")
except sqlite3.OperationalError:
    print("   - Поле topic_id уже существует в generated_tests")

cur.execute("SELECT DISTINCT topic FROM questions WHERE topic IS NOT NULL AND topic != ''")
old_topics = [row[0] for row in cur.fetchall()]

topic_map = {}
for old_topic in old_topics:
    cur.execute("INSERT OR IGNORE INTO topics (name, class_id) VALUES (?, 2)", (old_topic,))
    cur.execute("SELECT id FROM topics WHERE name = ? AND class_id = 2", (old_topic,))
    topic_id = cur.fetchone()[0]
    topic_map[old_topic] = topic_id

try:
    cur.execute("ALTER TABLE questions ADD COLUMN topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL")
except sqlite3.OperationalError:
    pass

for old_topic, new_id in topic_map.items():
    cur.execute("UPDATE questions SET topic_id = ? WHERE topic = ?", (new_id, old_topic))

learning_topics = [
    "Алгебра", "Геометрия", "География", "Русский язык", "Английский язык",
    "Физика", "Химия", "Литература", "История", "Астрономия", "Право", "Социология"
]
for topic_name in learning_topics:
    cur.execute("INSERT OR IGNORE INTO topics (name, class_id) VALUES (?, 1)", (topic_name,))

conn.commit()
conn.close()

print("✅ Миграция успешно завершена!")
print(f"   - Перенесено {len(topic_map)} тем из старого поля topic")
print("   - Добавлены учебные темы")
print("\nТеперь можно запускать приложение или создать администратора.")