from ..models.database_manager import query_db, execute_db
import sqlite3

def get_all_questions_with_details(user_id=None, is_admin=False):
    if is_admin:
        sql = """
            SELECT q.id, q.question_text, t.name as topic_name, q.topic_id,
                   u.username as created_by_username, q.created_by, q.status, q.moderation_comment, q.is_private
            FROM questions q
            LEFT JOIN topics t ON q.topic_id = t.id
            LEFT JOIN users u ON q.created_by = u.id
            ORDER BY q.id DESC
        """
        questions_raw = query_db(sql)
    else:
        sql = """
            SELECT q.id, q.question_text, t.name as topic_name, q.topic_id,
                   u.username as created_by_username, q.created_by, q.status, q.moderation_comment, q.is_private
            FROM questions q
            LEFT JOIN topics t ON q.topic_id = t.id
            LEFT JOIN users u ON q.created_by = u.id
            WHERE q.created_by = ?
            ORDER BY q.id DESC
        """
        questions_raw = query_db(sql, (user_id,))
    return [dict(q) for q in questions_raw] if questions_raw else []

def get_question_by_id_with_answers(question_id, user_id=None, is_admin=False):
    if is_admin:
        question_sql = """
            SELECT q.*, t.name as topic_name
            FROM questions q
            LEFT JOIN topics t ON q.topic_id = t.id
            WHERE q.id = ?
        """
        question_raw = query_db(question_sql, (question_id,), one=True)
    else:
        question_sql = """
            SELECT q.*, t.name as topic_name
            FROM questions q
            LEFT JOIN topics t ON q.topic_id = t.id
            WHERE q.id = ? AND (q.created_by = ? OR q.created_by IS NULL)
        """
        question_raw = query_db(question_sql, (question_id, user_id), one=True)

    if not question_raw:
        return None

    answers_sql = "SELECT * FROM answers WHERE question_id = ? ORDER BY id"
    answers_raw = query_db(answers_sql, (question_id,))

    question_dict = dict(question_raw)
    question_dict['answers'] = [dict(ans) for ans in answers_raw] if answers_raw else []
    return question_dict

def get_min_free_id():
    sql = """
    SELECT 
        COALESCE(
            (SELECT MIN(t.id + 1) 
             FROM questions t 
             LEFT JOIN questions t2 ON t2.id = t.id + 1 
             WHERE t2.id IS NULL),
            1
        ) AS free_id
    """
    row = query_db(sql, one=True)
    return row['free_id'] if row else 1

def add_new_question(question_text, topic_id, answers_data, user_id, is_admin=False, is_private=False):
    if not question_text or len(answers_data) < 2:
        return None
    from .moderation_service import can_create_content
    if not can_create_content(user_id):
        return None

    if is_private:
        status = 'approved'
    else:
        status = 'approved' if is_admin else 'pending'

    try:
        min_id = get_min_free_id()
        execute_db("DELETE FROM answers WHERE question_id = ?", (min_id,))

        question_id = execute_db(
            """INSERT INTO questions 
            (id, question_text, topic_id, created_by, status, created_at, is_private, user_id) 
            VALUES (?, ?, ?, ?, ?, datetime('now'), ?, ?)""",
            (min_id, question_text, topic_id if topic_id else None, user_id, status, 1 if is_private else 0, user_id)
        )
        if question_id:
            for ans_data in answers_data:
                execute_db(
                    "INSERT INTO answers (question_id, answer_text, is_correct) VALUES (?, ?, ?)",
                    (min_id, ans_data['text'], ans_data['is_correct'])
                )
            return min_id
    except sqlite3.Error as e:
        print(f"Ошибка в add_new_question: {e}")
        return None
    return None

def can_edit_question(question_id, user_id, is_admin):
    if is_admin:
        return True
    question = query_db("SELECT created_by FROM questions WHERE id = ?", (question_id,), one=True)
    return question is not None and question['created_by'] == user_id

