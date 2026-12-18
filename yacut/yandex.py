import asyncio
import uuid
from urllib.parse import parse_qs, urlparse

import aiohttp


# Базовый адрес API Яндекс.Диска для работы с файлами и папками.
YANDEX_API_URL = 'https://cloud-api.yandex.net/v1/disk/resources'

# Адрес API для получения временной ссылки на скачивание публичного файла.
YANDEX_PUBLIC_DOWNLOAD_URL = (
    'https://cloud-api.yandex.net/v1/disk/public/resources/download'
)

# Папка приложения на Яндекс.Диске, куда загружаются файлы.
UPLOAD_FOLDER = 'app:/yacut'


# Тип исключения для ошибок при работе с Яндекс.Диском.
class YandexDiskError(Exception):
    """Ошибка при работе с API Яндекс.Диска."""


def _clean_token(token):
    """Очистка OAuth-токена от лишних пробелов, кавычек и префикса."""
    # Обработка None и удаление пробелов и кавычек по краям строки.
    token = (token or '').strip().strip('"').strip("'")

    # Если в начале уже есть префикс OAuth, он удаляется,
    # чтобы ниже добавить его ровно один раз.
    if token.lower().startswith('oauth '):
        token = token[6:].strip()

    # Без токена запросы к API выполнить нельзя.
    if not token:
        raise YandexDiskError(
            'Не задан DISK_TOKEN. Проверьте переменную окружения.'
        )

    return token


async def _raise_api_error(response, action):
    """Создание исключения с кодом ответа и деталями ошибки API."""
    # Сначала прочитать тело ответа как JSON.
    try:
        details = await response.json()
    # Если ответ не является JSON, то как обычный текст.
    except (aiohttp.ContentTypeError, ValueError):
        details = await response.text()

    # Отдельная обработка ошибки авторизации.
    if response.status == 401:
        raise YandexDiskError(
            f'{action}: Яндекс.Диск не принял OAuth-токен (HTTP 401). '
            'Проверьте DISK_TOKEN.'
        )

    # Включение для остальных ошибок в сообщение HTTP-код
    # и содержимое ответа сервера.
    raise YandexDiskError(
        f'{action}: HTTP {response.status}: {details}'
    )


async def ensure_folder_exists(session, headers):
    """Создание папки приложения на Диске, если её ещё нет."""
    # Отправка PUT-запрос на создание папки.
    async with session.put(
        YANDEX_API_URL,
        headers=headers,
        params={'path': UPLOAD_FOLDER},
    ) as response:
        # Код 201 означает, что папка создана.
        # Код 409 означает, что папка уже существует.
        if response.status not in (201, 409):
            await _raise_api_error(
                response,
                'Не удалось создать папку на Яндекс.Диске'
            )


async def upload_one_file(session, headers, file_storage):
    """Загрузка одного файла и возвращения его постоянной публичной ссылки."""
    # Получение имени загружаемого файла.
    filename = file_storage.filename

    # Файл не загружается, если у него отсутствует имя.
    if not filename:
        raise YandexDiskError('У файла отсутствует имя.')

    # Добавление к имени случайного UUID, чтобы избежать совпадений имён.
    disk_path = f'{UPLOAD_FOLDER}/{uuid.uuid4().hex}_{filename}'

    # Запрос у Яндекс.Диска временный адрес для загрузки файла.
    async with session.get(
        f'{YANDEX_API_URL}/upload',
        headers=headers,
        params={
            'path': disk_path,
            'overwrite': 'false',
        },
    ) as response:
        # Проверка, что API успешно вернул адрес загрузки.
        if response.status != 200:
            await _raise_api_error(
                response,
                f'Не удалось получить адрес загрузки для {filename}'
            )

        # Сохранение данных ответа, включая адрес загрузки.
        upload_data = await response.json()

    # Извлечение временного адреса загрузки из ответа API.
    upload_href = upload_data.get('href')
    if not upload_href:
        raise YandexDiskError(
            'Яндекс.Диск не вернул адрес загрузки.'
        )

    # Чтение содержимого файла.
    file_content = file_storage.read()

    # Отправление байтов файла на временный адрес загрузки.
    # Передача содержимого напрямую, а не в формате multipart.
    async with session.put(
        upload_href,
        data=file_content,
        headers={'Content-Type': 'application/octet-stream'},
    ) as response:
        # Успешные коды ответа, которые может вернуть API.
        if response.status not in (200, 201, 202):
            await _raise_api_error(
                response,
                f'Не удалось загрузить файл {filename}'
            )

    # Загруженный файл публично доступный.
    async with session.put(
        f'{YANDEX_API_URL}/publish',
        headers=headers,
        params={'path': disk_path},
    ) as response:
        # Проверка, что публикация прошла успешно.
        if response.status not in (200, 201, 202, 204):
            await _raise_api_error(
                response,
                f'Не удалось опубликовать файл {filename}'
            )

    # Запрос сведений о файле, чтобы получить постоянную публичную ссылку.
    async with session.get(
        YANDEX_API_URL,
        headers=headers,
        params={'path': disk_path},
    ) as response:
        # Проверка успешности запроса сведений о файле.
        if response.status != 200:
            await _raise_api_error(
                response,
                f'Не удалось получить сведения о файле {filename}'
            )

        # Сохранение данных о загруженном файле.
        resource_data = await response.json()

    # Получение публичной ссылки из ответа API.
    public_url = resource_data.get('public_url')
    if not public_url:
        raise YandexDiskError(
            f'Яндекс.Диск не вернул публичную ссылку для {filename}.'
        )

    # Возвращение имени файла и его публичной ссылки.
    return {
        'filename': filename,
        'public_url': public_url,
    }


