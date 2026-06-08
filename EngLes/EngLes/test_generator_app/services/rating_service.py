from ..models.database_manager import query_db

def get_top_by_test_count(limit=50):
    """Получает топ пользователей по количеству пройденных тестов"""
    sql = """
    SELECT 
        u.id,
        u.username,
        u.avatar_filename,
        COUNT(ua.id) as total_tests,
        RANK() OVER (ORDER BY COUNT(ua.id) DESC) as rank_position
    FROM users u
    LEFT JOIN user_attempts ua ON u.id = ua.user_id
    WHERE ua.score IS NOT NULL
    GROUP BY u.id, u.username, u.avatar_filename
    ORDER BY total_tests DESC
    LIMIT ?
    """
    result = query_db(sql, (limit,))
    return [dict(row) for row in result] if result else []

def get_top_by_avg_score(limit=50):
    """Получает топ пользователей по средней оценке"""
    sql = """
    SELECT 
        u.id,
        u.username,
        u.avatar_filename,
        COUNT(ua.id) as total_tests,
        ROUND(AVG(ua.score * 100.0 / ua.total_questions_in_test), 2) as avg_score_percent,
        RANK() OVER (ORDER BY AVG(ua.score * 100.0 / ua.total_questions_in_test) DESC) as rank_position
    FROM users u
    LEFT JOIN user_attempts ua ON u.id = ua.user_id
    WHERE ua.score IS NOT NULL
    GROUP BY u.id, u.username, u.avatar_filename
    HAVING COUNT(ua.id) > 0
    ORDER BY avg_score_percent DESC
    LIMIT ?
    """
    result = query_db(sql, (limit,))
    return [dict(row) for row in result] if result else []

def get_top_by_speed(limit=50):
    """Получает топ пользователей по скорости прохождения"""
    check_sql = """
    SELECT 
        ua.id,
        ua.start_time,
        ua.end_time,
        ua.total_questions_in_test,
        (STRFTIME('%s', ua.end_time) - STRFTIME('%s', ua.start_time)) as duration_seconds
    FROM user_attempts ua
    WHERE ua.start_time IS NOT NULL AND ua.end_time IS NOT NULL
    LIMIT 5
    """
    
    sql = """
    SELECT 
        u.id,
        u.username,
        u.avatar_filename,
        COUNT(ua.id) as total_tests,
        ROUND(AVG(ua.score * 100.0 / ua.total_questions_in_test), 2) as avg_score_percent,
        -- Среднее время прохождения теста в секундах
        ROUND(AVG(
            CASE 
                WHEN ua.start_time IS NOT NULL AND ua.end_time IS NOT NULL
                AND ua.start_time != '' AND ua.end_time != ''
                AND JULIANDAY(ua.end_time) > JULIANDAY(ua.start_time)
                THEN (JULIANDAY(ua.end_time) - JULIANDAY(ua.start_time)) * 86400.0
                ELSE NULL 
            END
        ), 2) as avg_seconds_per_test,
        -- Среднее время на вопрос
        ROUND(AVG(
            CASE 
                WHEN ua.start_time IS NOT NULL AND ua.end_time IS NOT NULL
                AND ua.start_time != '' AND ua.end_time != ''
                AND JULIANDAY(ua.end_time) > JULIANDAY(ua.start_time)
                AND ua.total_questions_in_test > 0
                THEN (JULIANDAY(ua.end_time) - JULIANDAY(ua.start_time)) * 86400.0 / ua.total_questions_in_test
                ELSE NULL 
            END
        ), 2) as avg_seconds_per_question,
        -- Общее время прохождения всех тестов
        SUM(
            CASE 
                WHEN ua.start_time IS NOT NULL AND ua.end_time IS NOT NULL
                AND ua.start_time != '' AND ua.end_time != ''
                AND JULIANDAY(ua.end_time) > JULIANDAY(ua.start_time)
                THEN (JULIANDAY(ua.end_time) - JULIANDAY(ua.start_time)) * 86400.0
                ELSE 0 
            END
        ) as total_seconds
    FROM users u
    LEFT JOIN user_attempts ua ON u.id = ua.user_id
    WHERE ua.score IS NOT NULL
      AND ua.start_time IS NOT NULL 
      AND ua.end_time IS NOT NULL
      AND ua.start_time != '' 
      AND ua.end_time != ''
      AND JULIANDAY(ua.end_time) > JULIANDAY(ua.start_time)
      AND ua.total_questions_in_test > 0
    GROUP BY u.id, u.username, u.avatar_filename
    HAVING COUNT(ua.id) >= 1
    ORDER BY avg_seconds_per_question ASC
    LIMIT ?
    """
    
    try:
        rows = query_db(sql, (limit,))
    except Exception as e:
        print(f"Ошибка в запросе рейтинга скорости: {e}")
        debug_sql = """
        SELECT 
            u.id,
            u.username,
            u.avatar_filename,
            COUNT(ua.id) as total_tests,
            ROUND(AVG(ua.score * 100.0 / ua.total_questions_in_test), 2) as avg_score_percent,
            0 as avg_seconds_per_test,
            0 as avg_seconds_per_question,
            0 as total_seconds
        FROM users u
        LEFT JOIN user_attempts ua ON u.id = ua.user_id
        WHERE ua.score IS NOT NULL
        GROUP BY u.id, u.username, u.avatar_filename
        HAVING COUNT(ua.id) >= 1
        ORDER BY total_tests DESC
        LIMIT ?
        """
        rows = query_db(debug_sql, (limit,))
    
    if not rows:
        return []
    
    result = []
    for row in rows:
        user = dict(row)
        
        seconds_per_question = user.get('avg_seconds_per_question')
        seconds_per_test = user.get('avg_seconds_per_test')
        total_seconds = user.get('total_seconds')
        
        if seconds_per_question and seconds_per_question > 0:
            if seconds_per_question < 60:
                user['avg_time_per_question_formatted'] = f"{seconds_per_question:.1f} сек"
            else:
                minutes = seconds_per_question / 60
                user['avg_time_per_question_formatted'] = f"{minutes:.1f} мин"
        else:
            user['avg_time_per_question_formatted'] = "—"
        
        if seconds_per_test and seconds_per_test > 0:
            if seconds_per_test < 60:
                user['avg_time_per_test_formatted'] = f"{seconds_per_test:.0f} сек"
            elif seconds_per_test < 3600:
                minutes = seconds_per_test / 60
                user['avg_time_per_test_formatted'] = f"{minutes:.1f} мин"
            else:
                hours = seconds_per_test / 3600
                user['avg_time_per_test_formatted'] = f"{hours:.1f} ч"
        else:
            user['avg_time_per_test_formatted'] = "—"
        
        user['avg_test_time_formatted'] = user['avg_time_per_test_formatted']
        
        if total_seconds and total_seconds > 0:
            if total_seconds < 60:
                user['total_time_formatted'] = f"{total_seconds:.0f} сек"
            elif total_seconds < 3600:
                minutes = total_seconds / 60
                user['total_time_formatted'] = f"{minutes:.1f} мин"
            else:
                hours = total_seconds / 3600
                user['total_time_formatted'] = f"{hours:.1f} ч"
        else:
            user['total_time_formatted'] = "—"
        
        result.append(user)
    
    return result

