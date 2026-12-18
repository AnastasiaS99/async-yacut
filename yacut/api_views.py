from flask import Blueprint, jsonify, request, url_for

from .models import URLMap


# Создание Blueprint-ов для API.
api_bp = Blueprint(
    'api',
    __name__,
    url_prefix='/api/id'
)


# Обработка POST-запросов для создания короткой ссылки.
@api_bp.route('/', methods=['POST'])
def create_short_link():
    # silent=True для того, чтобы избежать исключения, если JSON отсутствует
    # или имеет некорректный формат.
    data = request.get_json(silent=True)

    # Если тело запроса пустое или JSON не удалось прочитать,
    # возвращается ошибка 400 — некорректный запрос.
    if not data:
        return jsonify({
            'message': 'Отсутствует тело запроса'
        }), 400

    # Получение исходной URL, необязательного пользовательского идентификатора.
    original = data.get('url')
    custom_id = data.get('custom_id')

    # Поле url обязательно для создания короткой ссылки.
    if not original:
        return jsonify({
            'message': 'Отсутствует обязательное поле url'
        }), 400

    # Проверка корректности, если пользователь передал custom_id
    if custom_id is not None:
        # Идентификатор должен быть непустой строкой.
        if not isinstance(custom_id, str) or not custom_id:
            return jsonify({
                'message': 'Некорректное значение custom_id'
            }), 400

        # Ограничение длины пользовательского идентификатора
        # шестнадцатью символами.
        if len(custom_id) > 16:
            return jsonify({
                'message': (
                    'Короткая ссылка не должна превышать '
                    '16 символов'
                )
            }), 400

        # Проверка, что идентификатор не занят и не совпадает
        # с зарезервированным значением 'files'.
        if custom_id == 'files' or URLMap.short_exist(custom_id):
            return jsonify({
                'message': (
                    'Предложенный вариант короткой ссылки '
                    'уже существует.'
                )
            }), 400

        short_id = custom_id
    else:
        # Если пользователь не указал идентификатор,
        # генерируется уникальный автоматически.
        short_id = URLMap.get_unique_short_id()

    # Сохранение соответствия короткого идентификатора
    # исходному URL в базе данных.
    URLMap.create(
        original=original,
        short=short_id
    )

    # Формирование полного адреса короткой ссылки,
    # используя маршрут перенаправления из Blueprint main.
    short_link = url_for(
        'main.redirect_view',
        short_id=short_id,
        _external=True
    )

    # Возвращение исходного URL и созданной короткой ссылки.
    # Код 201 означает, что ресурс успешно создан.
    return jsonify({
        'url': original,
        'short_link': short_link
    }), 201


# Обработка GET-запрос для получения исходного URL
# по короткому идентификатору.
@api_bp.route('/<short_id>/', methods=['GET'])
def get_original_link(short_id):
    # Поиск записи с указанным коротким идентификатором.
    url_map = URLMap.get(short_id)

    # В случае, если запись не найдена, возвращается ошибка 404.
    if url_map is None:
        return jsonify({
            'message': 'Указанный id не найден'
        }), 404

    # Если запись найдена, возвращается исходный URL.
    return jsonify({
        'url': url_map.original
    }), 200