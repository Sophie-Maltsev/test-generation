import json
import random
from flask import jsonify
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from ..services import quiz_service, question_service, topic_service
from ..models.database_manager import query_db, execute_db
from ..services.user_service import get_user_by_id

quiz_routes_bp = Blueprint('quiz_bp', __name__, template_folder='../templates')

@quiz_routes_bp.route('/')
def index_page():
    return render_template('index.html')

@quiz_routes_bp.route('/test/start', methods=['GET'])
def start_new_test_page():
    user_id = session.get('user_id')
    user = get_user_by_id(user_id) if user_id else None
    is_admin = (user and user['role'] == 'admin') if user else False

    if is_admin:
        all_topics = topic_service.get_all_topics_for_select()
    else:
        all_topics = topic_service.get_available_topics_for_select(user_id=user_id, is_admin=False)

    topics_by_class = {}
    topic_question_counts = {}
    for t in all_topics:
        class_name = t['class_name']
        if class_name not in topics_by_class:
            topics_by_class[class_name] = []
        topic_data = dict(t)
        count = question_service.count_total_questions(
            topic_id=t['id'],
            is_admin=is_admin,
            source='public',
            user_id=user_id
        )
        topic_data['question_count'] = count
        topic_question_counts[str(t['id'])] = count
        topics_by_class[class_name].append(topic_data)

    topics_json = json.dumps(topics_by_class, ensure_ascii=False)

    return render_template('start_test.html',
                           topics_by_class=topics_by_class,
                           topics_json=topics_json,
                           topic_question_counts=topic_question_counts)

@quiz_routes_bp.route('/test/generate', methods=['POST'])
def generate_test_action():
    topics_data_str = request.form.get('topics_data')
    if not topics_data_str:
        flash('Не выбраны темы', 'error')
        return redirect(url_for('quiz_bp.start_new_test_page'))

    try:
        topics_data = json.loads(topics_data_str)
    except:
        flash('Некорректные данные', 'error')
        return redirect(url_for('quiz_bp.start_new_test_page'))

    if not topics_data:
        flash('Не выбрано ни одной темы', 'error')
        return redirect(url_for('quiz_bp.start_new_test_page'))

    question_source = request.form.get('question_source', 'public')
    user_id = session.get('user_id')
    user = get_user_by_id(user_id) if user_id else None
    is_admin = (user and user['role'] == 'admin') if user else False

    topic_question_map = {}
    total_questions = 0
    for item in topics_data:
        topic_id = int(item['topic_id'])
        count = int(item['count'])

        available = question_service.count_total_questions(
            topic_id=topic_id,
            is_admin=is_admin,
            source=question_source,
            user_id=user_id
        )
        if available == 0:
            flash(f'В теме "{topic_service.get_topic_by_id(topic_id)["name"]}" нет вопросов', 'error')
            return redirect(url_for('quiz_bp.start_new_test_page'))

        actual_count = min(count, available)
        if actual_count < count:
            flash(f'В теме "{topic_service.get_topic_by_id(topic_id)["name"]}" только {available} вопросов. Будет выбрано {actual_count}.', 'info')
        topic_question_map[topic_id] = actual_count
        total_questions += actual_count

    if total_questions == 0:
        flash('Не удалось набрать ни одного вопроса', 'error')
        return redirect(url_for('quiz_bp.start_new_test_page'))

    test_instance_id = quiz_service.generate_test_instance_multiple_topics(
        topic_question_map=topic_question_map,
        user_id=user_id,
        source=question_source,
        is_admin=is_admin
    )

    if test_instance_id:
        flash(f'Тест успешно сгенерирован! Всего вопросов: {total_questions}', 'success')
        session['current_test_instance_id'] = test_instance_id
        session.pop('current_attempt_id', None)
        return redirect(url_for('quiz_bp.take_test_page', test_instance_id=test_instance_id))
    else:
        flash('Ошибка при генерации теста.', 'error')
        return redirect(url_for('quiz_bp.start_new_test_page'))

@quiz_routes_bp.route('/test/<int:test_instance_id>/take', methods=['GET'])
def take_test_page(test_instance_id):
    """Страница прохождения теста."""
    questions_for_test = quiz_service.get_test_questions_for_instance(test_instance_id)

    if questions_for_test is None:
        flash(f'Тест с ID {test_instance_id} не найден.', 'error')
        session.pop('current_test_instance_id', None)
        session.pop('current_attempt_id', None)
        return redirect(url_for('quiz_bp.start_new_test_page'))

    if not questions_for_test:
        flash('Для этого теста не найдено вопросов.', 'error')
        session.pop('current_test_instance_id', None)
        session.pop('current_attempt_id', None)
        return redirect(url_for('quiz_bp.start_new_test_page'))

    user_id = session.get('user_id')
    current_attempt_id = session.get('current_attempt_id')

    attempt = None
    if current_attempt_id:
        attempt = query_db("""
            SELECT id, test_instance_id, end_time
            FROM user_attempts
            WHERE id = ? AND end_time IS NULL
        """, (current_attempt_id,), one=True)
        if attempt and attempt['test_instance_id'] != test_instance_id:
            attempt = None

    if not attempt:
        start_time = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        attempt_id = execute_db("""
            INSERT INTO user_attempts (user_id, test_instance_id, start_time)
            VALUES (?, ?, ?)
        """, (user_id, test_instance_id, start_time))
        session['current_attempt_id'] = attempt_id
        print(f"Created new attempt_id={attempt_id}")
    else:
        attempt_id = attempt['id']

    return render_template('take_test.html',
                           questions_with_answers=questions_for_test,
                           test_instance_id=test_instance_id)

