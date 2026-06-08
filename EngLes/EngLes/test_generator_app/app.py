import os
import datetime
from flask import Flask, g, render_template, session

from EngLes.test_generator_app import config
from EngLes.test_generator_app.models.database_manager import init_db_command, close_db_connection

from .routes.auth_routes import auth_bp
from .routes.admin_routes import admin_routes_bp 
from .routes.quiz_routes import quiz_routes_bp   
from .routes.main_routes import main_bp
from .routes.rating_routes import rating_bp
from .routes.review_routes import review_bp

from .services.rating_service import get_top_by_speed
from .services.user_service import get_user_by_id
from .services.stats_service import get_user_statistics


def create_app(test_config=None):
    """Фабрика для создания экземпляра приложения Flask."""
    app = Flask(__name__, instance_relative_config=True, template_folder='../templates')

    if test_config is None:
        app.config.from_object(config)
    else:
        app.config.from_mapping(test_config)

    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    app.teardown_appcontext(close_db_connection)

    @app.cli.command('init-db')
    def init_db_cli_command():
        init_db_command(app)

    @app.before_request
    def before_request():
        g.year = datetime.date.today().year

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_routes_bp, url_prefix='/admin')
    app.register_blueprint(quiz_routes_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(rating_bp, url_prefix='/rating')
    app.register_blueprint(review_bp)

    @app.context_processor
    def utility_processor():
        def get_user_rank(user_id=None):
            if user_id is None:
                user_id = session.get('user_id')
            if not user_id:
                return ''
            user = get_user_by_id(user_id)
            if user and user['role'] == 'admin':
                return 'Админ'
            stats = get_user_statistics(user_id)
            total_tests = stats.get('total_tests', 0)
            if total_tests >= 100:
                return 'Мастер'
            elif total_tests >= 50:
                return 'Эксперт'
            elif total_tests >= 25:
                return 'Эрудит'
            elif total_tests >= 10:
                return 'Любознательный'
            else:
                return 'Новичок'
        
        return dict(get_user_rank=get_user_rank)

    @app.route('/hello')
    def hello():
        return 'Hello, World! Your Quiz App is starting!'

    return app



# B терминале (где уже активно окружение (.venv)):
# Устанавливаем правильное значение FLASK_APP:
# .\.venv\Scripts\Activate.ps1
# PowerShell: $env:FLASK_APP = "EngLes.test_generator_app.app:create_app()"
# Запускаем сервер: flask run
# Для нового .venv пишем в терминале:
# deactivate
# Remove-Item -Recurse -Force .venv
# python -m venv .venv
# .venv\Scripts\Activate.ps1

if __name__ == '__main__':
    app_instance = create_app()
    app_instance.run(debug=True)