import asyncio
from http import HTTPStatus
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

from .constants import (
    LOG_INVALID_UPLOAD_RESULT,
    LOG_UPLOAD_RESULT_MISSING_URL,
    LOG_YANDEX_DOWNLOAD_FAILED,
    MESSAGE_DOWNLOAD_ERROR_FOR_USER,
    MESSAGE_FILE_FALLBACK_NAME,
    MESSAGE_FILE_UPLOAD_FAILED,
    MESSAGE_SELECT_FILE,
    MESSAGE_SHORT_ID_ALREADY_EXISTS,
    MESSAGE_SHORT_ID_GENERATION_FAILED_UI,
    MESSAGE_UPLOAD_ERROR_FOR_USER,
    YANDEX_PUBLIC_HOSTS,
)
from .forms import FilesForm, URLForm
from .models import ShortIDGenerationError, URLMap
from .yandex import (
    YandexDiskError,
    download_public_file,
    upload_files_async,
)


main_bp = Blueprint('main', __name__)


def _is_yandex_public_url(url):
    """Проверяет, относится ли ссылка к Яндекс.Диску."""
    hostname = (urlparse(url).hostname or '').lower()
    return hostname in YANDEX_PUBLIC_HOSTS


def _render_files_page(form, uploaded_files):
    """Отображает страницу загрузки файлов."""
    return render_template(
        'add_files.html',
        form=form,
        uploaded_files=uploaded_files,
    )


def _get_valid_files(files):
    """Возвращает список файлов с именами."""
    if not isinstance(files, list):
        files = [files]

    return [
        file_storage
        for file_storage in files
        if file_storage and file_storage.filename
    ]


def _upload_files(files):
    """Загружает файлы на Яндекс.Диск."""
    token = current_app.config.get('DISK_TOKEN')

    try:
        return asyncio.run(upload_files_async(token, files))
    except YandexDiskError as error:
        flash(
            MESSAGE_UPLOAD_ERROR_FOR_USER.format(error=error),
            'error',
        )
        return None


def _create_uploaded_file_links(results):
    """Создаёт короткие ссылки для успешно загруженных файлов."""
    uploaded_files = []

    for result in results or []:
        if not isinstance(result, dict):
            current_app.logger.error(
                LOG_INVALID_UPLOAD_RESULT,
                result,
            )
            continue

        file_url = result.get('public_url')
        if not file_url:
            current_app.logger.error(
                LOG_UPLOAD_RESULT_MISSING_URL,
                result,
            )
            continue

        try:
            short_id = URLMap.get_unique_short_id()
        except ShortIDGenerationError:
            flash(MESSAGE_SHORT_ID_GENERATION_FAILED_UI, 'error')
            break

        URLMap.create(
            original=file_url,
            short=short_id,
        )

        short_link = url_for(
            'main.redirect_view',
            short_id=short_id,
            _external=True,
        )

        uploaded_files.append({
            'filename': (
                result.get('filename') or MESSAGE_FILE_FALLBACK_NAME
            ),
            'short_link': short_link,
        })

    return uploaded_files


@main_bp.route('/', methods=['GET', 'POST'])
def index_view():
    """Главная страница с формой создания короткой ссылки."""
    form = URLForm()

    if form.validate_on_submit():
        original_link = form.original_link.data
        custom_id = (form.custom_id.data or '').strip()

        if custom_id:
            if (
                custom_id in URLMap.reserved_short_ids()
                or URLMap.short_exist(custom_id)
            ):
                flash(MESSAGE_SHORT_ID_ALREADY_EXISTS, 'error')
                return render_template('index.html', form=form)

            short_id = custom_id
        else:
            try:
                short_id = URLMap.get_unique_short_id()
            except ShortIDGenerationError:
                flash(MESSAGE_SHORT_ID_GENERATION_FAILED_UI, 'error')
                return render_template('index.html', form=form)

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
    """Загружает файлы и показывает созданные короткие ссылки."""
    form = FilesForm()
    uploaded_files = []

    if form.validate_on_submit():
        files = _get_valid_files(form.files.data or [])

        if not files:
            flash(MESSAGE_SELECT_FILE, 'error')
        else:
            results = _upload_files(files)

            if results is not None:
                uploaded_files = _create_uploaded_file_links(results)

                if not uploaded_files:
                    flash(MESSAGE_FILE_UPLOAD_FAILED, 'error')

    return _render_files_page(form, uploaded_files)


@main_bp.route('/<short_id>')
def redirect_view(short_id):
    """Перенаправляет по короткой ссылке или отдаёт файл."""
    url_map = URLMap.get(short_id)

    if url_map is None:
        return render_template('404.html'), HTTPStatus.NOT_FOUND

    original_url = url_map.original

    if _is_yandex_public_url(original_url):
        try:
            content, filename, content_type = asyncio.run(
                download_public_file(original_url)
            )
        except YandexDiskError as error:
            current_app.logger.exception(LOG_YANDEX_DOWNLOAD_FAILED)
            return (
                MESSAGE_DOWNLOAD_ERROR_FOR_USER.format(error=error),
                HTTPStatus.BAD_GATEWAY,
            )

        return send_file(
            BytesIO(content),
            mimetype=content_type,
            as_attachment=False,
            download_name=filename,
        )

    return redirect(original_url)