import random
import string
from datetime import datetime

from . import db


# Длина короткого идентификатора, который генерируется автоматически.
SHORT_ID_LENGTH = 6

# Максимальная длина короткого идентификатора в базе данных.
MAX_SHORT_ID_LENGTH = 16


# Модель для хранения соответствия короткого идентификатора
# исходному URL.
class URLMap(db.Model):
    # Имя таблицы в базе данных.
    __tablename__ = 'url_map'

    # Уникальный первичный ключ записи.
    id = db.Column(db.Integer, primary_key=True)

    # Исходный URL. Поле обязательно для заполнения.
    original = db.Column(
        db.String(2048),
        nullable=False
    )

    # Короткий идентификатор.
    # Он должен быть уникальным и обязательно иметь значение.
    # Индекс ускоряет поиск записи по этому полю.
    short = db.Column(
        db.String(MAX_SHORT_ID_LENGTH),
        unique=True,
        nullable=False,
        index=True
    )

    # Дата и время создания записи.
    # Если значение не указано, используется текущее время UTC.
    timestamp = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    @classmethod
    def get(cls, short_id):
        """Возвращение записи по короткому идентификатору."""
        # Поиск первой записи, у которой поле short совпадает с short_id.
        return cls.query.filter_by(short=short_id).first()

    @classmethod
    def short_exist(cls, short_id):
        """Проверка, занят ли короткий идентификатор."""
        # Возвращение True, если запись с таким идентификатором существует.
        return cls.query.filter_by(short=short_id).first() is not None

    @classmethod
    def get_unique_short_id(cls):
        """
        Генерация уникального короткий идентификатора.

        Используются латинские буквы обоих регистров и цифры.
        Длина идентификатора по умолчанию равна шести символам.
        """
        # Допустимые символы для генерации идентификатора.
        alphabet = string.ascii_letters + string.digits

        # Генерирация идентификаторов при поиске свободного.
        while True:
            short_id = ''.join(
                random.choices(alphabet, k=SHORT_ID_LENGTH)
            )

            # Возвращение неиспользуемого идентификатор.
            if not cls.short_exist(short_id):
                return short_id

    @classmethod
    def create(cls, original, short=None):
        """
        Создание записи URLMap.

        Если short не передан, идентификатор генерируется автоматически.
        """
        # Если короткий идентификатор не задан,
        # создаётся уникальный автоматически.
        if short is None:
            short = cls.get_unique_short_id()

        # Создание объекта модели с исходным URL и коротким идентификатором.
        url_map = cls(
            original=original,
            short=short
        )

        # Добавление новой записи в сессию базы данных.
        db.session.add(url_map)

        # Сохранение изменения в базе данных.
        db.session.commit()

        # Возвращение созданного объекта.
        return url_map