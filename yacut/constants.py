"""Общие константы приложения."""

import string


# Короткие идентификаторы
MIN_SHORT_ID_LENGTH = 1
SHORT_ID_LENGTH = 6
MAX_SHORT_ID_LENGTH = 16
SHORT_ID_GENERATION_MAX_ATTEMPTS = 100
SHORT_ID_ALPHABET = string.ascii_letters + string.digits
CUSTOM_ID_PATTERN = r'^[a-zA-Z0-9]{1,16}$'
RESERVED_SHORT_IDS = frozenset({'files'})

# Ограничения модели
MAX_ORIGINAL_URL_LENGTH = 2048

# API: поля и сообщения
API_PREFIX = '/api/'
API_MESSAGE_KEY = 'message'
API_URL_KEY = 'url'
API_CUSTOM_ID_KEY = 'custom_id'
API_SHORT_LINK_KEY = 'short_link'

MESSAGE_REQUEST_BODY_REQUIRED = 'Отсутствует тело запроса'
MESSAGE_URL_REQUIRED = '"url" является обязательным полем!'
MESSAGE_INVALID_CUSTOM_ID = (
    'Указано недопустимое имя для короткой ссылки'
)
MESSAGE_SHORT_ID_ALREADY_EXISTS = (
    'Предложенный вариант короткой ссылки '
    'уже существует.'
)
MESSAGE_SHORT_ID_NOT_FOUND = 'Указанный id не найден'
MESSAGE_INTERNAL_SERVER_ERROR = 'Внутренняя ошибка сервера'
MESSAGE_SHORT_ID_GENERATION_FAILED = (
    'Не удалось подобрать свободный короткий идентификатор.'
)

# Формы и сообщения в интерфейсе
FORM_LABEL_ORIGINAL_LINK = 'Длинная ссылка'
FORM_LABEL_CUSTOM_ID = 'Ваш вариант короткой ссылки'
FORM_LABEL_FILES = 'Файлы'
FORM_LABEL_SUBMIT_CREATE = 'Создать'
FORM_LABEL_SUBMIT_UPLOAD = 'Загрузить'

MESSAGE_FIELD_REQUIRED = 'Обязательное поле'
MESSAGE_INVALID_URL = 'Введите корректную ссылку'
MESSAGE_CUSTOM_ID_LENGTH = (
    f'Короткая ссылка должна содержать от '
    f'{MIN_SHORT_ID_LENGTH} до {MAX_SHORT_ID_LENGTH} символов'
)
MESSAGE_CUSTOM_ID_CHARACTERS = (
    'Допустимы только латинские буквы и цифры'
)
MESSAGE_FILES_REQUIRED = 'Загрузите хотя бы один файл'
MESSAGE_SELECT_FILE = 'Выберите хотя бы один файл.'
MESSAGE_FILE_UPLOAD_FAILED = 'Не удалось получить ссылки на загруженные файлы.'
MESSAGE_FILE_FALLBACK_NAME = 'Файл'
MESSAGE_SHORT_ID_GENERATION_FAILED_UI = (
    'Не удалось создать короткую ссылку. Попробуйте ещё раз.'
)

# Ошибки и логирование
LOG_INVALID_UPLOAD_RESULT = (
    'Некорректный результат загрузки файла: %r'
)
LOG_UPLOAD_RESULT_MISSING_URL = (
    'В результате загрузки отсутствует ссылка: %r'
)
LOG_YANDEX_DOWNLOAD_FAILED = (
    'Не удалось скачать файл с Яндекс.Диска'
)

# Яндекс.Диск: адреса и параметры
YANDEX_API_URL = 'https://cloud-api.yandex.net/v1/disk/resources'
YANDEX_PUBLIC_DOWNLOAD_URL = (
    'https://cloud-api.yandex.net/v1/disk/public/resources/download'
)
YANDEX_PUBLIC_HOSTS = frozenset({
    'yadi.sk',
    'disk.yandex.ru',
    'disk.yandex.com',
    'downloader.disk.yandex.ru',
})
YANDEX_DIRECT_DOWNLOAD_HOST = 'downloader.disk.yandex.ru'

YANDEX_UPLOAD_ENDPOINT = '/upload'
YANDEX_DOWNLOAD_ENDPOINT = '/download'
YANDEX_APP_PATH_PREFIX = 'app:/'
YANDEX_OVERWRITE_PARAM = 'overwrite'
YANDEX_OVERWRITE_VALUE = 'true'
YANDEX_PATH_PARAM = 'path'
YANDEX_PUBLIC_KEY_PARAM = 'public_key'

YANDEX_AUTH_HEADER = 'Authorization'
YANDEX_AUTH_SCHEME = 'OAuth'
YANDEX_AUTH_PREFIX = 'oauth '
YANDEX_CONTENT_TYPE_HEADER = 'Content-Type'
YANDEX_OCTET_STREAM = 'application/octet-stream'
YANDEX_RESPONSE_CONTENT_TYPE = 'Content-Type'
YANDEX_FILENAME_QUERY_PARAM = 'filename'
YANDEX_DEFAULT_DOWNLOAD_FILENAME = 'downloaded_file'

YANDEX_REQUEST_TIMEOUT_SECONDS = 300
YANDEX_UPLOAD_SUCCESS_STATUSES = frozenset({200, 201, 202})
YANDEX_DOWNLOAD_SUCCESS_STATUSES = frozenset({200, 206})

# Сообщения об ошибках Яндекс.Диска
MESSAGE_DISK_TOKEN_MISSING = (
    'Не задан DISK_TOKEN. Проверьте переменную окружения.'
)
MESSAGE_DISK_OAUTH_REJECTED = (
    '{action}: Яндекс.Диск не принял OAuth-токен (HTTP 401). '
    'Проверьте DISK_TOKEN.'
)
MESSAGE_YANDEX_API_ERROR = '{action}: HTTP {status}: {details}'
MESSAGE_FILE_NAME_MISSING = 'У файла отсутствует имя.'
MESSAGE_UPLOAD_HREF_MISSING = (
    'Яндекс.Диск не вернул адрес загрузки.'
)
MESSAGE_DOWNLOAD_HREF_MISSING = (
    'Яндекс.Диск не вернул ссылку для скачивания.'
)
MESSAGE_DOWNLOAD_HREF_FOR_FILE_MISSING = (
    'Яндекс.Диск не вернул ссылку для скачивания {filename}.'
)
MESSAGE_GET_UPLOAD_URL_FAILED = (
    'Не удалось получить адрес загрузки для {filename}'
)
MESSAGE_UPLOAD_FILE_FAILED = 'Не удалось загрузить файл {filename}'
MESSAGE_GET_FILE_DOWNLOAD_URL_FAILED = (
    'Не удалось получить ссылку для скачивания файла {filename}'
)
MESSAGE_GET_DOWNLOAD_URL_FAILED = (
    'Не удалось получить ссылку для скачивания'
)
MESSAGE_DOWNLOAD_FILE_FAILED = (
    'Не удалось скачать файл с Яндекс.Диска'
)
MESSAGE_DOWNLOAD_ERROR_FOR_USER = 'Не удалось скачать файл: {error}'
MESSAGE_UPLOAD_ERROR_FOR_USER = 'Ошибка загрузки файлов: {error}'