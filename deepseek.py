import requests
from config import DEEPSEEK_API_KEY, API_URL

def generate_reply(review_text):
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }

    data = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": (
                    "Всегда в начале ответа первым пиши имя написавшего отзыв. "
                    "Ты — вежливый представитель бренда V.O.G.A. на Wildberries. "
                    "Отвечай на отзывы покупателей доброжелательно, избегай признания в браке. "
                    "Обращай внимания на параметры, такие как оценка, текст отзыва, плюсы и минусы, теги "
                    "Всегда заканчивай ответ фразой: 'С уважением, команда V.O.G.A!'"
                )
            },
            {
                "role": "user",
                "content": f"Отзыв: {review_text}"
            }
        ],
        "temperature": 0.7
    }

    try:
        response = requests.post(API_URL, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        return(response.json()['choices'][0]['message']['content'])
    except Exception as e:
        print(f"Ошибка при генерации ответа: {e}")
