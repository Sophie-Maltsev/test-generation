from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from ..services.review_service import (
    get_all_reviews_with_users, 
    add_review, 
    add_comment, 
    delete_review,
    get_review_stats,
    get_user_review,
    get_comments_for_review
)

review_bp = Blueprint('review_bp', __name__)

@review_bp.route('/reviews')
def reviews_main_page():
    """Главная страница с отзывами"""
    page = request.args.get('page', 1, type=int)
    reviews_data = get_all_reviews_with_users(page=page, per_page=10)
    stats = get_review_stats()
    
    for review in reviews_data['reviews']:
        review['stars'] = '★' * review['rating'] + '☆' * (5 - review['rating'])
    
    return render_template(
        'reviews_main.html',
        reviews_data=reviews_data,
        stats=stats,
        user_review=get_user_review(session.get('user_id')) if 'user_id' in session else None
    )

@review_bp.route('/reviews/add', methods=['POST'])
def add_review_action():
    """Добавление нового отзыва"""
    if 'user_id' not in session:
        flash('Для добавления отзыва необходимо авторизоваться', 'error')
        return redirect(url_for('auth_bp.login_page'))
    
    content = request.form.get('content', '').strip()
    try:
        rating = int(request.form.get('rating', 5))
    except ValueError:
        rating = 5
    
    if not content:
        flash('Текст отзыва не может быть пустым', 'error')
        return redirect(url_for('review_bp.reviews_main_page'))
    
    if len(content) < 10:
        flash('Отзыв должен содержать минимум 10 символов', 'error')
        return redirect(url_for('review_bp.reviews_main_page'))
    
    review_id, error = add_review(session['user_id'], content, rating)
    
    if error:
        flash(error, 'error')
    else:
        flash('Спасибо за ваш отзыв!', 'success')
    
    return redirect(url_for('review_bp.reviews_main_page'))

@review_bp.route('/reviews/<int:review_id>/comment', methods=['POST'])
def add_comment_action(review_id):
    """Добавление комментария к отзыву"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'error': 'Требуется авторизация'}), 401
    
    content = request.form.get('content', '').strip()
    
    if not content:
        return jsonify({'success': False, 'error': 'Комментарий не может быть пустым'}), 400
    
    if len(content) > 500:
        return jsonify({'success': False, 'error': 'Комментарий слишком длинный'}), 400
    
    comment_id, error = add_comment(review_id, session['user_id'], content)
    
    if error:
        return jsonify({'success': False, 'error': error}), 400
    
    return jsonify({'success': True, 'comment_id': comment_id})

@review_bp.route('/reviews/<int:review_id>/delete', methods=['POST'])
def delete_review_action(review_id):
    """Удаление отзыва"""
    if 'user_id' not in session:
        flash('Требуется авторизация', 'error')
        return redirect(url_for('auth_bp.login_page'))
    
    success, error = delete_review(review_id, session['user_id'])
    
    if error:
        flash(error, 'error')
    else:
        flash('Отзыв успешно удален', 'success')
    
    return redirect(url_for('review_bp.reviews_main_page'))

@review_bp.route('/api/reviews/stats')
def get_reviews_stats_api():
    """API для получения статистики по отзывам (можно использовать для AJAX)"""
    stats = get_review_stats()
    return jsonify(stats)

@review_bp.route('/reviews/<int:review_id>/comments')
def get_comments_api(review_id):
    """API для получения комментариев к отзыву"""
    comments = get_comments_for_review(review_id)
    return jsonify(comments)