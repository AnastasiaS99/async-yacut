import asyncio
from io import BytesIO
from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    send_file,
    url_for,
)

from .forms import FilesForm, URLForm
from .models import URLMap
from .yandex import (
    YandexDiskError,
    download_public_file,
    upload_files_async,
)


# Создание Blueprint-а для основных страниц приложения.
main_bp = Blueprint('main', __name__)


def _is_yandex_public_url(url):
    """Проверка, что адрес является публичной ссылкой Яндекс.Диска."""
    # Извлечение доменного имя из URL и его привод к нижнему регистру.
    hostname = (urlparse(url).hostname or '').lower()

    # Возвращение True, если домен входит в список доменов Яндекс.Диска.
    return hostname in {
        'yadi.sk',
        'disk.yandex.ru',
        'disk.yandex.com',
    }


# Главная страница: показывает форму и обрабатывает её отправку.
@main_bp.route('/', methods=['GET', 'POST'])
def index_view():
    # Создание формы для добавления длинной ссылки.
    form = URLForm()

    # Продолжение обработки, если форма отправлена и прошла проверку.
    if form.validate_on_submit():
        # Получение исходного URL из формы.
        original_link = form.original_link.data

        # Получение пользовательского идентификатора.
        # Если поле пустое, используется пустая строка;
        # strip() удаляет пробелы в начале и конце.
        custom_id = (form.custom_id.data or '').strip()

        # Если пользователь указал собственный идентификатор,
        # проверка - что он не зарезервирован и ещё не занят.
        if custom_id:
            if custom_id == 'files' or URLMap.short_exist(custom_id):
                flash(
                    'Предложенный вариант короткой ссылки уже существует.',
                    'error',
                )
                return render_template('index.html', form=form)

            # Использование идентификатора, введённого пользователем.
            short_id = custom_id
        else:
            # В случае, если идентификатор не указан, генерация уникального.
            short_id = URLMap.get_unique_short_id()

        # Сохранение исходного URL и короткого идентификатора в базе данных.
        URLMap.create(
            original=original_link,
            short=short_id,
        )

        # Формирование полного адрес короткой ссылки
        # на основе маршрута перенаправления.
        short_link = url_for(
            'main.redirect_view',
            short_id=short_id,
            _external=True,
        )

        # Страницу с созданной короткой ссылкой.
        return render_template(
            'index.html',
            form=form,
            short_link=short_link,
        )

    # При первом открытии страницы или ошибках проверки
    # показывается форма без созданной короткой ссылки.
    return render_template('index.html', form=form)


# Страница загрузки файлов на Яндекс.Диск.
@main_bp.route('/files', methods=['GET', 'POST'])
def files_view():
    # Создание формы загрузки и пустого списка результатов.
    form = FilesForm()
    uploaded_files = []

    # Обработка отправленной и прошедшей проверку формы.
    if form.validate_on_submit():
        # Получение токена Яндекс.Диска из настроек приложения.
        token = current_app.config.get('DISK_TOKEN')

        # Без токена приложение не сможет загрузить файлы.
        if not token:
            flash('Не настроен токен Яндекс.Диска.', 'error')
            return render_template(
                'add_files.html',
                form=form,
                uploaded_files=uploaded_files,
            )

        # Получение выбранных файлов.
        files = form.files.data or []

        # Привод одиного файла к списку, чтобы дальше обрабатывать
        # одиночную и множественную загрузку одинаково.
        if not isinstance(files, list):
            files = [files]

        # Удаление пустых элементов и файлов без имени.
        files = [
            file_storage
            for file_storage in files
            if file_storage and file_storage.filename
        ]

        # Если после проверки список пуст, сообщение для пользователю.
        if not files:
            flash('Выберите хотя бы один файл.', 'error')
            return render_template(
                'add_files.html',
                form=form,
                uploaded_files=uploaded_files,
            )

        try:
            # Асинхронная загрузка файлов на Яндекс.Диск.
            # asyncio.run запускает асинхронную функцию и ждёт её завершения.
            results = asyncio.run(upload_files_async(token, files))
        except YandexDiskError as error:
            # Сообщение, если загрузка завершилась ошибкой.
            flash(f'Ошибка загрузки файлов: {error}', 'error')
            return render_template(
                'add_files.html',
                form=form,
                uploaded_files=uploaded_files,
            )

        # Обработка результата загрузки каждого файла.
        for result in results:
            # Получение публичной ссылки, созданной Яндекс.Диском.
            public_url = result.get('public_url')

            # Проверка, что ссылка есть и принадлежит Яндекс.Диску.
            if not public_url or not _is_yandex_public_url(public_url):
                current_app.logger.error(
                    'Получена некорректная публичная ссылка: %r',
                    public_url,
                )
                flash(
                    'Яндекс.Диск не вернул корректную публичную ссылку.',
                    'error',
                )
                continue

            # Создание уникального короткого идентификатора для файла.
            short_id = URLMap.get_unique_short_id()

            # Сохранение постоянной публичной ссылки Яндекс.Диска.
            # Временный адрес для скачивания здесь не используется.
            URLMap.create(
                original=public_url,
                short=short_id,
            )

            # Формирование короткой ссылки для загруженного файла.
            short_link = url_for(
                'main.redirect_view',
                short_id=short_id,
                _external=True,
            )

            # Добавление имя файла и его короткой ссылки
            # в список для отображения на странице.
            uploaded_files.append({
                'filename': result.get('filename', 'Файл'),
                'short_link': short_link,
            })

    # Страница загрузки с формой и результатами.
    return render_template(
        'add_files.html',
        form=form,
        uploaded_files=uploaded_files,
    )


# Маршрут короткой ссылки: перенаправляет на исходный URL
# или отдаёт файл с Яндекс.Диска.
@main_bp.route('/<short_id>')
def redirect_view(short_id):
    # Поиск в базе данных записи по короткому идентификатору.
    url_map = URLMap.get(short_id)

    # Если запись не найдена, показывается страница 404.
    if url_map is None:
        return render_template('404.html'), 404

    # Получение сохранённого исходного адреса.
    original_url = url_map.original

    # Если адрес ведёт на Яндекс.Диск, скачивается файл и отдаётся
    # пользователю вместо обычного перенаправления.
    if _is_yandex_public_url(original_url):
        try:
            # Скачивание содержимое файла и получение его имени
            # и MIME-тип.
            content, filename, content_type = asyncio.run(
                download_public_file(original_url)
            )
        except YandexDiskError as error:
            # Запись исключения в журнал приложения
            # и возвращение ошибки шлюза 502.
            current_app.logger.exception(
                'Не удалось скачать файл с Яндекс.Диска'
            )
            return f'Не удалось скачать файл: {error}', 502

        # Отправка содержимого файла пользователю.
        # as_attachment=False позволяет браузеру открыть файл,
        # в случае, если он умеет это делать, вместо обязательного скачивания.
        return send_file(
            BytesIO(content),
            mimetype=content_type,
            as_attachment=False,
            download_name=filename,
        )

    # Для обычной короткой ссылки пользователь перенаправляется
    # на исходный адрес.
    return redirect(original_url)