class TokenError(Exception):
    """Ошибка отсутствия токена."""


class ApiResponseError(Exception):
    """Ошибка запроса к API."""


class EndpointError(Exception):
    """Ошибка ответа API."""


class SendMessageError(Exception):
    """Ошибка отправки сообщения в ВК."""