def update_existing_question(question_id, question_text, topic_id, new_answers_data, user_id, is_admin, is_private=False):
    if not can_edit_question(question_id, user_id, is_admin):
        return False
    if not question_text or len(new_answers_data) < 2:
        return False

    if not is_admin and topic_id is not None:
        topic = query_db("SELECT class_id FROM topics WHERE id = ?", (topic_id,), one=True)
        if not topic or topic['class_id'] != 2:
            return False

    try:
        execute_db(
            "UPDATE questions SET question_text = ?, topic_id = ?, is_private = ? WHERE id = ?",
            (question_text, topic_id if topic_id else None, 1 if is_private else 0, question_id)
        )
        execute_db("DELETE FROM answers WHERE question_id = ?", (question_id,))
        for ans_data in new_answers_data:
            execute_db(
                "INSERT INTO answers (question_id, answer_text, is_correct) VALUES (?, ?, ?)",
                (question_id, ans_data['text'], ans_data['is_correct'])
            )

        if not is_admin and not is_private:
            execute_db(
                "UPDATE questions SET status = 'pending', moderation_comment = NULL WHERE id = ?",
                (question_id,)
            )
        return True
    except sqlite3.Error as e:
        print(f"Ошибка в update_existing_question: {e}")
        return False

def delete_question_by_id(question_id, user_id, is_admin):
    if not can_edit_question(question_id, user_id, is_admin):
        return False
    try:
        execute_db("DELETE FROM questions WHERE id = ?", (question_id,))
        return True
    except sqlite3.Error as e:
        print(f"Ошибка в delete_question_by_id: {e}")
        return False

def count_total_questions(topic_id=None, is_admin=False, source='public', user_id=None):
    """Возвращает количество вопросов в теме с учётом источника и прав."""
    if is_admin:
        if topic_id:
            result = query_db("SELECT COUNT(id) as count FROM questions WHERE topic_id = ?", (topic_id,), one=True)
        else:
            result = query_db("SELECT COUNT(id) as count FROM questions", one=True)
    else:
        if user_id is None:
            condition = "topic_id = ? AND is_private = 0 AND status = 'approved'"
            params = (topic_id,)
        else:
            if source == 'public':
                condition = "topic_id = ? AND is_private = 0 AND status = 'approved'"
                params = (topic_id,)
            elif source == 'private':
                condition = "topic_id = ? AND is_private = 1 AND user_id = ?"
                params = (topic_id, user_id)
            else:   
                condition = "topic_id = ? AND ((is_private = 0 AND status = 'approved') OR (is_private = 1 AND user_id = ?))"
                params = (topic_id, user_id)
        result = query_db(f"SELECT COUNT(id) as count FROM questions WHERE {condition}", params, one=True)
    return result['count'] if result else 0

def get_private_questions_only(user_id):
    """Возвращает только личные вопросы текущего пользователя."""
    sql = """
        SELECT q.id, q.question_text, t.name as topic_name, q.topic_id,
               u.username as created_by_username, q.created_by, q.status, q.moderation_comment, q.is_private
        FROM questions q
        LEFT JOIN topics t ON q.topic_id = t.id
        LEFT JOIN users u ON q.created_by = u.id
        WHERE q.user_id = ? AND q.is_private = 1
        ORDER BY q.id DESC
    """
    rows = query_db(sql, (user_id,))
    return [dict(row) for row in rows] if rows else []

def get_random_private_questions(user_id, limit, topic_id=None):
    if topic_id:
        rows = query_db(
            "SELECT id FROM questions WHERE user_id = ? AND is_private = 1 AND topic_id = ? ORDER BY RANDOM() LIMIT ?",
            (user_id, topic_id, limit)
        )
    else:
        rows = query_db(
            "SELECT id FROM questions WHERE user_id = ? AND is_private = 1 ORDER BY RANDOM() LIMIT ?",
            (user_id, limit)
        )
    return [row['id'] for row in rows] if rows else []