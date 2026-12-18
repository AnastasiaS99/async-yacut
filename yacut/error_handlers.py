from flask import jsonify, render_template, request


def register_error_handlers(app):
    # Регистрирация обработчика ошибки 404 — запрошенная страница не найдена.
    @app.errorhandler(404)
    def page_not_found(error):
        if request.path.startswith('/api/'):
            return jsonify({
                'message': 'Указанный id не найден'
            }), 404

        # Для обычных страниц сайта показывается HTML-шаблон ошибки.
        return render_template('404.html'), 404

    # Регистрация обработчика ошибки 500 — внутренняя ошибка сервера.
    @app.errorhandler(500)
    def internal_server_error(error):
        if request.path.startswith('/api/'):
            return jsonify({
                'message': 'Внутренняя ошибка сервера'
            }), 500

        # Для обычных страниц сайта показывается HTML-шаблон ошибки.
        return render_template('500.html'), 500