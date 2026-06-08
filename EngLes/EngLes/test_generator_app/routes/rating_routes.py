from flask import Blueprint, render_template
from ..services.rating_service import get_top_by_test_count, get_top_by_avg_score, get_top_by_speed

rating_bp = Blueprint('rating_bp', __name__)

@rating_bp.route('/rating')
def rating_main_page():
    """Главная страница рейтингов с выбором типа"""
    return render_template('rating_main.html')

@rating_bp.route('/rating/tests-count')
def rating_tests_count_page():
    """Рейтинг по количеству пройденных тестов"""
    top_users = get_top_by_test_count()
    return render_template('rating_tests_count.html', top_users=top_users, title="По количеству тестов")

@rating_bp.route('/rating/avg-score')
def rating_avg_score_page():
    """Рейтинг по средней оценке"""
    top_users = get_top_by_avg_score()
    return render_template('rating_avg_score.html', top_users=top_users, title="По средней оценке")

@rating_bp.route('/rating/speed')
def rating_speed_page():
    """Рейтинг по скорости прохождения"""
    top_users = get_top_by_speed()
    return render_template('rating_speed.html', top_users=top_users, title="По скорости")

@rating_bp.route('/rating/speed-details')
def rating_speed_details_page():
    """Детальный рейтинг по скорости прохождения"""
    top_users = get_top_by_speed()  
    return render_template('rating_speed_details.html', top_users=top_users, title="По скорости прохождения")