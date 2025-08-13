import json
from datetime import datetime as dt
from config import PRICE_DATA


# ====================/ РАБОТА С ФАЙЛАМИ /==================== #
def load_data(file_name):
    if not file_name.exists():
        if 'allowed_ids' in file_name.name:
            return []
        return {}
    with open(file_name, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(file_name, new_data):
    with open(file_name, "w", encoding="utf-8") as f:
        json.dump(new_data, f, ensure_ascii=False, indent=2)


# ====================/ СОХРАНЯЕМ ЦЕНУ ПО ВРЕМЕНИ /==================== #
def save_price(article, price):
    price_data = load_data(PRICE_DATA)
    timestamp = dt.now().strftime("%Y-%m-%d %H:%M")
    if article not in price_data:
        price_data[article] = {}

    price_data[article][timestamp] = price

    save_data(PRICE_DATA, price_data)


# ====================/ ПОЛУЧАЕМ INT ЦЕНУ ИЗ STR /==================== #
def get_int_price(price):
    return int(price.replace("₽", "").replace("\u00A0", "").replace(" ", ""))


# ====================/ ПРЕОБРАЗУЕМ ЦЕНУ В ЧИСЛО ДЛЯ ПАРСИНГА /==================== #
def parse_price(price):
    if isinstance(price, int):
        return price
    if isinstance(price, str):
        return get_int_price(price)
    return 0


# ====================/ СОРТИРУЕМ АРТИКУЛЫ ПО ЦЕНЕ /==================== #
def sort_articles_by_price(articles):
    return sorted(
                articles.items(),
                key=lambda item: parse_price(item[1].get('final_price')),
                reverse=True
            )


# ====================/ ОТПРАВЛЯЕМ ВСЕМ КТО В ALLOWED_IDS /==================== #
async def send_to_allowed(bot, text, ALLOWED_IDS, reply_markup=None):
    allowed_ids = load_data(ALLOWED_IDS)
    for chat_id in allowed_ids:
        try:
            await bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode='Markdown',
                disable_web_page_preview=True,
                reply_markup=reply_markup
            )
        except Exception as e:
            print(f"❌ Не удалось отправить сообщение в чат {chat_id}: {e}")