async def upload_files_async(token, files):
    """Создание папки приложения и параллельной загрузки выбранных файлов."""
    # Очистка токена и добавление его в заголовок авторизации.
    clean_token = _clean_token(token)
    headers = {'Authorization': f'OAuth {clean_token}'}

    # Установка общего тайм-аута запросов к API.
    timeout = aiohttp.ClientTimeout(total=300)

    # Создание HTTP-сессии, общей для всех запросов в рамках этой операции.
    async with aiohttp.ClientSession(timeout=timeout) as session:
        # Проверка наличия папки для загрузки и при необходимости её создание.
        await ensure_folder_exists(session, headers)

        # Создание задач для всех файлов с непустыми именами.
        tasks = [
            upload_one_file(session, headers, file_storage)
            for file_storage in files
            if file_storage and file_storage.filename
        ]

        # Запуск загрузки файлов параллельно и возвращение результатов.
        return await asyncio.gather(*tasks)


async def download_public_file(public_url):
    """
    Получение актуальной временной ссылки на скачивание публичного файла,
    скачивание файла и возвращение его содержимого, имя и MIME-тип.
    """
    # Установка общего тайм-аута запросов к API и файлу.
    timeout = aiohttp.ClientTimeout(total=300)

    # Создание HTTP-сессии для получения ссылки и скачивания файла.
    async with aiohttp.ClientSession(timeout=timeout) as session:
        # Запрос актуальной временной ссылки для скачивания.
        async with session.get(
            YANDEX_PUBLIC_DOWNLOAD_URL,
            params={'public_key': public_url},
        ) as response:
            # Проверка, что API вернул ссылку для скачивания.
            if response.status != 200:
                await _raise_api_error(
                    response,
                    'Не удалось получить ссылку для скачивания'
                )

            # Сохранение ответа API с временной ссылкой.
            download_data = await response.json()

        # Извлечение временного адреса скачивания.
        download_href = download_data.get('href')
        if not download_href:
            raise YandexDiskError(
                'Яндекс.Диск не вернул ссылку для скачивания.'
            )

        # Скачивание файла по временной ссылке.
        # aiohttp автоматически следует за перенаправлениями.
        async with session.get(download_href) as response:
            # Код 200 означает обычный успешный ответ,
            # а 206 — успешную передачу части файла.
            if response.status not in (200, 206):
                await _raise_api_error(
                    response,
                    'Не удалось скачать файл с Яндекс.Диска'
                )

            # Чтение содержимого файла в память.
            content = await response.read()

            # Получение MIME-типа из заголовков ответа.
            # Если он отсутствует, используется тип для бинарных данных.
            content_type = response.headers.get(
                'Content-Type',
                'application/octet-stream',
            )

        # Извлечение имени файла из параметров временной ссылки.
        query = parse_qs(urlparse(download_href).query)
        filename = query.get('filename', ['downloaded_file'])[0]

    # Возвращение содержимого файла, его имени и MIME-типа.
    return content, filename, content_type