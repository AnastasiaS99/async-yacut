from flask import Flask
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from config import Config


# Создание расширений без привязки к конкретному приложению.
db = SQLAlchemy()
migrate = Migrate()


def create_app(config_class=Config):
    # Создание экземпляра Flask-приложения.
    app = Flask(__name__)

    # Загрузка настроек из переданного класса конфигурации.
    app.config.from_object(config_class)

    # Подключение SQLAlchemy и Flask-Migrate к приложению.
    db.init_app(app)
    migrate.init_app(app, db)

    # Импорт моделей.
    from . import models

    # Импорт маршрутов API, обработчиков ошибок и основных маршрутов.
    from .api_views import api_bp
    from .error_handlers import register_error_handlers
    from .views import main_bp

    # Регистрация Blueprint-ов.
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)

    # Регистрация обработчиков ошибок.
    register_error_handlers(app)

    return app


# Экспорт приложения для импорта: from yacut import app
app = create_app()