import asyncio
from urllib.parse import parse_qs, urlparse

import aiohttp
from http import HTTPStatus

from .constants import (
    MESSAGE_DISK_OAUTH_REJECTED,
    MESSAGE_DISK_TOKEN_MISSING,
    MESSAGE_DOWNLOAD_FILE_FAILED,
    MESSAGE_DOWNLOAD_HREF_FOR_FILE_MISSING,
    MESSAGE_DOWNLOAD_HREF_MISSING,
    MESSAGE_FILE_NAME_MISSING,
    MESSAGE_GET_DOWNLOAD_URL_FAILED,
    MESSAGE_GET_FILE_DOWNLOAD_URL_FAILED,
    MESSAGE_GET_UPLOAD_URL_FAILED,
    MESSAGE_UPLOAD_FILE_FAILED,
    MESSAGE_UPLOAD_HREF_MISSING,
    MESSAGE_YANDEX_API_ERROR,
    YANDEX_API_URL,
    YANDEX_APP_PATH_PREFIX,
    YANDEX_AUTH_HEADER,
    YANDEX_AUTH_PREFIX,
    YANDEX_AUTH_SCHEME,
    YANDEX_CONTENT_TYPE_HEADER,
    YANDEX_DEFAULT_DOWNLOAD_FILENAME,
    YANDEX_DIRECT_DOWNLOAD_HOST,
    YANDEX_DOWNLOAD_ENDPOINT,
    YANDEX_DOWNLOAD_SUCCESS_STATUSES,
    YANDEX_FILENAME_QUERY_PARAM,
    YANDEX_OCTET_STREAM,
    YANDEX_OVERWRITE_PARAM,
    YANDEX_OVERWRITE_VALUE,
    YANDEX_PATH_PARAM,
    YANDEX_PUBLIC_DOWNLOAD_URL,
    YANDEX_PUBLIC_KEY_PARAM,
    YANDEX_REQUEST_TIMEOUT_SECONDS,
    YANDEX_RESPONSE_CONTENT_TYPE,
    YANDEX_UPLOAD_ENDPOINT,
    YANDEX_UPLOAD_SUCCESS_STATUSES,
)


class YandexDiskError(Exception):
    """Ошибка при работе с API Яндекс.Диска."""


def _clean_token(token):
    """Очищает OAuth-токен от пробелов, кавычек и префикса."""
    token = (token or '').strip().strip('"').strip("'")

    if token.lower().startswith(YANDEX_AUTH_PREFIX):
        token = token[len(YANDEX_AUTH_PREFIX):].strip()

    if not token:
        raise YandexDiskError(MESSAGE_DISK_TOKEN_MISSING)

    return token


async def _raise_api_error(response, action):
    """Создаёт исключение с кодом ответа и сообщением API."""
    try:
        details = await response.json()
    except (aiohttp.ContentTypeError, ValueError):
        details = await response.text()

    if response.status == HTTPStatus.UNAUTHORIZED:
        raise YandexDiskError(
            MESSAGE_DISK_OAUTH_REJECTED.format(action=action)
        )

    raise YandexDiskError(
        MESSAGE_YANDEX_API_ERROR.format(
            action=action,
            status=response.status,
            details=details,
        )
    )


