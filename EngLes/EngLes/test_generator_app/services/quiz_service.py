from ..models.database_manager import query_db, execute_db
from datetime import datetime, timezone
import random
import sqlite3
from datetime import datetime


def generate_new_test_instance(num_questions_to_generate, topic_id):
    """
    Генерирует новый экземпляр теста (только для общих вопросов, без учёта личных).
    """
    question_ids_raw = query_db("SELECT id FROM questions WHERE topic_id = ? AND status = 'approved'", (topic_id,))
    if not question_ids_raw:
        return None

    all_question_ids = [q['id'] for q in question_ids_raw]
    if num_questions_to_generate <= 0:
        return None
    actual_num_to_select = min(num_questions_to_generate, len(all_question_ids))
    if actual_num_to_select == 0:
        return None

    selected_question_ids = random.sample(all_question_ids, actual_num_to_select)

    try:
        test_instance_id = execute_db(
            "INSERT INTO generated_tests (num_questions, topic_id) VALUES (?, ?)",
            (actual_num_to_select, topic_id)
        )
        for q_id in selected_question_ids:
            execute_db(
                "INSERT INTO test_questions (test_id, question_id) VALUES (?, ?)",
                (test_instance_id, q_id)
            )
        return test_instance_id
    except sqlite3.Error as e:
        print(f"Ошибка в generate_new_test_instance: {e}")
        return None


def get_test_questions_for_instance(test_instance_id):
    test_instance = query_db("SELECT id FROM generated_tests WHERE id = ?", 
                             (test_instance_id,), one=True)
    if not test_instance:
        return None

    sql = """
    SELECT q.id, q.question_text
    FROM questions q
    JOIN test_questions tq ON q.id = tq.question_id
    WHERE tq.test_id = ?
    ORDER BY RANDOM()
    """
    questions_raw = query_db(sql, (test_instance_id,))

    if not questions_raw:
        return []

    questions_with_answers = []
    for q in questions_raw:
        question_dict = dict(q)
        answers_raw = query_db("SELECT id, answer_text FROM answers WHERE question_id = ? ORDER BY RANDOM()",
                               (question_dict['id'],))
        question_dict['answers'] = [dict(ans) for ans in answers_raw] if answers_raw else []
        questions_with_answers.append(question_dict)

    return questions_with_answers

def submit_and_evaluate_test(test_instance_id, user_submitted_answers, user_id, attempt_id):
    """
    Проверяет ответы пользователя (поддержка множественных ответов на вопрос).
    user_submitted_answers: {question_id: [answer_id1, answer_id2, ...]}
    """
    print(f"[DEBUG] submit_and_evaluate_test called with {len(user_submitted_answers)} questions")

    attempt = query_db("""
        SELECT id, start_time FROM user_attempts
        WHERE id = ? AND test_instance_id = ? AND end_time IS NULL
    """, (attempt_id, test_instance_id), one=True)

    if not attempt:
        return {'error': 'Активная попытка теста не найдена.'}

    test_question_ids_raw = query_db("SELECT question_id FROM test_questions WHERE test_id = ?",
                                     (test_instance_id,))
    if not test_question_ids_raw:
        return {'error': 'Для этого теста не найдено вопросов.'}

    actual_test_question_ids = {tq['question_id'] for tq in test_question_ids_raw}
    print(f"[DEBUG] Actual question IDs: {actual_test_question_ids}")

    if len(user_submitted_answers) != len(actual_test_question_ids):
        return {'error': f'Вы ответили не на все вопросы. Ожидалось {len(actual_test_question_ids)}, получено {len(user_submitted_answers)}.'}

    score = 0
    user_answers_data = []

    for question_id, selected_ids in user_submitted_answers.items():
        if question_id not in actual_test_question_ids:
            continue

        correct_rows = query_db("SELECT id FROM answers WHERE question_id = ? AND is_correct = 1", (question_id,))
        correct_set = {row['id'] for row in correct_rows}
        selected_set = set(selected_ids)

        print(f"[DEBUG] Question {question_id}: correct_set={correct_set}, selected_set={selected_set}")

        is_correct = 1 if selected_set == correct_set else 0
        if is_correct:
            score += 1
            print(f"[DEBUG] Question {question_id} CORRECT")
        else:
            print(f"[DEBUG] Question {question_id} INCORRECT")

        for ans_id in selected_ids:
            user_answers_data.append({
                'question_id': question_id,
                'selected_answer_id': ans_id,
                'is_correct': is_correct
            })

    total_questions = len(actual_test_question_ids)
    print(f"[DEBUG] Final score: {score}/{total_questions}")

    try:
        now_utc = datetime.now(timezone.utc)
        end_time_str = now_utc.strftime('%Y-%m-%d %H:%M:%S')
        execute_db("""
            UPDATE user_attempts
            SET score = ?, end_time = ?, total_questions_in_test = ?
            WHERE id = ?
        """, (score, end_time_str, total_questions, attempt_id))

        for ans in user_answers_data:
            execute_db("""
                INSERT INTO user_answers (attempt_id, question_id, selected_answer_id, is_correct)
                VALUES (?, ?, ?, ?)
            """, (attempt_id, ans['question_id'], ans['selected_answer_id'], ans['is_correct']))

        start_dt = datetime.strptime(attempt['start_time'], '%Y-%m-%d %H:%M:%S')
        start_dt = start_dt.replace(tzinfo=timezone.utc)
        duration_seconds = (now_utc - start_dt).total_seconds()

        return {
            'attempt_id': attempt_id,
            'test_instance_id': test_instance_id,
            'score': score,
            'total_questions_in_test': total_questions,
            'duration_seconds': duration_seconds,
            'duration_formatted': format_duration(duration_seconds),
            'user_id': user_id,
            'is_anonymous': user_id is None,
            'attempt_timestamp': attempt['start_time']   
        }

    except Exception as e:
        print(f"Ошибка при сохранении результатов теста: {e}")
        return {'error': f'Не удалось сохранить результаты: {e}'}


