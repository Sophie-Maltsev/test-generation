from ..models.database_manager import query_db, execute_db
from werkzeug.security import generate_password_hash, check_password_hash

def create_user(username, email, password):
    """Создает нового пользователя"""
    password_hash = generate_password_hash(password)
    try:
        user_id = execute_db(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash)
        )
        return user_id
    except Exception as e:
        print(f"Ошибка при создании пользователя: {e}")
        return None

def get_user_by_username(username):
    """Находит пользователя по имени"""
    return query_db("SELECT * FROM users WHERE username = ?", (username,), one=True)

def get_user_by_email(email):
    """Находит пользователя по email"""
    return query_db("SELECT * FROM users WHERE email = ?", (email,), one=True)

def verify_password(user, password):
    """Проверяет пароль"""
    return check_password_hash(user['password_hash'], password)

def get_user_by_id(user_id):
    """Находит пользователя по ID"""
    return query_db("SELECT * FROM users WHERE id = ?", (user_id,), one=True)

def update_user_avatar(user_id, avatar_filename):
    """Обновляет аватар пользователя"""
    try:
        execute_db(
            "UPDATE users SET avatar_filename = ? WHERE id = ?",
            (avatar_filename, user_id)
        )
        return True
    except Exception as e:
        print(f"Ошибка при обновлении аватара: {e}")
        return False

def get_user_avatar(user_id):
    """Получает имя файла аватара пользователя"""
    user = query_db("SELECT avatar_filename FROM users WHERE id = ?", (user_id,), one=True)
    return user['avatar_filename'] if user and user['avatar_filename'] else None