async def upload_one_file(session, headers, file_storage):
    """Загружает файл и получает ссылку для его скачивания."""
    filename = file_storage.filename

    if not filename:
        raise YandexDiskError(MESSAGE_FILE_NAME_MISSING)

    disk_path = f'{YANDEX_APP_PATH_PREFIX}{filename}'

    async with session.get(
        f'{YANDEX_API_URL}{YANDEX_UPLOAD_ENDPOINT}',
        headers=headers,
        params={
            YANDEX_PATH_PARAM: disk_path,
            YANDEX_OVERWRITE_PARAM: YANDEX_OVERWRITE_VALUE,
        },
    ) as response:
        if response.status != HTTPStatus.OK:
            await _raise_api_error(
                response,
                MESSAGE_GET_UPLOAD_URL_FAILED.format(filename=filename),
            )

        upload_data = await response.json()

    upload_href = upload_data.get('href')
    if not upload_href:
        raise YandexDiskError(MESSAGE_UPLOAD_HREF_MISSING)

    async with session.put(
        upload_href,
        data=file_storage.read(),
        headers={
            YANDEX_CONTENT_TYPE_HEADER: YANDEX_OCTET_STREAM,
        },
    ) as response:
        if response.status not in YANDEX_UPLOAD_SUCCESS_STATUSES:
            await _raise_api_error(
                response,
                MESSAGE_UPLOAD_FILE_FAILED.format(filename=filename),
            )

    async with session.get(
        f'{YANDEX_API_URL}{YANDEX_DOWNLOAD_ENDPOINT}',
        headers=headers,
        params={
            YANDEX_PATH_PARAM: disk_path,
        },
    ) as response:
        if response.status != HTTPStatus.OK:
            await _raise_api_error(
                response,
                MESSAGE_GET_FILE_DOWNLOAD_URL_FAILED.format(
                    filename=filename
                ),
            )

        download_data = await response.json()

    download_href = download_data.get('href')
    if not download_href:
        raise YandexDiskError(
            MESSAGE_DOWNLOAD_HREF_FOR_FILE_MISSING.format(
                filename=filename
            )
        )

    return {
        'filename': filename,
        'public_url': download_href,
    }


async def upload_files_async(token, files):
    """Загружает файлы и возвращает их имена и ссылки."""
    clean_token = _clean_token(token)
    headers = {
        YANDEX_AUTH_HEADER: f'{YANDEX_AUTH_SCHEME} {clean_token}',
    }
    timeout = aiohttp.ClientTimeout(
        total=YANDEX_REQUEST_TIMEOUT_SECONDS
    )

    async with aiohttp.ClientSession(timeout=timeout) as session:
        tasks = [
            upload_one_file(session, headers, file_storage)
            for file_storage in files
            if file_storage and file_storage.filename
        ]

        return await asyncio.gather(*tasks)


async def download_public_file(public_url):
    """Скачивает файл и возвращает содержимое, имя и MIME-тип."""
    timeout = aiohttp.ClientTimeout(
        total=YANDEX_REQUEST_TIMEOUT_SECONDS
    )
    hostname = (urlparse(public_url).hostname or '').lower()

    async with aiohttp.ClientSession(timeout=timeout) as session:
        if hostname == YANDEX_DIRECT_DOWNLOAD_HOST:
            download_href = public_url
        else:
            async with session.get(
                YANDEX_PUBLIC_DOWNLOAD_URL,
                params={
                    YANDEX_PUBLIC_KEY_PARAM: public_url,
                },
            ) as response:
                if response.status != HTTPStatus.OK:
                    await _raise_api_error(
                        response,
                        MESSAGE_GET_DOWNLOAD_URL_FAILED,
                    )

                download_data = await response.json()

            download_href = download_data.get('href')
            if not download_href:
                raise YandexDiskError(MESSAGE_DOWNLOAD_HREF_MISSING)

        async with session.get(download_href) as response:
            if response.status not in YANDEX_DOWNLOAD_SUCCESS_STATUSES:
                await _raise_api_error(
                    response,
                    MESSAGE_DOWNLOAD_FILE_FAILED,
                )

            content = await response.read()
            content_type = response.headers.get(
                YANDEX_RESPONSE_CONTENT_TYPE,
                YANDEX_OCTET_STREAM,
            )

        query = parse_qs(urlparse(download_href).query)
        filename = query.get(
            YANDEX_FILENAME_QUERY_PARAM,
            [YANDEX_DEFAULT_DOWNLOAD_FILENAME],
        )[0]

    return content, filename, content_type