from http import HTTPStatus

from flask import jsonify, render_template, request

from .constants import (
    API_PREFIX,
    API_MESSAGE_KEY,
    MESSAGE_INTERNAL_SERVER_ERROR,
    MESSAGE_SHORT_ID_NOT_FOUND,
)


def register_error_handlers(app):
    """Регистрирует обработчики HTTP-ошибок приложения."""

    @app.errorhandler(HTTPStatus.NOT_FOUND)
    def page_not_found(error):
        if request.path.startswith(API_PREFIX):
            return jsonify({
                API_MESSAGE_KEY: MESSAGE_SHORT_ID_NOT_FOUND,
            }), HTTPStatus.NOT_FOUND

        return render_template('404.html'), HTTPStatus.NOT_FOUND

    @app.errorhandler(HTTPStatus.INTERNAL_SERVER_ERROR)
    def internal_server_error(error):
        if request.path.startswith(API_PREFIX):
            return jsonify({
                API_MESSAGE_KEY: MESSAGE_INTERNAL_SERVER_ERROR,
            }), HTTPStatus.INTERNAL_SERVER_ERROR

        return (
            render_template('500.html'),
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )