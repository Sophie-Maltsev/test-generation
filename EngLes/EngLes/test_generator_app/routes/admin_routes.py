from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps

from ..services import question_service, topic_service
from ..services.user_service import get_user_by_id
from ..models.database_manager import query_db, execute_db
from ..services.moderation_service import (
    get_pending_questions, approve_question, reject_question,
    get_pending_topics, approve_topic, reject_topic,
    get_pending_reports, resolve_report
)

admin_routes_bp = Blueprint('admin_bp', __name__)


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Требуется авторизация', 'error')
            return redirect(url_for('auth_bp.login_page'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Требуется авторизация', 'error')
            return redirect(url_for('auth_bp.login_page'))
        user = get_user_by_id(session['user_id'])
        if not user or user['role'] != 'admin':
            flash('Доступ запрещён', 'error')
            return redirect(url_for('main.main_page'))
        return f(*args, **kwargs)
    return decorated_function


def get_current_user():
    if 'user_id' not in session:
        return None
    return get_user_by_id(session['user_id'])



@admin_routes_bp.route('/topics')
@login_required
def manage_topics_page():
    user = get_current_user()
    is_admin = (user['role'] == 'admin')
    if is_admin:
        topics = topic_service.get_topics_by_class(is_admin=True)   
        classes = topic_service.get_all_classes()
    else:
        topics = topic_service.get_topics_by_class(class_id=2, user_id=user['id'], is_admin=False)
        classes = [{'id': 2, 'name': 'Развлечение'}]
    return render_template('manage_topics.html', topics=topics, classes=classes, is_admin=is_admin)


@admin_routes_bp.route('/topics/add', methods=['POST'])
@login_required
def add_topic_action():
    user = get_current_user()
    is_admin = (user['role'] == 'admin')
    name = request.form.get('name', '').strip()
    class_id_str = request.form.get('class_id')
    description = request.form.get('description', '').strip()
    is_private = request.form.get('is_private') == '1'

    if not name:
        flash('Название темы обязательно', 'error')
        return redirect(url_for('admin_bp.manage_topics_page'))

    if not is_admin:
        class_id = 2
    else:
        try:
            class_id = int(class_id_str) if class_id_str else None
        except (ValueError, TypeError):
            flash('Некорректный класс', 'error')
            return redirect(url_for('admin_bp.manage_topics_page'))

    topic_id = topic_service.create_topic(
        name, class_id, description, user['id'],
        user_is_admin=is_admin, is_private=is_private
    )
    if topic_id:
        if is_private:
            flash('Личная тема создана и сразу доступна.', 'success')
        elif not is_admin:
            flash('Тема отправлена на модерацию и будет опубликована после проверки администратором.', 'info')
        else:
            flash('Тема успешно добавлена', 'success')
    else:
        flash('Ошибка при добавлении темы (возможно, такая тема уже существует)', 'error')

    return redirect(url_for('admin_bp.manage_topics_page'))


@admin_routes_bp.route('/topics/edit/<int:topic_id>', methods=['POST'])
@login_required
def edit_topic_action(topic_id):
    user = get_current_user()
    is_admin = (user['role'] == 'admin')
    name = request.form.get('name', '').strip()
    class_id_str = request.form.get('class_id')
    description = request.form.get('description', '').strip()

    if not name:
        flash('Название темы обязательно', 'error')
        return redirect(url_for('admin_bp.manage_topics_page'))

    class_id = None
    if is_admin:
        try:
            class_id = int(class_id_str)
        except ValueError:
            flash('Некорректный класс', 'error')
            return redirect(url_for('admin_bp.manage_topics_page'))

    if topic_service.update_topic(topic_id, name, class_id, description, user['id'], is_admin):
        flash('Тема успешно обновлена', 'success')
    else:
        flash('Ошибка при обновлении темы или недостаточно прав', 'error')
    return redirect(url_for('admin_bp.manage_topics_page'))


@admin_routes_bp.route('/topics/delete/<int:topic_id>', methods=['POST'])
@login_required
def delete_topic_action(topic_id):
    user = get_current_user()
    is_admin = (user['role'] == 'admin')
    success, error = topic_service.delete_topic(topic_id, user['id'], is_admin)
    if success:
        flash('Тема удалена', 'success')
    else:
        flash(error or 'Ошибка при удалении темы', 'error')
    return redirect(url_for('admin_bp.manage_topics_page'))



@admin_routes_bp.route('/')
@admin_routes_bp.route('/questions')
@login_required
def manage_questions_page():
    user = get_current_user()
    is_admin = (user['role'] == 'admin')
    filter_type = request.args.get('filter', 'all')
    
    if filter_type == 'private':
        questions = question_service.get_private_questions_only(user_id=user['id'])
    else:
        questions = question_service.get_all_questions_with_details(
            user_id=user['id'],
            is_admin=is_admin
        )
    return render_template('manage_questions.html', questions=questions, is_admin=is_admin, filter=filter_type)


@admin_routes_bp.route('/questions/add', methods=['GET', 'POST'])
@login_required
def add_question_page():
    user = get_current_user()
    is_admin = (user['role'] == 'admin')

    topics = topic_service.get_available_topics_for_select(user_id=user['id'], is_admin=is_admin)
    topics_grouped = {}
    for t in topics:
        class_name = t['class_name']
        if class_name not in topics_grouped:
            topics_grouped[class_name] = []
        topics_grouped[class_name].append(t)

    if request.method == 'POST':
        question_text = request.form.get('question_text', '').strip()
        topic_id_str = request.form.get('topic_id', '')
        is_private = request.form.get('is_private') == '1'

        topic_id = None
        if topic_id_str:
            try:
                topic_id = int(topic_id_str)
            except ValueError:
                flash('Некорректная тема', 'error')
                return render_template('question_form.html',
                                       form_title="Добавить новый вопрос",
                                       topics_grouped=topics_grouped,
                                       question=request.form)

        correct_indices = request.form.getlist('correct_answers')
        try:
            correct_indices = [int(i) for i in correct_indices]
        except ValueError:
            flash('Некорректные данные о правильных ответах', 'error')
            return render_template('question_form.html',
                                   form_title="Добавить новый вопрос",
                                   topics_grouped=topics_grouped,
                                   question=request.form)

        answers_data = []
        answer_count = 0
        for i in range(4):
            ans_text_key = f'answer_text_{i}'
            if ans_text_key in request.form and request.form[ans_text_key].strip():
                answer_text = request.form[ans_text_key].strip()
                is_correct = 1 if i in correct_indices else 0
                answers_data.append({'text': answer_text, 'is_correct': is_correct})
                answer_count += 1

        if not question_text:
            flash('Текст вопроса не может быть пустым.', 'error')
        elif answer_count < 2:
            flash('Вопрос должен иметь как минимум два варианта ответа.', 'error')
        else:
            question_id = question_service.add_new_question(
                question_text, topic_id, answers_data, user['id'],
                is_admin=is_admin, is_private=is_private
            )
            if question_id:
                if is_private:
                    flash('Личный вопрос создан и сразу доступен.', 'success')
                elif not is_admin:
                    flash('Вопрос отправлен на модерацию и будет опубликован после проверки администратором.', 'info')
                else:
                    flash('Вопрос успешно добавлен!', 'success')
                return redirect(url_for('admin_bp.manage_questions_page'))
            else:
                flash('Ошибка при добавлении вопроса. Проверьте введенные данные.', 'error')

        return render_template('question_form.html',
                               form_title="Добавить новый вопрос",
                               topics_grouped=topics_grouped,
                               question=request.form,
                               answers_submitted=answers_data)

    return render_template('question_form.html',
                           form_title="Добавить новый вопрос",
                           topics_grouped=topics_grouped)


@admin_routes_bp.route('/questions/edit/<int:question_id>', methods=['GET', 'POST'])
@login_required
def edit_question_page(question_id):
    user = get_current_user()
    is_admin = (user['role'] == 'admin')

    question = question_service.get_question_by_id_with_answers(question_id, user['id'], is_admin)
    if not question:
        flash('Вопрос не найден или у вас нет прав на его редактирование.', 'error')
        return redirect(url_for('admin_bp.manage_questions_page'))

    topics = topic_service.get_available_topics_for_select(user_id=user['id'], is_admin=is_admin)
    topics_grouped = {}
    for t in topics:
        class_name = t['class_name']
        if class_name not in topics_grouped:
            topics_grouped[class_name] = []
        topics_grouped[class_name].append(t)

    if request.method == 'POST':
        if not question_service.can_edit_question(question_id, user['id'], is_admin):
            flash('У вас нет прав на редактирование этого вопроса.', 'error')
            return redirect(url_for('admin_bp.manage_questions_page'))

        question_text = request.form.get('question_text', '').strip()
        topic_id_str = request.form.get('topic_id', '')
        is_private = request.form.get('is_private') == '1'

        topic_id = None
        if topic_id_str:
            try:
                topic_id = int(topic_id_str)
            except ValueError:
                flash('Некорректная тема', 'error')
                return render_template('question_form.html',
                                       form_title="Редактировать вопрос",
                                       topics_grouped=topics_grouped,
                                       question=question)

        correct_indices = request.form.getlist('correct_answers')
        try:
            correct_indices = [int(i) for i in correct_indices]
        except ValueError:
            flash('Некорректные данные о правильных ответах', 'error')
            return render_template('question_form.html',
                                   form_title="Редактировать вопрос",
                                   topics_grouped=topics_grouped,
                                   question=question)

        new_answers_data = []
        answer_count = 0
        for i in range(4):
            ans_text_key = f'answer_text_{i}'
            if ans_text_key in request.form and request.form[ans_text_key].strip():
                answer_text = request.form[ans_text_key].strip()
                is_correct = 1 if i in correct_indices else 0
                new_answers_data.append({'text': answer_text, 'is_correct': is_correct})
                answer_count += 1

        if not question_text:
            flash('Текст вопроса не может быть пустым.', 'error')
        elif answer_count < 2:
            flash('Вопрос должен иметь как минимум два варианта ответа.', 'error')
        else:
            success = question_service.update_existing_question(
                question_id, question_text, topic_id, new_answers_data,
                user['id'], is_admin, is_private
            )
            if success:
                flash('Вопрос успешно обновлен!', 'success')
                return redirect(url_for('admin_bp.manage_questions_page'))
            else:
                flash('Ошибка при обновлении вопроса.', 'error')

        return render_template('question_form.html',
                               form_title="Редактировать вопрос",
                               topics_grouped=topics_grouped,
                               question=question)

    return render_template('question_form.html',
                           form_title="Редактировать вопрос",
                           topics_grouped=topics_grouped,
                           question=question)


@admin_routes_bp.route('/questions/delete/<int:question_id>', methods=['POST'])
@login_required
def delete_question_action(question_id):
    user = get_current_user()
    is_admin = (user['role'] == 'admin')
    success = question_service.delete_question_by_id(question_id, user['id'], is_admin)
    if success:
        flash('Вопрос успешно удален.', 'success')
    else:
        flash('Ошибка при удалении вопроса или недостаточно прав.', 'error')
    return redirect(url_for('admin_bp.manage_questions_page'))



@admin_routes_bp.route('/moderation/questions')
@admin_required
def moderation_questions_page():
    questions = get_pending_questions()
    return render_template('admin/moderation_questions.html', questions=questions)


@admin_routes_bp.route('/moderation/questions/<int:question_id>/approve', methods=['POST'])
@admin_required
def approve_question_action(question_id):
    approve_question(question_id, session['user_id'])
    flash('Вопрос одобрен', 'success')
    return redirect(url_for('admin_bp.moderation_questions_page'))


@admin_routes_bp.route('/moderation/questions/<int:question_id>/reject', methods=['POST'])
@admin_required
def reject_question_action(question_id):
    reason = request.form.get('reason', '').strip()
    if not reason:
        flash('Укажите причину отклонения', 'error')
        return redirect(url_for('admin_bp.moderation_questions_page'))
    reject_question(question_id, session['user_id'], reason)
    flash('Вопрос отклонён', 'success')
    return redirect(url_for('admin_bp.moderation_questions_page'))


@admin_routes_bp.route('/moderation/topics')
@admin_required
def moderation_topics_page():
    topics = get_pending_topics()
    return render_template('admin/moderation_topics.html', topics=topics)


@admin_routes_bp.route('/moderation/topics/<int:topic_id>/approve', methods=['POST'])
@admin_required
def approve_topic_action(topic_id):
    approve_topic(topic_id, session['user_id'])
    flash('Тема одобрена', 'success')
    return redirect(url_for('admin_bp.moderation_topics_page'))


@admin_routes_bp.route('/moderation/topics/<int:topic_id>/reject', methods=['POST'])
@admin_required
def reject_topic_action(topic_id):
    reason = request.form.get('reason', '').strip()
    if not reason:
        flash('Укажите причину отклонения', 'error')
        return redirect(url_for('admin_bp.moderation_topics_page'))
    reject_topic(topic_id, session['user_id'], reason)
    flash('Тема отклонена', 'success')
    return redirect(url_for('admin_bp.moderation_topics_page'))


@admin_routes_bp.route('/moderation/reports')
@admin_required
def moderation_reports_page():
    reports = get_pending_reports()
    return render_template('admin/moderation_reports.html', reports=reports)


@admin_routes_bp.route('/moderation/reports/<int:report_id>/resolve', methods=['POST'])
@admin_required
def resolve_report_action(report_id):
    action = request.form.get('action')
    note = request.form.get('note', '').strip()
    if action not in ('warning', 'ban'):
        flash('Некорректное действие', 'error')
        return redirect(url_for('admin_bp.moderation_reports_page'))
    success, error = resolve_report(report_id, session['user_id'], action, note)
    if success:
        flash('Жалоба обработана', 'success')
    else:
        flash(error, 'error')
    return redirect(url_for('admin_bp.moderation_reports_page'))



@admin_routes_bp.route('/users')
@admin_required
def users_list_page():
    users = query_db("SELECT id, username, email, role, is_banned, warnings, created_at FROM users ORDER BY id")
    return render_template('admin/users_list.html', users=users)


@admin_routes_bp.route('/users/<int:user_id>/ban', methods=['POST'])
@admin_required
def ban_user_action(user_id):
    if user_id == session['user_id']:
        flash('Нельзя заблокировать самого себя', 'error')
        return redirect(url_for('admin_bp.users_list_page'))
    execute_db("UPDATE users SET is_banned = 1 WHERE id = ?", (user_id,))
    flash('Пользователь заблокирован', 'success')
    return redirect(url_for('admin_bp.users_list_page'))


@admin_routes_bp.route('/users/<int:user_id>/unban', methods=['POST'])
@admin_required
def unban_user_action(user_id):
    execute_db("UPDATE users SET is_banned = 0, warnings = 0 WHERE id = ?", (user_id,))
    flash('Пользователь разблокирован', 'success')
    return redirect(url_for('admin_bp.users_list_page'))


@admin_routes_bp.route('/users/<int:user_id>/warn', methods=['POST'])
@admin_required
def warn_user_action(user_id):
    if user_id == session['user_id']:
        flash('Нельзя выдать предупреждение самому себе', 'error')
        return redirect(url_for('admin_bp.users_list_page'))
    execute_db("UPDATE users SET warnings = warnings + 1 WHERE id = ?", (user_id,))
    user = query_db("SELECT warnings FROM users WHERE id = ?", (user_id,), one=True)
    if user and user['warnings'] >= 3:
        execute_db("UPDATE users SET is_banned = 1 WHERE id = ?", (user_id,))
        flash('Пользователь получил 3 предупреждения и был автоматически заблокирован', 'warning')
    else:
        flash('Предупреждение выдано', 'success')
    return redirect(url_for('admin_bp.users_list_page'))