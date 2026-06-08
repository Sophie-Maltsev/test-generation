import sqlite3
import os

DB_PATH = "test_generator_app/database/quiz_database.db"

def run_migration():
    if not os.path.exists(DB_PATH):
        print(f"База не найдена: {DB_PATH}")
        return
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    try:
        cur.execute("ALTER TABLE questions ADD COLUMN is_private INTEGER DEFAULT 0")
        print("✅ is_private добавлен в questions")
    except sqlite3.OperationalError:
        print("ℹ️ is_private уже существует в questions")
    try:
        cur.execute("ALTER TABLE questions ADD COLUMN user_id INTEGER")
        print("✅ user_id добавлен в questions")
    except sqlite3.OperationalError:
        print("ℹ️ user_id уже существует в questions")

    try:
        cur.execute("ALTER TABLE topics ADD COLUMN is_private INTEGER DEFAULT 0")
        print("✅ is_private добавлен в topics")
    except sqlite3.OperationalError:
        print("ℹ️ is_private уже существует в topics")
    try:
        cur.execute("ALTER TABLE topics ADD COLUMN user_id INTEGER")
        print("✅ user_id добавлен в topics")
    except sqlite3.OperationalError:
        print("ℹ️ user_id уже существует в topics")

    cur.execute("CREATE INDEX IF NOT EXISTS idx_questions_user_id ON questions(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_questions_is_private ON questions(is_private)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_topics_user_id ON topics(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_topics_is_private ON topics(is_private)")

    conn.commit()
    conn.close()
    print("🎉 Миграция личного банка завершена")

if __name__ == "__main__":
    run_migration()