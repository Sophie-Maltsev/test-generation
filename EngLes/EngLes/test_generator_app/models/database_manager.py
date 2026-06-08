import sqlite3
import os
from flask import g  
from ..config import DATABASE_PATH  


def get_db_connection():
    """
    Устанавливает соединение с базой данных SQLite.
    Соединение хранится в g для повторного использования в рамках одного запроса.
    """
    db = getattr(g, '_database', None)
    if db is None:
        db_dir = os.path.dirname(DATABASE_PATH)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir)
        db = g._database = sqlite3.connect(DATABASE_PATH)
        db.execute("PRAGMA foreign_keys = ON") 
        db.row_factory = sqlite3.Row  
    return db


def close_db_connection(exception=None):
    """Закрывает соединение с базой данных, если оно было открыто."""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db_command(app):
    """Команда для инициализации БД (создания таблиц)."""
    with app.app_context():  
        conn = get_db_connection()
        create_tables(conn)
        close_db_connection()
        print("База данных инициализирована и таблицы созданы/проверены.")


def create_tables(conn):
    """ Создает таблицы в базе данных, если они еще не существуют """
    sql_create_questions_table = """
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_text TEXT NOT NULL,
        topic_id INTEGER,
        FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE SET NULL
    );
    """

    sql_create_answers_table = """
    CREATE TABLE IF NOT EXISTS answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id INTEGER NOT NULL,
        answer_text TEXT NOT NULL,
        is_correct INTEGER NOT NULL DEFAULT 0, -- 0 for false, 1 for true
        FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE
    );
    """

    sql_create_generated_tests_table = """
    CREATE TABLE IF NOT EXISTS generated_tests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        num_questions INTEGER NOT NULL,
        topic_id INTEGER,
        creation_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE SET NULL
    );
    """

    sql_create_test_questions_link_table = """
    CREATE TABLE IF NOT EXISTS test_questions (
        test_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        PRIMARY KEY (test_id, question_id),
        FOREIGN KEY (test_id) REFERENCES generated_tests (id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE
    );
    """

    sql_create_user_attempts_table = """
    CREATE TABLE IF NOT EXISTS user_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        test_instance_id INTEGER NOT NULL,
        score INTEGER,
        total_questions_in_test INTEGER,
        start_time DATETIME DEFAULT CURRENT_TIMESTAMP,
        end_time DATETIME,
        attempt_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
        FOREIGN KEY (test_instance_id) REFERENCES generated_tests (id) ON DELETE CASCADE
    );
    """

    sql_create_users_table = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        avatar_filename TEXT DEFAULT NULL,
        role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin')),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    sql_create_user_answers_table = """
    CREATE TABLE IF NOT EXISTS user_answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        attempt_id INTEGER NOT NULL,
        question_id INTEGER NOT NULL,
        selected_answer_id INTEGER NOT NULL,
        is_correct INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (attempt_id) REFERENCES user_attempts (id) ON DELETE CASCADE,
        FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE,
        FOREIGN KEY (selected_answer_id) REFERENCES answers (id) ON DELETE CASCADE
    );
    """

    sql_create_reviews_table = """
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
    );
    """

    sql_create_review_comments_table = """
    CREATE TABLE IF NOT EXISTS review_comments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        review_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        content TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (review_id) REFERENCES reviews (id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
    );
    """

    sql_create_topic_classes_table = """
    CREATE TABLE IF NOT EXISTS topic_classes (
       id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT
    );
    """

    sql_create_topics_table = """
    CREATE TABLE IF NOT EXISTS topics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        class_id INTEGER NOT NULL,
        description TEXT,
        FOREIGN KEY (class_id) REFERENCES topic_classes (id) ON DELETE CASCADE,
        UNIQUE(name, class_id)
    );
    """

    

    try:
        cursor = conn.cursor()
        print(f"Подключено к БД: {DATABASE_PATH}")
        print("Создание таблицы 'questions'...")
        cursor.execute(sql_create_questions_table)
        print("Создание таблицы 'answers'...")
        cursor.execute(sql_create_answers_table)
        print("Создание таблицы 'generated_tests'...")
        cursor.execute(sql_create_generated_tests_table)
        print("Создание таблицы 'test_questions'...")
        cursor.execute(sql_create_test_questions_link_table)
        print("Создание таблицы 'user_attempts'...")
        cursor.execute(sql_create_user_attempts_table)
        print("Создание таблицы 'users'...")
        cursor.execute(sql_create_users_table)
        print("Создание таблицы 'user_answers'...")
        cursor.execute(sql_create_user_answers_table)
        print("Создание таблицы 'reviews'...")
        cursor.execute(sql_create_reviews_table)
        print("Создание таблицы 'review_comments'...")
        cursor.execute(sql_create_review_comments_table)
        conn.commit()
        print("Таблицы успешно созданы или уже существуют.")
    except sqlite3.Error as e:
        print(f"Ошибка при создании таблиц: {e}")
        conn.rollback()  


def query_db(query, args=(), one=False):
    """Выполняет SQL-запрос и возвращает результат."""
    cur = get_db_connection().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """Выполняет SQL-запрос (INSERT, UPDATE, DELETE) и коммитит изменения."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(query, args)
    last_id = cursor.lastrowid
    conn.commit()
    cursor.close()
    return last_id   

def init_topic_classes():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO topic_classes (id, name, description) VALUES (1, 'Обучение', 'Темы для обучения и проверки знаний')")
    cursor.execute("INSERT OR IGNORE INTO topic_classes (id, name, description) VALUES (2, 'Развлечение', 'Темы для развлекательных викторин')")
    conn.commit()