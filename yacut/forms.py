from flask_wtf import FlaskForm
from flask_wtf.file import MultipleFileField
from wtforms import StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    URL,
    ValidationError,
)


class URLForm(FlaskForm):
    """Форма для создания короткой ссылки."""

    original_link = StringField(
        'Длинная ссылка',
        validators=[
            DataRequired(message='Обязательное поле'),
            URL(message='Введите корректную ссылку'),
        ],
    )

    custom_id = StringField(
        'Ваш вариант короткой ссылки',
        validators=[
            Optional(),
            Length(
                min=1,
                max=16,
                message=(
                    'Короткая ссылка должна содержать '
                    'от 1 до 16 символов'
                ),
            ),
        ],
    )

    submit = SubmitField('Создать')


class FilesForm(FlaskForm):
    """Форма для загрузки одного или нескольких файлов."""

    files = MultipleFileField('Файлы')

    submit = SubmitField('Загрузить')

    def validate_files(self, field):
        """Проверяет, что выбран хотя бы один файл с именем."""
        files = field.data or []

        if not any(file and file.filename for file in files):
            raise ValidationError('Загрузите хотя бы один файл')