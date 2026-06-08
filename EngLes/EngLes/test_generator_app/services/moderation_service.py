from ..models.database_manager import query_db, execute_db
from datetime import datetime

def get_pending_questions():
    """Получить все вопросы на модерации с информацией о создателе и ответами."""
    sql = """
    SELECT q.*, u.username as creator_username, u.email as creator_email
    FROM questions q
    JOIN users u ON q.created_by = u.id
    WHERE q.status = 'pending'
    ORDER BY q.created_at ASC
    """
    rows = query_db(sql)
    questions = []
    for row in rows:
        q = dict(row)
        answers = query_db(
            "SELECT id, answer_text, is_correct FROM answers WHERE question_id = ? ORDER BY id",
            (q['id'],)
        )
        q['answers'] = [dict(a) for a in answers] if answers else []
        questions.append(q)
    return questions

def approve_question(question_id, admin_id):
    execute_db("UPDATE questions SET status = 'approved', moderation_comment = NULL WHERE id = ?", (question_id,))
    return True

def reject_question(question_id, admin_id, reason):
    execute_db("UPDATE questions SET status = 'rejected', moderation_comment = ? WHERE id = ?", (reason, question_id))
    return True

def get_pending_topics():
    sql = """
    SELECT t.*, u.username as creator_username, u.email as creator_email, tc.name as class_name
    FROM topics t
    LEFT JOIN users u ON t.created_by = u.id
    JOIN topic_classes tc ON t.class_id = tc.id
    WHERE t.status = 'pending'
    ORDER BY t.created_at ASC
    """
    rows = query_db(sql)
    return [dict(row) for row in rows] if rows else []

def approve_topic(topic_id, admin_id):
    execute_db("UPDATE topics SET status = 'approved', moderation_comment = NULL WHERE id = ?", (topic_id,))

def reject_topic(topic_id, admin_id, reason):
    execute_db("UPDATE topics SET status = 'rejected', moderation_comment = ? WHERE id = ?", (reason, topic_id))

def create_report(reporter_id, reported_id, reason):
    existing = query_db(
        "SELECT id FROM reports WHERE reporter_user_id = ? AND reported_user_id = ? AND status = 'pending'",
        (reporter_id, reported_id), one=True
    )
    if existing:
        return None, "Вы уже отправили жалобу на этого пользователя"
    report_id = execute_db(
        "INSERT INTO reports (reporter_user_id, reported_user_id, reason) VALUES (?, ?, ?)",
        (reporter_id, reported_id, reason.strip())
    )
    return report_id, None

def get_pending_reports():
    sql = """
    SELECT r.*, 
           ru.username as reporter_username, 
           rued.username as reported_username,
           rued.warnings as reported_warnings,
           rued.is_banned as reported_is_banned
    FROM reports r
    JOIN users ru ON r.reporter_user_id = ru.id
    JOIN users rued ON r.reported_user_id = rued.id
    WHERE r.status = 'pending'
    ORDER BY r.created_at ASC
    """
    rows = query_db(sql)
    return [dict(row) for row in rows] if rows else []

def resolve_report(report_id, admin_id, action, note):
    report = query_db("SELECT reported_user_id FROM reports WHERE id = ?", (report_id,), one=True)
    if not report:
        return False, "Жалоба не найдена"
    user_id = report['reported_user_id']
    if action == 'warning':
        execute_db("UPDATE users SET warnings = warnings + 1 WHERE id = ?", (user_id,))
        user = query_db("SELECT warnings, is_banned FROM users WHERE id = ?", (user_id,), one=True)
        if user and user['warnings'] >= 3 and not user['is_banned']:
            execute_db("UPDATE users SET is_banned = 1 WHERE id = ?", (user_id,))
            note += " (автоматическая блокировка за 3 предупреждения)"
    elif action == 'ban':
        execute_db("UPDATE users SET is_banned = 1 WHERE id = ?", (user_id,))
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    execute_db("""
        UPDATE reports 
        SET status = 'resolved', resolved_by = ?, resolution_note = ?, resolved_at = ?
        WHERE id = ?
    """, (admin_id, note, now, report_id))
    return True, None

def get_user_warnings(user_id):
    user = query_db("SELECT warnings, is_banned FROM users WHERE id = ?", (user_id,), one=True)
    return user['warnings'] if user else 0, user['is_banned'] if user else False

def can_create_content(user_id):
    user = query_db("SELECT is_banned FROM users WHERE id = ?", (user_id,), one=True)
    return user and not user['is_banned']