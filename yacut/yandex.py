import asyncio
from urllib.parse import parse_qs, urlparse

import aiohttp


YANDEX_API_URL = (
    'https://cloud-api.yandex.net/v1/disk/resources'
)

YANDEX_PUBLIC_DOWNLOAD_URL = (
    'https://cloud-api.yandex.net/v1/disk/public/resources/download'
)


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


async def upload_one_file(session, headers, file_storage):
    """Загружает файл и получает ссылку для его скачивания."""
    filename = file_storage.filename

    if not filename:
        raise YandexDiskError('У файла отсутствует имя.')

    # Путь в папке приложения. Пробела перед app: нет.
    disk_path = f'app:/{filename}'

    # 1. Получаем временный адрес загрузки.
    async with session.get(
        f'{YANDEX_API_URL}/upload',
        headers=headers,
        params={
            'path': disk_path,
            'overwrite': 'true',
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

    # 2. Загружаем файл по временному адресу.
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

    # 3. Получаем временную ссылку для скачивания.
    async with session.get(
        f'{YANDEX_API_URL}/download',
        headers=headers,
        params={'path': disk_path},
    ) as response:
        if response.status != 200:
            await _raise_api_error(
                response,
                (
                    'Не удалось получить ссылку для скачивания '
                    f'файла {filename}'
                ),
            )

        download_data = await response.json()

    download_href = download_data.get('href')
    if not download_href:
        raise YandexDiskError(
            f'Яндекс.Диск не вернул ссылку для скачивания {filename}.'
        )

    return {
        'filename': filename,
        'public_url': download_href,
    }


async def upload_files_async(token, files):
    """Загружает файлы и возвращает их имена и ссылки."""
    clean_token = _clean_token(token)
    headers = {
        'Authorization': f'OAuth {clean_token}',
    }
    timeout = aiohttp.ClientTimeout(total=300)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        tasks = [
            upload_one_file(session, headers, file_storage)
            for file_storage in files
            if file_storage and file_storage.filename
        ]
        return await asyncio.gather(*tasks)


async def download_public_file(public_url):
    """Скачивает файл и возвращает содержимое, имя и MIME-тип."""
    timeout = aiohttp.ClientTimeout(total=300)
    hostname = (urlparse(public_url).hostname or '').lower()

    async with aiohttp.ClientSession(timeout=timeout) as session:
        if hostname == 'downloader.disk.yandex.ru':
            # Это уже временная прямая ссылка на файл — скачиваем её.
            download_href = public_url
        else:
            # Для обычной публичной ссылки сначала запрашиваем адрес скачивания.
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