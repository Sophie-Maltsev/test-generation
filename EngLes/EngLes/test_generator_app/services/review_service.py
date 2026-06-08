from ..models.database_manager import query_db, execute_db
from datetime import datetime

def get_all_reviews_with_users(page=1, per_page=10):
    """Получает все отзывы с информацией о пользователях с пагинацией"""
    offset = (page - 1) * per_page
    
    sql = """
    SELECT 
        r.*,
        u.username,
        u.avatar_filename,
        (SELECT COUNT(*) FROM review_comments WHERE review_id = r.id) as comment_count
    FROM reviews r
    JOIN users u ON r.user_id = u.id
    ORDER BY r.created_at DESC
    LIMIT ? OFFSET ?
    """
    
    reviews = query_db(sql, (per_page, offset))
    
    total_sql = "SELECT COUNT(*) as count FROM reviews"
    total_result = query_db(total_sql, one=True)
    total_reviews = total_result['count'] if total_result else 0
    
    return {
        'reviews': [dict(review) for review in reviews] if reviews else [],
        'total': total_reviews,
        'page': page,
        'per_page': per_page,
        'total_pages': (total_reviews + per_page - 1) // per_page
    }

def get_review_by_id(review_id):
    """Получает отзыв по ID с информацией о пользователе"""
    sql = """
    SELECT r.*, u.username, u.avatar_filename
    FROM reviews r
    JOIN users u ON r.user_id = u.id
    WHERE r.id = ?
    """
    return query_db(sql, (review_id,), one=True)

def get_comments_for_review(review_id):
    """Получает все комментарии для отзыва"""
    sql = """
    SELECT rc.*, u.username, u.avatar_filename
    FROM review_comments rc
    JOIN users u ON rc.user_id = u.id
    WHERE rc.review_id = ?
    ORDER BY rc.created_at ASC
    """
    comments = query_db(sql, (review_id,))
    return [dict(comment) for comment in comments] if comments else []

def add_review(user_id, content, rating):
    """Добавляет новый отзыв"""
    try:
        existing = query_db(
            "SELECT id FROM reviews WHERE user_id = ?", 
            (user_id,), 
            one=True
        )
        
        if existing:
            return None, "Вы уже оставляли отзыв"
        
        review_id = execute_db(
            "INSERT INTO reviews (user_id, content, rating) VALUES (?, ?, ?)",
            (user_id, content.strip(), rating)
        )
        return review_id, None
    except Exception as e:
        print(f"Ошибка при добавлении отзыва: {e}")
        return None, "Произошла ошибка при добавлении отзыва"

def add_comment(review_id, user_id, content):
    """Добавляет комментарий к отзыву"""
    try:
        review = get_review_by_id(review_id)
        if not review:
            return None, "Отзыв не найден"
        
        comment_id = execute_db(
            "INSERT INTO review_comments (review_id, user_id, content) VALUES (?, ?, ?)",
            (review_id, user_id, content.strip())
        )
        return comment_id, None
    except Exception as e:
        print(f"Ошибка при добавлении комментария: {e}")
        return None, "Произошла ошибка при добавлении комментария"

def delete_review(review_id, user_id):
    """Удаляет отзыв (только если пользователь является автором)"""
    try:
        review = query_db(
            "SELECT id FROM reviews WHERE id = ? AND user_id = ?",
            (review_id, user_id),
            one=True
        )
        
        if not review:
            return False, "Вы не можете удалить этот отзыв"
        
        execute_db("DELETE FROM reviews WHERE id = ?", (review_id,))
        return True, None
    except Exception as e:
        print(f"Ошибка при удалении отзыва: {e}")
        return False, "Произошла ошибка при удалении отзыва"

def get_user_review(user_id):
    """Получает отзыв пользователя, если он существует"""
    return query_db(
        "SELECT * FROM reviews WHERE user_id = ?", 
        (user_id,), 
        one=True
    )

def get_review_stats():
    """Получает статистику по отзывам"""
    stats = query_db("""
        SELECT 
            COUNT(*) as total_reviews,
            AVG(rating) as avg_rating,
            COUNT(DISTINCT user_id) as unique_users
        FROM reviews
    """, one=True)
    
    return dict(stats) if stats else {
        'total_reviews': 0,
        'avg_rating': 0,
        'unique_users': 0
    }