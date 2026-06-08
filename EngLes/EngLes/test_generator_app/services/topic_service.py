from ..models.database_manager import query_db, execute_db

def get_all_classes():
    return query_db("SELECT * FROM topic_classes ORDER BY id")

def get_topics_by_class(class_id=None, user_id=None, is_admin=False):
    if is_admin:
        if class_id:
            sql = """
                SELECT t.id, t.name, t.class_id, t.description, t.created_by, t.status, t.created_at, t.is_private, t.user_id,
                       tc.name as class_name,
                       u.username as created_by_username
                FROM topics t
                JOIN topic_classes tc ON t.class_id = tc.id
                LEFT JOIN users u ON t.created_by = u.id
                WHERE t.class_id = ?
                ORDER BY t.id
            """
            return query_db(sql, (class_id,))
        else:
            sql = """
                SELECT t.id, t.name, t.class_id, t.description, t.created_by, t.status, t.created_at, t.is_private, t.user_id,
                       tc.name as class_name,
                       u.username as created_by_username
                FROM topics t
                JOIN topic_classes tc ON t.class_id = tc.id
                LEFT JOIN users u ON t.created_by = u.id
                ORDER BY t.id
            """
            return query_db(sql)
    else:
        if class_id:
            sql = """
                SELECT t.id, t.name, t.class_id, t.description, t.created_by, t.status, t.created_at, t.is_private, t.user_id,
                       tc.name as class_name,
                       u.username as created_by_username
                FROM topics t
                JOIN topic_classes tc ON t.class_id = tc.id
                LEFT JOIN users u ON t.created_by = u.id
                WHERE t.class_id = ? AND t.created_by = ?
                ORDER BY t.id
            """
            return query_db(sql, (class_id, user_id))
        else:
            sql = """
                SELECT t.id, t.name, t.class_id, t.description, t.created_by, t.status, t.created_at, t.is_private, t.user_id,
                       tc.name as class_name,
                       u.username as created_by_username
                FROM topics t
                JOIN topic_classes tc ON t.class_id = tc.id
                LEFT JOIN users u ON t.created_by = u.id
                WHERE t.created_by = ?
                ORDER BY t.id
            """
            return query_db(sql, (user_id,))

def get_topic_by_id(topic_id):
    sql = """
        SELECT t.*, tc.name as class_name, u.username as created_by_username
        FROM topics t
        JOIN topic_classes tc ON t.class_id = tc.id
        LEFT JOIN users u ON t.created_by = u.id
        WHERE t.id = ?
    """
    return query_db(sql, (topic_id,), one=True)

def create_topic(name, class_id, description, user_id, user_is_admin=False, is_private=False):
    if not user_is_admin:
        class_id = 2
    from .moderation_service import can_create_content
    if not can_create_content(user_id):
        return None
    status = 'approved' if (user_is_admin or is_private) else 'pending'
    try:
        return execute_db(
            "INSERT INTO topics (name, class_id, description, created_by, status, created_at, is_private, user_id) VALUES (?, ?, ?, ?, ?, datetime('now'), ?, ?)",
            (name, class_id, description, user_id, status, 1 if is_private else 0, user_id)
        )
    except Exception as e:
        print(f"Error creating topic: {e}")
        return None

def can_edit_topic(topic_id, user_id, is_admin):
    if is_admin:
        return True
    topic = query_db("SELECT created_by FROM topics WHERE id = ?", (topic_id,), one=True)
    return topic and topic['created_by'] == user_id

def update_topic(topic_id, name, class_id, description, user_id, is_admin):
    if not can_edit_topic(topic_id, user_id, is_admin):
        return False
    if is_admin:
        try:
            execute_db(
                "UPDATE topics SET name=?, class_id=?, description=? WHERE id=?",
                (name, class_id, description, topic_id)
            )
            return True
        except:
            return False
    else:
        try:
            execute_db(
                "UPDATE topics SET name=?, description=? WHERE id=? AND class_id=2",
                (name, description, topic_id)
            )
            return True
        except:
            return False

def delete_topic(topic_id, user_id, is_admin):
    if not can_edit_topic(topic_id, user_id, is_admin):
        return False, "Нет прав на удаление"
    questions = query_db("SELECT COUNT(*) as cnt FROM questions WHERE topic_id = ?", (topic_id,), one=True)
    if questions and questions['cnt'] > 0:
        return False, "Невозможно удалить тему, так как с ней связаны вопросы"
    try:
        execute_db("DELETE FROM topics WHERE id = ?", (topic_id,))
        return True, None
    except Exception as e:
        return False, str(e)

def get_all_topics_for_select():
    """Для администратора – все темы"""
    sql = """
        SELECT t.id, t.name, tc.name as class_name, tc.id as class_id
        FROM topics t
        JOIN topic_classes tc ON t.class_id = tc.id
        ORDER BY tc.id, t.name
    """
    return query_db(sql)

def get_available_topics_for_select(user_id=None, is_admin=False):
    """Для обычного пользователя – общие одобренные + свои личные, для анонима – только общие одобренные"""
    if is_admin:
        return get_all_topics_for_select()
    else:
        if user_id is None:
            sql = """
                SELECT t.id, t.name, tc.name as class_name, tc.id as class_id
                FROM topics t
                JOIN topic_classes tc ON t.class_id = tc.id
                WHERE t.is_private = 0 AND t.status = 'approved'
                ORDER BY tc.id, t.name
            """
            return query_db(sql)
        else:
            sql = """
                SELECT t.id, t.name, tc.name as class_name, tc.id as class_id
                FROM topics t
                JOIN topic_classes tc ON t.class_id = tc.id
                WHERE ( (t.is_private = 0 AND t.status = 'approved') OR (t.is_private = 1 AND t.created_by = ?) )
                ORDER BY tc.id, t.name
            """
            return query_db(sql, (user_id,))

def get_private_topics_for_user(user_id):
    sql = """
        SELECT DISTINCT t.id, t.name, tc.name as class_name
        FROM questions q
        JOIN topics t ON q.topic_id = t.id
        JOIN topic_classes tc ON t.class_id = tc.id
        WHERE q.user_id = ? AND q.is_private = 1
        ORDER BY t.name
    """
    rows = query_db(sql, (user_id,))
    return [dict(row) for row in rows] if rows else []        