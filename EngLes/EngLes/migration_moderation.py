import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'test_generator_app', 'database', 'quiz_database.db')

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE users ADD COLUMN is_banned INTEGER DEFAULT 0")
    print("✅ is_banned added")
except: pass
try:
    cursor.execute("ALTER TABLE users ADD COLUMN warnings INTEGER DEFAULT 0")
    print("✅ warnings added")
except: pass

try:
    cursor.execute("ALTER TABLE questions ADD COLUMN status TEXT DEFAULT 'pending'")
    print("✅ status in questions")
except: pass
try:
    cursor.execute("ALTER TABLE questions ADD COLUMN moderation_comment TEXT")
    print("✅ moderation_comment in questions")
except: pass
try:
    cursor.execute("ALTER TABLE questions ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP")
    print("✅ created_at in questions")
except: pass

try:
    cursor.execute("ALTER TABLE topics ADD COLUMN status TEXT DEFAULT 'pending'")
    print("✅ status in topics")
except: pass
try:
    cursor.execute("ALTER TABLE topics ADD COLUMN moderation_comment TEXT")
    print("✅ moderation_comment in topics")
except: pass
try:
    cursor.execute("ALTER TABLE topics ADD COLUMN created_at DATETIME DEFAULT CURRENT_TIMESTAMP")
    print("✅ created_at in topics")
except: pass

cursor.execute("""
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporter_user_id INTEGER NOT NULL,
    reported_user_id INTEGER NOT NULL,
    reason TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    resolved_by INTEGER,
    resolution_note TEXT,
    resolved_at DATETIME
)
""")
print("✅ reports table")

cursor.execute("UPDATE questions SET status = 'approved' WHERE status IS NULL")
print(f"✅ Questions updated: {cursor.rowcount}")

cursor.execute("UPDATE topics SET status = 'approved' WHERE status IS NULL")
print(f"✅ Topics updated: {cursor.rowcount}")

conn.commit()
conn.close()
print("🎉 Миграция завершена!")