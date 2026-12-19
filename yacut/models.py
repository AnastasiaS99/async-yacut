import random
from datetime import datetime

from . import db
from .constants import (
    MAX_ORIGINAL_URL_LENGTH,
    MAX_SHORT_ID_LENGTH,
    MESSAGE_SHORT_ID_GENERATION_FAILED,
    RESERVED_SHORT_IDS,
    SHORT_ID_ALPHABET,
    SHORT_ID_GENERATION_MAX_ATTEMPTS,
    SHORT_ID_LENGTH,
)


class ShortIDGenerationError(RuntimeError):
    """Не удалось подобрать свободный короткий идентификатор."""


class URLMap(db.Model):
    """Модель соответствия короткого идентификатора исходному URL."""

    __tablename__ = 'url_map'

    id = db.Column(db.Integer, primary_key=True)

    original = db.Column(
        db.String(MAX_ORIGINAL_URL_LENGTH),
        nullable=False,
    )

    short = db.Column(
        db.String(MAX_SHORT_ID_LENGTH),
        unique=True,
        nullable=False,
        index=True,
    )

    timestamp = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    @classmethod
    def get(cls, short_id):
        """Возвращает запись по короткому идентификатору."""
        return cls.query.filter_by(short=short_id).first()

    @classmethod
    def short_exist(cls, short_id):
        """Проверяет, занят ли короткий идентификатор."""
        return cls.query.filter_by(short=short_id).first() is not None

    @classmethod
    def reserved_short_ids(cls):
        """Возвращает набор зарезервированных коротких идентификаторов."""
        return RESERVED_SHORT_IDS

    @classmethod
    def get_unique_short_id(cls):
        """Генерирует свободный короткий идентификатор с лимитом попыток."""
        for _ in range(SHORT_ID_GENERATION_MAX_ATTEMPTS):
            short_id = ''.join(
                random.choices(SHORT_ID_ALPHABET, k=SHORT_ID_LENGTH)
            )

            if not cls.short_exist(short_id):
                return short_id

        raise ShortIDGenerationError(
            MESSAGE_SHORT_ID_GENERATION_FAILED
        )

    @classmethod
    def create(cls, original, short=None):
        """Создаёт запись URLMap."""
        if short is None:
            short = cls.get_unique_short_id()

        url_map = cls(
            original=original,
            short=short,
        )

        db.session.add(url_map)
        db.session.commit()

        return url_map