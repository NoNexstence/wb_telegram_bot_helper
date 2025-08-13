from pathlib import Path
import asyncio


BOT_TOKEN = 'твой_BOT_TOKEN'

DEEPSEEK_API_KEY = "твой_DEEPSEEK_API_KEY"

API_URL = "https://api.deepseek.com/v1/chat/completions"

WB_API_KEY = "твой_WB_API_KEY"

LOGIN_PHONE = "твой_телефон_от_лк_wb"  # номер телефона для лк wb (без +7 без пробелов (пример: 9998887766))
password = 'придумай_пароль'           # пароль для входа в бот (нужен 1 раз для старта, придумайте посложнее)

STATE_PATH = Path("files/state.json")         # файл состояния (куки)
ARTICLES_FILE = Path("files/data_dict.json")  # добавленные артикулов (по категориям)
MY_ARTICLES = Path("files/my_articles.json")  # мои артикулы
ALLOWED_IDS = Path("files/allowed_ids.json")  # разрешенные ids
LAST_DATA = Path("files/last_data.json")      # данные предыдущего автопарсинга
PRICE_DATA = Path("files/price_data.json")    # история цен

auto_parsing_event = asyncio.Event()  # флаг автопарсинга (вкл/выкл)
auto_answers_event = asyncio.Event()  # флаг старта автоответов (вкл/выкл)
auto_parsing_timeout = 30             # таймаут автопарсинга (мин)
auto_answers_timeout = 30             # таймаут автоответов (мин)

code_event = asyncio.Event()  # флаг, что пользователем был введен код из СМС, и его можно использовать
code_value = None             # сам код из СМС, который введет пользователь


bot_replies = {}  # словарь для хранения ответов бота
                  # ключ — штрихкод товара
                  # значение — текст ответа
                  # используется, когда отзыв 3 звезды и ниже, но нужно подтверждение:
                  #   - хранит подтвержденный текст AI
                  #   - или свой написанный отзыв
                  # словарь сбрасывается при следующем автоответе