@quiz_routes_bp.route('/test/<int:test_instance_id>/submit', methods=['POST'])
def submit_test_action(test_instance_id):
    """Обработка отправленных ответов, завершение теста."""
    user_id = session.get('user_id')
    attempt_id = session.get('current_attempt_id')

    if not attempt_id:
        flash('Не найдена активная попытка теста.', 'error')
        return redirect(url_for('quiz_bp.start_new_test_page'))

    user_submitted_answers = {}
    for key, value in request.form.items():
        if key.startswith('answer_'):
            parts = key.split('_')
            if len(parts) >= 3:
                try:
                    question_id = int(parts[1])
                    answer_id = int(value)
                    if question_id not in user_submitted_answers:
                        user_submitted_answers[question_id] = []
                    user_submitted_answers[question_id].append(answer_id)
                except ValueError:
                    flash('Некорректные данные в ответах.', 'error')
                    return redirect(url_for('quiz_bp.take_test_page', test_instance_id=test_instance_id))

    if not user_submitted_answers:
        flash('Вы не ответили ни на один вопрос.', 'warning')
        return redirect(url_for('quiz_bp.take_test_page', test_instance_id=test_instance_id))

    evaluation_result = quiz_service.submit_and_evaluate_test(
        test_instance_id=test_instance_id,
        user_submitted_answers=user_submitted_answers,
        user_id=user_id,
        attempt_id=attempt_id
    )

    if evaluation_result and 'error' not in evaluation_result:
        flash('Тест успешно завершен!', 'success')
        session.pop('current_test_instance_id', None)
        session.pop('current_attempt_id', None)
        if not user_id:
            session['last_anonymous_result'] = evaluation_result
        return render_template('test_results.html',
                               attempt=evaluation_result,
                               is_anonymous=(user_id is None))
    else:
        error_message = evaluation_result.get('error', 'Ошибка при проверке теста.') if evaluation_result else 'Не удалось обработать результаты.'
        flash(error_message, 'error')
        return redirect(url_for('quiz_bp.take_test_page', test_instance_id=test_instance_id))
    
@quiz_routes_bp.route('/test/private', methods=['GET', 'POST'])
def private_test_page():
    user_id = session.get('user_id')
    if not user_id:
        flash('Требуется авторизация для доступа к личному банку', 'error')
        return redirect(url_for('auth_bp.login_page'))

    from ..services.topic_service import get_private_topics_for_user
    from ..models.database_manager import query_db

    if request.method == 'POST':
        num_questions = int(request.form.get('num_questions', 5))
        topic_id = request.form.get('topic_id')
        if topic_id:
            topic_id = int(topic_id)
        count_row = query_db(
            "SELECT COUNT(*) as cnt FROM questions WHERE user_id = ? AND is_private = 1",
            (user_id,), one=True
        )
        if topic_id:
            count_row = query_db(
                "SELECT COUNT(*) as cnt FROM questions WHERE user_id = ? AND is_private = 1 AND topic_id = ?",
                (user_id, topic_id), one=True
            )
        count = count_row['cnt'] if count_row else 0
        if count == 0:
            flash('Нет личных вопросов в выбранной теме. Создайте их, поставив галочку "Личный вопрос".', 'warning')
            return redirect(url_for('quiz_bp.private_test_page'))
        actual = min(num_questions, count)
        if actual < num_questions:
            flash(f'Доступно только {count} вопросов. Будет использовано {actual}.', 'info')
        test_id = quiz_service.generate_private_test(user_id, actual, topic_id)
        if test_id:
            session['current_test_instance_id'] = test_id
            session.pop('current_attempt_id', None)
            return redirect(url_for('quiz_bp.take_test_page', test_instance_id=test_id))
        else:
            flash('Ошибка генерации теста', 'error')
            return redirect(url_for('quiz_bp.private_test_page'))

    count_row = query_db(
        "SELECT COUNT(*) as cnt FROM questions WHERE user_id = ? AND is_private = 1",
        (user_id,), one=True
    )
    count = count_row['cnt'] if count_row else 0
    topics = get_private_topics_for_user(user_id)
    return render_template('start_private_test.html', question_count=count, topics=topics)

@quiz_routes_bp.route('/api/private-questions-count')
def api_private_questions_count():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'count': 0})
    topic_id = request.args.get('topic_id', type=int)
    if topic_id:
        row = query_db("SELECT COUNT(*) as cnt FROM questions WHERE user_id = ? AND is_private = 1 AND topic_id = ?", (user_id, topic_id), one=True)
    else:
        row = query_db("SELECT COUNT(*) as cnt FROM questions WHERE user_id = ? AND is_private = 1", (user_id,), one=True)
    return jsonify({'count': row['cnt'] if row else 0})