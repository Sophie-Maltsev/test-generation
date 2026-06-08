from ..models.database_manager import query_db

def get_user_statistics(user_id):
    """Возвращает статистику пользователя"""
    
    total_tests_result = query_db(
        "SELECT COUNT(*) as count FROM user_attempts WHERE user_id = ?", 
        (user_id,), one=True
    )
    total_tests = total_tests_result['count'] if total_tests_result else 0
    
    avg_score_result = query_db("""
        SELECT AVG(score * 100.0 / total_questions_in_test) as avg_score 
        FROM user_attempts 
        WHERE user_id = ? AND total_questions_in_test > 0
    """, (user_id,), one=True)
    
    average_score = round(avg_score_result['avg_score'], 2) if avg_score_result and avg_score_result['avg_score'] is not None else 0
    
    recent_attempts = query_db("""
        SELECT ua.id, ua.score, ua.total_questions_in_test, ua.attempt_timestamp, ua.test_instance_id
        FROM user_attempts ua
        WHERE ua.user_id = ?
        ORDER BY ua.attempt_timestamp DESC
        LIMIT 5
    """, (user_id,))
    
    return {
        'total_tests': total_tests,
        'average_score': average_score,
        'recent_attempts': [dict(attempt) for attempt in recent_attempts] if recent_attempts else []
    }

def get_attempt_details(attempt_id, user_id):
    """Возвращает детали попытки прохождения теста (поддержка множественных ответов)"""
    
    attempt = query_db("""
        SELECT ua.*, gt.num_questions
        FROM user_attempts ua
        JOIN generated_tests gt ON ua.test_instance_id = gt.id
        WHERE ua.id = ? AND ua.user_id = ?
    """, (attempt_id, user_id), one=True)
    
    if not attempt:
        return None

    user_answers_raw = query_db("""
        SELECT ua.question_id, ua.selected_answer_id, ua.is_correct,
               q.question_text, q.topic,
               a.answer_text as selected_answer_text
        FROM user_answers ua
        JOIN questions q ON ua.question_id = q.id
        JOIN answers a ON ua.selected_answer_id = a.id
        WHERE ua.attempt_id = ?
        ORDER BY ua.question_id
    """, (attempt_id,))

    if not user_answers_raw:
        return {'attempt': dict(attempt), 'answers': []}

    grouped = {}
    for ans in user_answers_raw:
        qid = ans['question_id']
        if qid not in grouped:
            correct_answers = query_db(
                "SELECT answer_text FROM answers WHERE question_id = ? AND is_correct = 1 ORDER BY id",
                (qid,)
            )
            grouped[qid] = {
                'question_id': qid,
                'question_text': ans['question_text'],
                'topic': ans['topic'],
                'selected_answers': [],
                'correct_answers': [c['answer_text'] for c in correct_answers],
                'is_correct': ans['is_correct']  
            }
        grouped[qid]['selected_answers'].append(ans['selected_answer_text'])

    answers_list = list(grouped.values())
    
    return {
        'attempt': dict(attempt),
        'answers': answers_list
    }

def get_user_topic_stats(user_id):
    """
    Возвращает статистику пользователя по темам класса 'Обучение' (class_id=1).
    Данные собираются из пройденных тестов через темы вопросов.
    """
    sql = """
        SELECT 
            t.id as topic_id,
            t.name as topic_name,
            COUNT(DISTINCT ua.id) as tests_count,
            ROUND(AVG(ua.score * 100.0 / ua.total_questions_in_test), 2) as avg_score,
            MAX(ua.score * 100.0 / ua.total_questions_in_test) as best_score
        FROM user_attempts ua
        JOIN test_questions tq ON ua.test_instance_id = tq.test_id
        JOIN questions q ON tq.question_id = q.id
        JOIN topics t ON q.topic_id = t.id
        JOIN topic_classes tc ON t.class_id = tc.id
        WHERE ua.user_id = ? 
          AND tc.id = 1
          AND ua.score IS NOT NULL
          AND ua.end_time IS NOT NULL
        GROUP BY t.id, t.name
        ORDER BY tests_count DESC
    """
    rows = query_db(sql, (user_id,))
    return [dict(row) for row in rows] if rows else []