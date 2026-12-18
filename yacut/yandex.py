import asyncio
import uuid
from urllib.parse import parse_qs, urlparse

import aiohttp


YANDEX_API_URL = (
    'https://cloud-api.yandex.net/v1/disk/resources'
)

YANDEX_PUBLIC_DOWNLOAD_URL = (
    'https://cloud-api.yandex.net/v1/disk/public/resources/download'
)

UPLOAD_FOLDER = 'app:/yacut'


class YandexDiskError(Exception):
    """Ошибка при работе с API Яндекс.Диска."""


def _clean_token(token):
    """Очищает OAuth-токен от пробелов, кавычек и префикса."""
    token = (token or '').strip().strip('"').strip("'")

    if token.lower().startswith('oauth '):
        token = token[6:].strip()

    if not token:
        raise YandexDiskError(
            'Не задан DISK_TOKEN. Проверьте переменную окружения.'
        )

    return token


async def _raise_api_error(response, action):
    """Создаёт исключение с кодом ответа и сообщением API."""
    try:
        details = await response.json()
    except (aiohttp.ContentTypeError, ValueError):
        details = await response.text()

    if response.status == 401:
        raise YandexDiskError(
            f'{action}: Яндекс.Диск не принял OAuth-токен (HTTP 401). '
            'Проверьте DISK_TOKEN.'
        )

    raise YandexDiskError(
        f'{action}: HTTP {response.status}: {details}'
    )


async def ensure_folder_exists(session, headers):
    """Создаёт папку приложения на Диске, если её ещё нет."""
    async with session.put(
        YANDEX_API_URL,
        headers=headers,
        params={'path': UPLOAD_FOLDER},
    ) as response:
        if response.status not in (201, 409):
            await _raise_api_error(
                response,
                'Не удалось создать папку на Яндекс.Диске',
            )


async def upload_one_file(session, headers, file_storage):
    """Загружает файл и возвращает его постоянную публичную ссылку."""
    filename = file_storage.filename

    if not filename:
        raise YandexDiskError('У файла отсутствует имя.')

    disk_path = f'{UPLOAD_FOLDER}/{uuid.uuid4().hex}_{filename}'

    # Получаем временный адрес для загрузки.
    async with session.get(
        f'{YANDEX_API_URL}/upload',
        headers=headers,
        params={
            'path': disk_path,
            'overwrite': 'false',
        },
    ) as response:
        if response.status != 200:
            await _raise_api_error(
                response,
                f'Не удалось получить адрес загрузки для {filename}',
            )

        upload_data = await response.json()

    upload_href = upload_data.get('href')
    if not upload_href:
        raise YandexDiskError(
            'Яндекс.Диск не вернул адрес загрузки.'
        )

    # Загружаем содержимое файла.
    async with session.put(
        upload_href,
        data=file_storage.read(),
        headers={'Content-Type': 'application/octet-stream'},
    ) as response:
        if response.status not in (200, 201, 202):
            await _raise_api_error(
                response,
                f'Не удалось загрузить файл {filename}',
            )

    # Публикуем файл, чтобы получить постоянную публичную ссылку.
    async with session.put(
        f'{YANDEX_API_URL}/publish',
        headers=headers,
        params={'path': disk_path},
    ) as response:
        if response.status not in (200, 201, 202, 204):
            await _raise_api_error(
                response,
                f'Не удалось опубликовать файл {filename}',
            )

    # Получаем данные опубликованного файла.
    async with session.get(
        YANDEX_API_URL,
        headers=headers,
        params={'path': disk_path},
    ) as response:
        if response.status != 200:
            await _raise_api_error(
                response,
                f'Не удалось получить сведения о файле {filename}',
            )

        resource_data = await response.json()

    public_url = resource_data.get('public_url')
    if not public_url:
        raise YandexDiskError(
            f'Яндекс.Диск не вернул публичную ссылку для {filename}.'
        )

    return {
        'filename': filename,
        'public_url': public_url,
    }


async def upload_files_async(token, files):
    """Загружает список файлов в папку приложения на Яндекс.Диске."""
    clean_token = _clean_token(token)
    headers = {
        'Authorization': f'OAuth {clean_token}',
    }
    timeout = aiohttp.ClientTimeout(total=300)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        await ensure_folder_exists(session, headers)

        tasks = [
            upload_one_file(session, headers, file_storage)
            for file_storage in files
            if file_storage and file_storage.filename
        ]

        return await asyncio.gather(*tasks)


async def download_public_file(public_url):
    """Скачивает публичный файл и возвращает содержимое, имя и MIME-тип."""
    timeout = aiohttp.ClientTimeout(total=300)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(
            YANDEX_PUBLIC_DOWNLOAD_URL,
            params={'public_key': public_url},
        ) as response:
            if response.status != 200:
                await _raise_api_error(
                    response,
                    'Не удалось получить ссылку для скачивания',
                )

            download_data = await response.json()

        download_href = download_data.get('href')
        if not download_href:
            raise YandexDiskError(
                'Яндекс.Диск не вернул ссылку для скачивания.'
            )

        async with session.get(download_href) as response:
            if response.status not in (200, 206):
                await _raise_api_error(
                    response,
                    'Не удалось скачать файл с Яндекс.Диска',
                )

            content = await response.read()
            content_type = response.headers.get(
                'Content-Type',
                'application/octet-stream',
            )

        query = parse_qs(urlparse(download_href).query)
        filename = query.get('filename', ['downloaded_file'])[0]

    return content, filename, content_type