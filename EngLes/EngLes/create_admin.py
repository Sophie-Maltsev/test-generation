# create_admin.py
from werkzeug.security import generate_password_hash
import sqlite3

db_path = "test_generator_app/database/quiz_database.db"

def create_admin(username, email, password):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    password_hash = generate_password_hash(password)
    try:
        cur.execute("INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                    (username, email, password_hash))
        conn.commit()
        print(f"Admin {username} created.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 4:
        print("Usage: python create_admin.py username email password")
    else:
        create_admin(sys.argv[1], sys.argv[2], sys.argv[3])