def format_time_seconds(seconds):
    """Форматирует время в секундах в читаемый вид"""
    if seconds is None or seconds <= 0:
        return "—"
    
    if seconds < 60:
        return f"{seconds:.0f} сек"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f} мин"
    else:
        hours = seconds / 3600
        return f"{hours:.1f} ч"

def calculate_duration_seconds(start_time_str, end_time_str):
    """Рассчитывает разницу во времени в секундах"""
    from datetime import datetime
    
    if not start_time_str or not end_time_str:
        return None
    
    try:
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M:%S.%f',
            '%Y-%m-%d %H:%M',
            '%d.%m.%Y %H:%M:%S',
            '%d/%m/%Y %H:%M:%S'
        ]
        
        start_time = None
        end_time = None
        
        for fmt in formats:
            try:
                start_time = datetime.strptime(start_time_str, fmt)
                end_time = datetime.strptime(end_time_str, fmt)
                break
            except ValueError:
                continue
        
        if not start_time or not end_time:
            return None
        
        duration = (end_time - start_time).total_seconds()
        return duration if duration > 0 else None
        
    except Exception as e:
        print(f"Ошибка расчета времени: {e}")
        return None

def get_top_by_total_speed(limit=50):
    """
    Псевдоним для функции get_top_by_speed для обратной совместимости.
    Используется в app.py.
    """
    return get_top_by_speed(limit)

def get_top_by_test_count_for_topic(topic_id, limit=50):
    sql = """
        SELECT 
            u.id,
            u.username,
            u.avatar_filename,
            COUNT(ua.id) as total_tests,
            RANK() OVER (ORDER BY COUNT(ua.id) DESC) as rank_position
        FROM users u
        JOIN user_attempts ua ON u.id = ua.user_id
        JOIN generated_tests gt ON ua.test_instance_id = gt.id
        WHERE gt.topic_id = ? AND ua.score IS NOT NULL
        GROUP BY u.id, u.username, u.avatar_filename
        ORDER BY total_tests DESC
        LIMIT ?
    """
    result = query_db(sql, (topic_id, limit))
    return [dict(row) for row in result] if result else []

def get_top_by_avg_score_for_topic(topic_id, limit=50):
    sql = """
        SELECT 
            u.id,
            u.username,
            u.avatar_filename,
            COUNT(ua.id) as total_tests,
            ROUND(AVG(ua.score * 100.0 / ua.total_questions_in_test), 2) as avg_score_percent,
            RANK() OVER (ORDER BY AVG(ua.score * 100.0 / ua.total_questions_in_test) DESC) as rank_position
        FROM users u
        JOIN user_attempts ua ON u.id = ua.user_id
        JOIN generated_tests gt ON ua.test_instance_id = gt.id
        WHERE gt.topic_id = ? AND ua.score IS NOT NULL
        GROUP BY u.id, u.username, u.avatar_filename
        HAVING COUNT(ua.id) > 0
        ORDER BY avg_score_percent DESC
        LIMIT ?
    """
    result = query_db(sql, (topic_id, limit))
    return [dict(row) for row in result] if result else []