from flask_wtf import FlaskForm
from flask_wtf.file import MultipleFileField
from wtforms import StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    Regexp,
    URL,
    ValidationError,
)

from .constants import (
    CUSTOM_ID_PATTERN,
    FORM_LABEL_CUSTOM_ID,
    FORM_LABEL_FILES,
    FORM_LABEL_ORIGINAL_LINK,
    FORM_LABEL_SUBMIT_CREATE,
    FORM_LABEL_SUBMIT_UPLOAD,
    MAX_SHORT_ID_LENGTH,
    MESSAGE_CUSTOM_ID_CHARACTERS,
    MESSAGE_CUSTOM_ID_LENGTH,
    MESSAGE_FIELD_REQUIRED,
    MESSAGE_FILES_REQUIRED,
    MESSAGE_INVALID_URL,
    MIN_SHORT_ID_LENGTH,
)


class URLForm(FlaskForm):
    """Форма для создания короткой ссылки."""

    original_link = StringField(
        FORM_LABEL_ORIGINAL_LINK,
        validators=[
            DataRequired(message=MESSAGE_FIELD_REQUIRED),
            URL(message=MESSAGE_INVALID_URL),
        ],
    )

    custom_id = StringField(
        FORM_LABEL_CUSTOM_ID,
        validators=[
            Optional(),
            Length(
                min=MIN_SHORT_ID_LENGTH,
                max=MAX_SHORT_ID_LENGTH,
                message=MESSAGE_CUSTOM_ID_LENGTH,
            ),
            Regexp(
                CUSTOM_ID_PATTERN,
                message=MESSAGE_CUSTOM_ID_CHARACTERS,
            ),
        ],
    )

    submit = SubmitField(FORM_LABEL_SUBMIT_CREATE)


class FilesForm(FlaskForm):
    """Форма для загрузки одного или нескольких файлов."""

    files = MultipleFileField(FORM_LABEL_FILES)
    submit = SubmitField(FORM_LABEL_SUBMIT_UPLOAD)

    def validate_files(self, field):
        """Проверяет, что выбран хотя бы один файл с именем."""
        files = field.data or []

        if not isinstance(files, list):
            files = [files]

        has_valid_file = any(
            file_storage and file_storage.filename
            for file_storage in files
        )

        if not has_valid_file:
            raise ValidationError(MESSAGE_FILES_REQUIRED)