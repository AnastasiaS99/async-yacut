import re
from http import HTTPStatus

from flask import Blueprint, jsonify, request, url_for

from .constants import (
    API_CUSTOM_ID_KEY,
    API_MESSAGE_KEY,
    API_SHORT_LINK_KEY,
    API_URL_KEY,
    CUSTOM_ID_PATTERN,
    MESSAGE_INVALID_CUSTOM_ID,
    MESSAGE_REQUEST_BODY_REQUIRED,
    MESSAGE_SHORT_ID_ALREADY_EXISTS,
    MESSAGE_SHORT_ID_GENERATION_FAILED,
    MESSAGE_SHORT_ID_NOT_FOUND,
    MESSAGE_URL_REQUIRED,
)
from .models import ShortIDGenerationError, URLMap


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
            API_MESSAGE_KEY: MESSAGE_REQUEST_BODY_REQUIRED,
        }), HTTPStatus.BAD_REQUEST

    original = data.get(API_URL_KEY)
    custom_id = data.get(API_CUSTOM_ID_KEY)

    if not original:
        return jsonify({
            API_MESSAGE_KEY: MESSAGE_URL_REQUIRED,
        }), HTTPStatus.BAD_REQUEST

    if custom_id is not None and not isinstance(custom_id, str):
        return jsonify({
            API_MESSAGE_KEY: MESSAGE_INVALID_CUSTOM_ID,
        }), HTTPStatus.BAD_REQUEST

    # Пустой или отсутствующий custom_id означает автогенерацию.
    if custom_id:
        if not re.fullmatch(CUSTOM_ID_PATTERN, custom_id):
            return jsonify({
                API_MESSAGE_KEY: MESSAGE_INVALID_CUSTOM_ID,
            }), HTTPStatus.BAD_REQUEST

        if custom_id in URLMap.reserved_short_ids():
            return jsonify({
                API_MESSAGE_KEY: MESSAGE_INVALID_CUSTOM_ID,
            }), HTTPStatus.BAD_REQUEST

        if URLMap.short_exist(custom_id):
            return jsonify({
                API_MESSAGE_KEY: MESSAGE_SHORT_ID_ALREADY_EXISTS,
            }), HTTPStatus.BAD_REQUEST

        short_id = custom_id
    else:
        try:
            short_id = URLMap.get_unique_short_id()
        except ShortIDGenerationError:
            return jsonify({
                API_MESSAGE_KEY: MESSAGE_SHORT_ID_GENERATION_FAILED,
            }), HTTPStatus.SERVICE_UNAVAILABLE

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
        API_URL_KEY: original,
        API_SHORT_LINK_KEY: short_link,
    }), HTTPStatus.CREATED


@api_bp.route('/<short_id>/', methods=['GET'])
def get_original_link(short_id):
    """Возвращает исходный URL по короткому идентификатору."""
    url_map = URLMap.get(short_id)

    if url_map is None:
        return jsonify({
            API_MESSAGE_KEY: MESSAGE_SHORT_ID_NOT_FOUND,
        }), HTTPStatus.NOT_FOUND

    return jsonify({
        API_URL_KEY: url_map.original,
    }), HTTPStatus.OK