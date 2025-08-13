from wb_playwright import playwright_answer, playwright_only_stars_answer
from config import WB_API_KEY, bot_replies
from deepseek import *



reply_for_5 = (
    'Доброго времени суток! Благодарим Вас за высокую оценку, '
    'нам очень приятно, что Вы нашли время оставить отзыв и '
    'поделиться своим впечатлением! Спасибо за выбор нашего '
    'магазина V.O.G.A !  Добавляйте нас в избранные, а мы '
    'будем стараться радовать Вас качественной и стильной продукцией. '
    'Приятных покупок и хорошего настроения :)'
)

reply_for_4 = (
    'Добрый день! Благодарим за Ваш отзыв и за заказ товара нашего '
    'бренда! Нам очень важно Ваше мнение о нашем продукте. Мы рады, '
    'что Вам понравилось! Так же Вы можете перейти к полному каталогу '
    'нашего магазина, нажав на логотип бренда. Добавляйте нас в '
    'любимые, нажмите на сердечко! Желаем Вам хорошего дня и удачных '
    'покупок! С любовью, V.O.G.A ! ♡'
)

reply_for_3 = (
    'Здравствуйте! Нам очень жаль, что вам не подошло. Ваш отзыв '
    'мотивирует нас прилагать как можно больше усилий. Надеемся, '
    'со следующим заказом, ваше мнение изменится. Скоро у нас '
    'планируются новинки, поэтому добавляйте бренд в избранное и '
    'давайте попробуем еще раз) С уважением, команда V.O.G.A!'
)


# ====================/ ИЩЕМ И ПЕРЕДАЕМ ОТЗЫВЫ ГДЕ НЕ ТОЛЬКО ОЦЕНКА /==================== #
async def get_wb_reviews():
    bot_replies.clear()
    url = "https://feedbacks-api.wildberries.ru/api/v1/feedbacks"
    headers = {
        "Authorization": f"Bearer {WB_API_KEY}"
    }
    params = {
        "isAnswered": False,
        "take": 20,
        "skip": 0
    }

    response = requests.get(url, headers=headers, params=params)
    feedbacks_list = []
    answered_ids = []
    answers_list_for_playwright = []

    if response.status_code == 200:
        data = response.json()
        feedbacks = data.get("data", {}).get("feedbacks", [])

        for feedback in feedbacks:
            answered_ids.append(feedback.get('id'))

            if int(feedback.get('productValuation')) >= 4:

                feedback_for_ai = (
                    f'Имя: {feedback.get('userName')}\n'
                    f'Оценка: {feedback.get('productValuation')}\n'
                    f'Комментарий: {feedback.get('text')}\n'
                    f'Плюсы: {feedback.get('pros')}\n'
                    f'Минусы: {feedback.get('cons')}\n'
                    f'Теги: {", ".join(feedback.get('bables')) if feedback.get('bables') else ""}',
                    )
                reply = generate_reply(feedback_for_ai)

                feedback_for_bot = {
                    "type": "real_feedback",
                    "warning": False,
                    "lastOrderShkId": feedback.get("lastOrderShkId"),
                    "username": feedback.get("userName"),
                    "text": feedback.get("text"),
                    "stars": feedback.get("productValuation"),
                    "pluses": feedback.get("pros"),
                    "minuses": feedback.get("cons"),
                    "bables": ", ".join(feedback.get("bables")) if feedback.get("bables") else "",
                    "reply": reply
                }
                feedbacks_list.append(feedback_for_bot)

                feedback_for_playwright = {
                    "lastOrderShkId": feedback.get("lastOrderShkId"),
                    "reply": reply
                }
                answers_list_for_playwright.append(feedback_for_playwright)

            else:
                feedback_for_ai = (
                    f'Имя: {feedback.get('userName')}\n'
                    f'Оценка: {feedback.get('productValuation')}\n'
                    f'Комментарий: {feedback.get('text')}\n'
                    f'Плюсы: {feedback.get('pros')}\n'
                    f'Минусы: {feedback.get('cons')}\n'
                    f'Теги: {", ".join(feedback.get('bables')) if feedback.get('bables') else ""}',
                )
                reply = generate_reply(feedback_for_ai)

                feedback_for_bot = {
                    "type": "real_feedback",
                    "warning": True,
                    "lastOrderShkId": feedback.get("lastOrderShkId"),
                    "username": feedback.get("userName"),
                    "text": feedback.get("text"),
                    "stars": feedback.get("productValuation"),
                    "pluses": feedback.get("pros"),
                    "minuses": feedback.get("cons"),
                    "bables": ", ".join(feedback.get("bables")) if feedback.get("bables") else "",
                    "reply": reply
                }
                feedbacks_list.append(feedback_for_bot)

        if answers_list_for_playwright:
            print('Передаю данные ответов в playwright')
            await playwright_answer(answers_list_for_playwright)

        only_stars_feedbacks_list = await only_stars_answer(answered_ids)
        feedbacks_list.extend(only_stars_feedbacks_list)

        return feedbacks_list

    else:
        print("Ошибка:", response.status_code, response.text)
        return None


# ====================/ ИЩЕМ И ПЕРЕДАЕМ ОТЗЫВЫ ГДЕ ТОЛЬКО ОЦЕНКА /==================== #
async def only_stars_answer(answered_ids):
    url = "https://feedbacks-api.wildberries.ru/api/v1/feedbacks"
    headers = {
        "Authorization": f"Bearer {WB_API_KEY}"
    }
    params = {
        "isAnswered": True,
        "take": 20,
        "skip": 0
    }

    response = requests.get(url, headers=headers, params=params)
    feedbacks_list = []
    answers_list_for_playwright = []
    if response.status_code == 200:
        data = response.json()
        feedbacks = data.get("data", {}).get("feedbacks", [])
        for feedback in feedbacks:
            if feedback.get('id') not in answered_ids:
                if feedback.get('answer') is None:
                    if int(feedback.get('productValuation')) >= 4:
                        reply = reply_for_5 if int(feedback.get('productValuation')) == 5 else reply_for_4
                        feedback_for_bot = {
                            'type': 'only_stars',
                            "warning": False,
                            "lastOrderShkId": feedback.get("lastOrderShkId"),
                            'reply': reply,
                            'username': feedback.get('userName'),
                            'stars': feedback.get('productValuation'),

                        }
                        feedbacks_list.append(feedback_for_bot)

                        feedback_for_playwright = {
                            'lastOrderShkId': feedback.get('lastOrderShkId'),
                            'reply': reply,
                        }
                        answers_list_for_playwright.append(feedback_for_playwright)

                    else:
                        reply = reply_for_3
                        feedback_for_bot = {
                            'type': 'only_stars',
                            "warning": False,
                            "lastOrderShkId": feedback.get("lastOrderShkId"),
                            'reply': reply,
                            'username': feedback.get('userName'),
                            'stars': feedback.get('productValuation'),

                        }
                        feedbacks_list.append(feedback_for_bot)

                        feedback_for_playwright = {
                            'lastOrderShkId': feedback.get('lastOrderShkId'),
                            'reply': reply,
                        }
                        answers_list_for_playwright.append(feedback_for_playwright)

        if answers_list_for_playwright:
            print('Передаю данные ответов в playwright')
            await playwright_only_stars_answer(answers_list_for_playwright)

        return feedbacks_list
    else:
        print("Ошибка:", response.status_code, response.text)
        return None
