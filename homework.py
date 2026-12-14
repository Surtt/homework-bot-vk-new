import logging
import os
import random
import sys
import time
from http import HTTPStatus

import requests
import vk_api
from dotenv import load_dotenv

from exceptions import (
    ApiResponseError,
    EndpointError,
    SendMessageError,
    TokenError,
)

load_dotenv()


PRACTICUM_TOKEN = os.getenv('PRACTICUM_TOKEN')
VK_TOKEN = os.getenv('VK_TOKEN')
VK_USER_ID = os.getenv('VK_USER_ID')

RETRY_PERIOD_IN_SECONDS = 600
RETRY_PERIOD = RETRY_PERIOD_IN_SECONDS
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
    handlers=(logging.StreamHandler(sys.stdout),),
)

logger = logging.getLogger(__name__)


def check_tokens():
    """Проверяет доступность переменных окружения."""
    tokens = {
        'PRACTICUM_TOKEN': PRACTICUM_TOKEN,
        'VK_TOKEN': VK_TOKEN,
        'VK_USER_ID': VK_USER_ID,
    }

    missing_tokens = [
        repr(token_name)
        for token_name, token_value in tokens.items()
        if not token_value
    ]

    if missing_tokens:
        missing = ', '.join(missing_tokens)
        raise TokenError(
            f'Отсутствует обязательная переменная окружения: {missing}'
        )


def send_message(vk, message):
    """Отправляет сообщение пользователю в ВК."""
    try:
        vk.messages.send(
            user_id=VK_USER_ID,
            message=message,
            random_id=random.randint(0, 100000),
        )
    except (vk_api.exceptions.VkApiError, requests.RequestException) as error:
        raise SendMessageError(f'Сбой при отправке сообщения: {error}')
    else:
        logger.debug(f'Сообщение отправлено: {message}')


def get_api_answer(timestamp):
    """Делает запрос к API и возвращает ответ в виде словаря."""
    params = {'from_date': timestamp}
    try:
        response = requests.get(
            ENDPOINT,
            headers=HEADERS,
            params=params,
            timeout=10,
        )
    except requests.RequestException as error:
        raise ApiResponseError(f'Ошибка при запросе к API: {error}') from error

    if response.status_code != HTTPStatus.OK:
        status_code = response.status_code
        response_text = response.text
        raise EndpointError(
            f'Эндпоинт {ENDPOINT} недоступен. '
            f'Параметры запроса: {params}. '
            f'Код ответа API: {status_code}. '
            f'Ответ: {response_text}'
        )
    return response.json()


def check_response(response):
    """Проверяет ответ API на соответствие документации."""
    if not isinstance(response, dict):
        response_type = type(response).__name__
        raise TypeError(
            f'Ответ API не является словарем. Получен тип: {response_type}'
        )

    if 'homeworks' not in response:
        raise KeyError('В ответе API отсутствует ключ "homeworks".')

    if 'current_date' not in response:
        raise KeyError('В ответе API отсутствует ключ "current_date".')

    homeworks = response['homeworks']
    if not isinstance(homeworks, list):
        homeworks_type = type(homeworks).__name__
        raise TypeError(
            'Ключ "homeworks" в ответе API не является списком. '
            f'Получен тип: {homeworks_type}'
        )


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
            api_answer = get_api_answer(timestamp)
            check_response(api_answer)
            homeworks = api_answer['homeworks']
            if not homeworks:
                logger.debug('Нет новых статусов домашних работ.')
                continue
            message = parse_status(homeworks[0])
            send_message(vk, message)
            timestamp = api_answer.get('current_date', timestamp)
        except Exception as error:
            message = f'Сбой в работе программы: {error}'
            logger.error(message)

            if (
                not isinstance(error, SendMessageError)
                and message != last_error_message
            ):
                try:
                    send_message(vk, message)
                except SendMessageError as send_error:
                    logger.error(send_error)
                else:
                    last_error_message = message
        finally:
            time.sleep(RETRY_PERIOD)


if __name__ == '__main__':
    main()
