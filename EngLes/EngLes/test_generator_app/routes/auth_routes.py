from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
import os
import uuid
from werkzeug.utils import secure_filename
from ..services.user_service import create_user, get_user_by_username, get_user_by_email, verify_password, update_user_avatar, get_user_avatar, get_user_by_id
from ..services.stats_service import get_user_statistics, get_attempt_details, get_user_topic_stats
from ..services.moderation_service import create_report

auth_bp = Blueprint('auth_bp', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  

def allowed_file(filename):
    """Проверяет расширение файла"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@auth_bp.route('/login', methods=['GET', 'POST'])
def login_page():
    """Обрабатывает вход пользователя"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = get_user_by_username(username)
        if user and verify_password(user, password):
            if user['is_banned']:
                flash('Ваш аккаунт заблокирован. Обратитесь к администратору.', 'error')
                return render_template('login.html')
            
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['avatar_filename'] = user['avatar_filename']
            session['role'] = user['role']  
            flash('Вы успешно вошли!', 'success')
            return redirect(url_for('main.main_page'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register_page():
    """Обрабатывает регистрацию пользователя"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        errors = []
        
        if not username or not email or not password:
            errors.append('Все поля обязательны для заполнения')
        elif len(username) < 3:
            errors.append('Имя пользователя должно быть не менее 3 символов')
        elif len(password) < 6:
            errors.append('Пароль должен быть не менее 6 символов')
        elif password != confirm_password:
            errors.append('Пароли не совпадают')
        
        if get_user_by_username(username):
            errors.append('Такой пользователь уже существует')
        if get_user_by_email(email):
            errors.append('Такая почта уже используется')
        
        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            user_id = create_user(username, email, password)
            if user_id:
                flash('Вы успешно зарегистрировались! Теперь вы можете войти.', 'success')
                return redirect(url_for('auth_bp.login_page'))
            else:
                flash('Ошибка при регистрации. Попробуйте еще раз.', 'error')
    
    return render_template('register.html')

@auth_bp.route('/logout')
def logout():
    """Выход пользователя"""
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('main.main_page'))

@auth_bp.route('/profile')
def profile_page():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('auth_bp.login_page'))
    
    statistics = get_user_statistics(session['user_id'])
    topic_stats = get_user_topic_stats(session['user_id'])
    avatar_filename = get_user_avatar(session['user_id'])
    user_avatar_url = url_for('static', filename=f'avatars/{avatar_filename}') if avatar_filename else None
    
    return render_template('profile.html',
                           statistics=statistics,
                           topic_stats=topic_stats,
                           user_avatar_url=user_avatar_url)

@auth_bp.route('/profile/upload_avatar', methods=['POST'])
def upload_avatar():
    """Загрузка аватарки пользователя"""
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('auth_bp.login_page'))
    
    if 'avatar' not in request.files:
        flash('Файл не выбран', 'error')
        return redirect(url_for('auth_bp.profile_page'))
    
    file = request.files['avatar']
    
    if file.filename == '':
        flash('Файл не выбран', 'error')
        return redirect(url_for('auth_bp.profile_page'))
    
    if not allowed_file(file.filename):
        flash('Недопустимый формат файла. Разрешены: png, jpg, jpeg, gif, webp.', 'error')
        return redirect(url_for('auth_bp.profile_page'))
    
    file.seek(0, os.SEEK_END)
    file_length = file.tell()
    file.seek(0)
    
    if file_length > MAX_FILE_SIZE:
        flash('Файл слишком большой. Максимальный размер: 5MB', 'error')
        return redirect(url_for('auth_bp.profile_page'))
    
    try:
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        
        upload_folder = os.path.join(current_app.root_path, 'static', 'avatars')
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)
        
        old_avatar = get_user_avatar(session['user_id'])
        if old_avatar:
            old_path = os.path.join(upload_folder, old_avatar)
            if os.path.exists(old_path):
                os.remove(old_path)
        
        file_path = os.path.join(upload_folder, unique_filename)
        file.save(file_path)
        
        if update_user_avatar(session['user_id'], unique_filename):
            session['avatar_filename'] = unique_filename
            flash('Аватар успешно обновлен!', 'success')
        else:
            flash('Ошибка при обновлении аватара', 'error')
            
    except Exception as e:
        print(f"Ошибка при загрузке аватара: {e}")
        flash('Произошла ошибка при загрузке файла. Попробуйте еще раз.', 'error')
    
    return redirect(url_for('auth_bp.profile_page'))

@auth_bp.route('/profile/attempt/<int:attempt_id>')
def attempt_details_page(attempt_id):
    """Страница с деталями попытки"""
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('auth_bp.login_page'))
    
    attempt_details = get_attempt_details(attempt_id, session['user_id'])
    
    if not attempt_details:
        flash('Попытка не найдена', 'error')
        return redirect(url_for('auth_bp.profile_page'))
    
    return render_template('attempt_details.html', attempt_details=attempt_details)

@auth_bp.route('/profile/report/<int:reported_id>', methods=['GET', 'POST'])
def report_user_page(reported_id):
    """Страница подачи жалобы на пользователя"""
    if 'user_id' not in session:
        flash('Требуется авторизация', 'error')
        return redirect(url_for('auth_bp.login_page'))
    
    if session['user_id'] == reported_id:
        flash('Нельзя пожаловаться на самого себя', 'error')
        return redirect(url_for('auth_bp.profile_page'))
    
    reported_user = get_user_by_id(reported_id)
    if not reported_user:
        flash('Пользователь не найден', 'error')
        return redirect(url_for('main.main_page'))
    
    if request.method == 'POST':
        reason = request.form.get('reason', '').strip()
        if not reason:
            flash('Укажите причину жалобы', 'error')
        else:
            report_id, error = create_report(session['user_id'], reported_id, reason)
            if error:
                flash(error, 'error')
            else:
                flash('Жалоба отправлена администратору', 'success')
                return redirect(url_for('auth_bp.profile_page'))
    
    return render_template('report_user.html', reported_user=reported_user)