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


main_bp = Blueprint('main', __name__)


def _is_yandex_public_url(url):
    """Проверяет, ведёт ли ссылка на один из доменов Яндекс.Диска."""
    hostname = (urlparse(url).hostname or '').lower()

    return hostname in {
        'yadi.sk',
        'disk.yandex.ru',
        'disk.yandex.com',
    }


@main_bp.route('/', methods=['GET', 'POST'])
def index_view():
    """Главная страница с формой создания короткой ссылки."""
    form = URLForm()

    if form.validate_on_submit():
        original_link = form.original_link.data
        custom_id = (form.custom_id.data or '').strip()

        if custom_id:
            if custom_id == 'files' or URLMap.short_exist(custom_id):
                flash(
                    'Предложенный вариант короткой ссылки уже существует.',
                    'error',
                )
                return render_template('index.html', form=form)

            short_id = custom_id
        else:
            short_id = URLMap.get_unique_short_id()

        URLMap.create(
            original=original_link,
            short=short_id,
        )

        short_link = url_for(
            'main.redirect_view',
            short_id=short_id,
            _external=True,
        )

        return render_template(
            'index.html',
            form=form,
            short_link=short_link,
        )

    return render_template('index.html', form=form)


@main_bp.route('/files', methods=['GET', 'POST'])
def files_view():
    """Страница загрузки файлов и отображения коротких ссылок."""
    form = FilesForm()
    uploaded_files = []

    if form.validate_on_submit():
        files = form.files.data or []

        # Приводим данные поля к списку и убираем пустые файлы.
        if not isinstance(files, list):
            files = [files]

        files = [
            file_storage
            for file_storage in files
            if file_storage and file_storage.filename
        ]

        if not files:
            flash('Выберите хотя бы один файл.', 'error')
            return render_template(
                'add_files.html',
                form=form,
                uploaded_files=uploaded_files,
            )

        token = current_app.config.get('DISK_TOKEN')

        try:
            results = asyncio.run(upload_files_async(token, files))
        except YandexDiskError as error:
            flash(f'Ошибка загрузки файлов: {error}', 'error')
            return render_template(
                'add_files.html',
                form=form,
                uploaded_files=uploaded_files,
            )

        for result in results or []:
            if not isinstance(result, dict):
                current_app.logger.error(
                    'Некорректный результат загрузки файла: %r',
                    result,
                )
                continue

            public_url = result.get('public_url')
            if not public_url:
                current_app.logger.error(
                    'В результате загрузки отсутствует публичная ссылка: %r',
                    result,
                )
                continue

            short_id = URLMap.get_unique_short_id()
            URLMap.create(
                original=public_url,
                short=short_id,
            )

            short_link = url_for(
                'main.redirect_view',
                short_id=short_id,
                _external=True,
            )

            uploaded_files.append({
                'filename': result.get('filename') or 'Файл',
                'short_link': short_link,
            })

        if not uploaded_files:
            flash(
                'Не удалось получить ссылки на загруженные файлы.',
                'error',
            )

    return render_template(
        'add_files.html',
        form=form,
        uploaded_files=uploaded_files,
    )


@main_bp.route('/<short_id>')
def redirect_view(short_id):
    """Перенаправляет по короткой ссылке или отдаёт файл с Яндекс.Диска."""
    url_map = URLMap.get(short_id)

    if url_map is None:
        return render_template('404.html'), 404

    original_url = url_map.original

    if _is_yandex_public_url(original_url):
        try:
            content, filename, content_type = asyncio.run(
                download_public_file(original_url)
            )
        except YandexDiskError as error:
            current_app.logger.exception(
                'Не удалось скачать файл с Яндекс.Диска'
            )
            return f'Не удалось скачать файл: {error}', 502

        return send_file(
            BytesIO(content),
            mimetype=content_type,
            as_attachment=False,
            download_name=filename,
        )

    return redirect(original_url)