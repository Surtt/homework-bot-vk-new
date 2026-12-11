import logging
import os
import sys

from dotenv import load_dotenv

load_dotenv()


PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
VK_TOKEN = os.getenv('VK_TOKEN')
VK_USER_ID = os.getenv('VK_USER_ID')

RETRY_PERIOD = 600
ENDPOINT = 'https://practicum.yandex.ru/api/user_api/homework_statuses/'
HEADERS = {'Authorization': f'OAuth {PRACTICUM_TOKEN}'}


HOMEWORK_VERDICTS = {
    'approved': 'Работа проверена: ревьюеру всё понравилось. Ура!',
    'reviewing': 'Работа взята на проверку ревьюером.',
    'rejected': 'Работа проверена: у ревьюера есть замечания.',
}

logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
)

logger = logging.getLogger(__name__)


class TokenError(Exception):
    """Ошибка отсутствия токена."""


def check_tokens():
    """Проверяет доступность переменных окружения."""
    tokens = {
        'PRACTICUM_TOKEN': PRACTICUM_TOKEN,
        'VK_TOKEN': VK_TOKEN,
        'VK_USER_ID': VK_USER_ID,
    }

    missing_tokens = [
        f"'{token_name}'"
        for token_name, token_value in tokens.items()
        if not token_value
    ]

    if missing_tokens:
        raise TokenError(
            'Отсутствует обязательная переменная окружения: '
            f'{", ".join(missing_tokens)}'
        )


def send_message(vk, message): ...


def get_api_answer(timestamp): ...


def check_response(response): ...


# def parse_status(homework):
#     ...
#
#     return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def main():
    """Основная логика работы бота."""

    try:
        check_tokens()
    except TokenError as error:
        logger.critical(error)
        sys.exit('Программа принудительно остановлена.')
    # ...
    #
    # # Создаем сессию для бота
    # vk_session = ...
    # vk = ...
    # timestamp = int(time.time())
    #
    # ...
    #
    # while True:
    #     try:
    #         ...
    #
    #     except Exception as error:
    #         message = f'Сбой в работе программы: {error}'
    #         ...
    #     ...


if __name__ == '__main__':
    main()
