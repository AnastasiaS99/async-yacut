from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from wtforms import StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Length,
    Optional,
    URL,
    ValidationError
)


# Форма для создания короткой ссылки.
class URLForm(FlaskForm):
    # Поле для исходного длинного URL.
    original_link = StringField(
        'Длинная ссылка',
        validators=[
            # Поле обязательно для заполнения.
            DataRequired(message='Обязательное поле'),

            # Проверка, что введено значение в формате URL.
            URL(message='Введите корректную ссылку')
        ]
    )

    # Необязательное поле для пользовательской короткой ссылки.
    custom_id = StringField(
        'Ваш вариант короткой ссылки',
        validators=[
            # Разрешается оставить поле пустым.
            Optional(),

            # Если значение указано, его длина должна быть от 1 до 16 символов.
            Length(
                min=1,
                max=16,
                message='Короткая ссылка должна содержать от 1 до 16 символов'
            )
        ]
    )

    # Кнопка отправки формы.
    submit = SubmitField('Создать')


# Форма для загрузки файла или файлов.
class FilesForm(FlaskForm):
    files = FileField(
        'Файлы',
        validators=[
            # Нужно загрузить хотя бы один файл.
            DataRequired(message='Загрузите хотя бы один файл')
        ]
    )

    # Кнопка отправки формы.
    submit = SubmitField('Загрузить')

    # Дополнительная проверка поля files после стандартных проверок WTForms.
    def validate_files(self, field):
        """
        Проверка, что пользователь действительно выбрал файл.

        При загрузке нескольких файлов field.data может быть списком.
        В этом случае проверяется, что в списке есть хотя бы один файл
        с непустым именем.
        """

        # Если данные поля отсутствуют, файл не был выбран.
        if not field.data:
            raise ValidationError('Загрузите хотя бы один файл')

        # Если передан список файлов, убираются пустые элементы
        # и элементы без имени файла.
        if isinstance(field.data, list):
            valid_files = [
                file for file in field.data
                if file and file.filename
            ]

            # Если после проверки не осталось ни одного файла,
            # пользователю сообщается об ошибке.
            if not valid_files:
                raise ValidationError('Загрузите хотя бы один файл')