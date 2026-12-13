import logging
import os
import random
import sys
import time
from http import HTTPStatus

import requests
import vk_api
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
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


class TokenError(Exception):
    """Ошибка отсутствия токена."""


class ApiResponseError(Exception):
    """Ошибка запроса к API."""


class EndpointError(Exception):
    """Ошибка ответа API."""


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


def send_message(vk, message):
    """Отправляет сообщение пользователю в ВК."""
    try:
        vk.messages.send(
            user_id=VK_USER_ID,
            message=message,
            random_id=random.randint(0, 100000),
        )
    except Exception as error:
        logger.error(f'Сбой при отправке сообщения: {error}')
    else:
        logger.debug(f'Сообщение отправлено: {message}')


def get_api_answer(timestamp):
    """Делает запрос к API и возвращает ответ в виде словаря."""
    try:
        response = requests.get(
            ENDPOINT,
            headers=HEADERS,
            params={'from_date': timestamp},
            timeout=10,
        )
    except requests.RequestException as error:
        raise ApiResponseError(f'Ошибка при запросе к API: {error}')

    if response.status_code != HTTPStatus.OK:
        raise EndpointError(
            f'Эндпоинт {ENDPOINT} недоступен. '
            f'Код ответа API: {response.status_code}'
        )
    return response.json()


def check_response(response):
    """Проверяет ответ API на соответствие документации."""
    if not isinstance(response, dict):
        raise TypeError('Ответ API не является словарем.')

    if 'homeworks' not in response:
        raise KeyError('В ответе API отсутствует ключ "homeworks".')

    if 'current_date' not in response:
        raise KeyError('В ответе API отсутствует ключ "current_date".')

    if not isinstance(response['homeworks'], list):
        raise TypeError('Ключ "homeworks" в ответе API не является списком.')


def parse_status(homework):
    """Маппит статус работы на соответствующее сообщение для отправки."""
    if 'homework_name' not in homework:
        raise KeyError('В словаре homework отсутствует ключ "homework_name".')

    if 'status' not in homework:
        raise KeyError('В словаре homework отсутствует ключ "status".')

    homework_name = homework.get('homework_name')
    status = homework.get('status')

    if status not in HOMEWORK_VERDICTS:
        raise ValueError(f'Неизвестный статус работы: {status}')

    verdict = HOMEWORK_VERDICTS[status]

    return f'Изменился статус проверки работы "{homework_name}". {verdict}'


def main():
    """Основная логика работы бота."""
    try:
        check_tokens()
    except TokenError as error:
        logger.critical(error)
        sys.exit('Программа принудительно остановлена.')

    # Создаем сессию для бота
    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()
    timestamp = int(time.time())

    last_error_message = ''

    while True:
        try:
            response = get_api_answer(timestamp)
            check_response(response)
            homeworks = response['homeworks']
            if homeworks:
                message = parse_status(homeworks[0])
                send_message(vk, message)
            else:
                logger.debug('Нет новых статусов домашних работ.')
            timestamp = response.get('current_date', timestamp)
        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            logger.error(message)

            if message != last_error_message:
                send_message(vk, message)
                last_error_message = message

        time.sleep(RETRY_PERIOD)


if __name__ == '__main__':
    main()
