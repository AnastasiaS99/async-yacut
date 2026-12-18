import re

from flask import Blueprint, jsonify, request, url_for

from .models import URLMap


api_bp = Blueprint(
    'api',
    __name__,
    url_prefix='/api/id',
)


@api_bp.route('/', methods=['POST'])
def create_short_link():
    """Создаёт короткую ссылку."""
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            'message': 'Отсутствует тело запроса',
        }), 400

    original = data.get('url')
    custom_id = data.get('custom_id')

    if not original:
        return jsonify({
            'message': "Отсутствует обязательное поле 'url'",
        }), 400

    if custom_id is not None and not isinstance(custom_id, str):
        return jsonify({
            'message': 'Указано недопустимое имя для короткой ссылки',
        }), 400

    # Пустой custom_id означает, что идентификатор нужно сгенерировать.
    if custom_id:
        # Разрешены только латинские буквы и цифры; длина — до 16 символов.
        if not re.fullmatch(r'[a-zA-Z0-9]{1,16}', custom_id):
            return jsonify({
                'message': 'Указано недопустимое имя для короткой ссылки',
            }), 400

        # Имя files зарезервировано, а идентификатор должен быть уникальным.
        if custom_id == 'files' or URLMap.short_exist(custom_id):
            return jsonify({
                'message': 'Указано недопустимое имя для короткой ссылки',
            }), 400

        short_id = custom_id
    else:
        short_id = URLMap.get_unique_short_id()

    URLMap.create(
        original=original,
        short=short_id,
    )

    short_link = url_for(
        'main.redirect_view',
        short_id=short_id,
        _external=True,
    )

    return jsonify({
        'url': original,
        'short_link': short_link,
    }), 201


@api_bp.route('/<short_id>/', methods=['GET'])
def get_original_link(short_id):
    """Возвращает исходный URL по короткому идентификатору."""
    url_map = URLMap.get(short_id)

    if url_map is None:
        return jsonify({
            'message': 'Указанный id не найден',
        }), 404

    return jsonify({
        'url': url_map.original,
    }), 200