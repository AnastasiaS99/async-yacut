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

    # Импортируем моделей
    from . import models

    # Импортирт маршрутов API, обработчиков ошибок и основных маршрутов.
    from .api_views import api_bp
    from .error_handlers import register_error_handlers
    from .views import main_bp

    # Регистрация Blueprint-ов — групп маршрутов приложения.
    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp)

    # Регистрация обработчиков ошибок для приложения.
    register_error_handlers(app)

    # Возвращение настроенного Flask-приложения.
    return app