def format_duration(seconds):
    """Форматирует время в секундах в читаемый вид."""
    if seconds is None:
        return "—"
    seconds = int(round(seconds))
    if seconds <= 0:
        return "0 сек"
    minutes = seconds // 60
    secs = seconds % 60
    if minutes > 0:
        return f"{minutes} мин {secs} сек"
    else:
        return f"{secs} сек"


def evaluate_test_anonymous(test_instance_id, user_submitted_answers):
    """Оценивает тест для анонимного пользователя."""
    result = submit_and_evaluate_test(test_instance_id, user_submitted_answers, user_id=None, attempt_id=None)
    if result and 'error' not in result:
        result['is_anonymous'] = True
        result['user_id'] = None
        return result
    return result


def calculate_average_speed_per_question(attempt_id):
    """Рассчитывает среднюю скорость на вопрос для попытки."""
    attempt = query_db("""
        SELECT 
            CASE 
                WHEN end_time IS NOT NULL AND start_time IS NOT NULL 
                THEN (JULIANDAY(end_time) - JULIANDAY(start_time)) * 86400.0
                ELSE NULL 
            END as duration_seconds,
            total_questions_in_test
        FROM user_attempts
        WHERE id = ?
    """, (attempt_id,), one=True)
    
    if not attempt or attempt['duration_seconds'] is None:
        return None
    
    duration = attempt['duration_seconds']
    total_questions = attempt['total_questions_in_test']
    
    if total_questions > 0:
        return duration / total_questions
    return None


def generate_test_instance_multiple_topics(topic_question_map, user_id=None, source='public', is_admin=False):
    """
    Генерирует тест из нескольких тем с учётом источника (public/private/both).
    """
    all_selected_question_ids = []
    for topic_id, count in topic_question_map.items():
        if is_admin:
            condition = "topic_id = ?"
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

        question_ids_raw = query_db(f"SELECT id FROM questions WHERE {condition}", params)
        if not question_ids_raw:
            continue
        ids = [q['id'] for q in question_ids_raw]
        selected = ids if len(ids) <= count else random.sample(ids, count)
        all_selected_question_ids.extend(selected)

    if not all_selected_question_ids:
        return None

    random.shuffle(all_selected_question_ids)

    try:
        test_instance_id = execute_db(
            "INSERT INTO generated_tests (num_questions) VALUES (?)",
            (len(all_selected_question_ids),)
        )
        for q_id in all_selected_question_ids:
            execute_db(
                "INSERT INTO test_questions (test_id, question_id) VALUES (?, ?)",
                (test_instance_id, q_id)
            )
        return test_instance_id
    except sqlite3.Error as e:
        print(f"Ошибка в generate_test_instance_multiple_topics: {e}")
        return None
    
def generate_private_test(user_id, num_questions, topic_id=None):
    from ..services.question_service import get_random_private_questions
    q_ids = get_random_private_questions(user_id, num_questions, topic_id)
    if not q_ids:
        return None
    try:
        test_id = execute_db(
            "INSERT INTO generated_tests (num_questions) VALUES (?)",
            (len(q_ids),)
        )
        for qid in q_ids:
            execute_db(
                "INSERT INTO test_questions (test_id, question_id) VALUES (?, ?)",
                (test_id, qid)
            )
        return test_id
    except sqlite3.Error as e:
        print(f"Ошибка в generate_private_test: {e}")
        return None