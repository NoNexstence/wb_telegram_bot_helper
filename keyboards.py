from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from config import auto_parsing_event, auto_answers_event

def get_menu_keyboard():

    keyboard = []
    if auto_parsing_event.is_set():
        keyboard.append([InlineKeyboardButton("🟢 Автопарсинг запущен", callback_data="start_auto_parsing")])
    else:
        keyboard.append([InlineKeyboardButton("🔴 Автопарсинг остановлен", callback_data="start_auto_parsing")])

    if auto_answers_event.is_set():
        keyboard.append([InlineKeyboardButton("🟢 Автоответы запущены", callback_data="start_auto_answers")])
    else:
        keyboard.append([InlineKeyboardButton("🔴 Автоответы остановлены", callback_data="start_auto_answers")])

    keyboard.extend([
        [InlineKeyboardButton("📦 Список артикулов", callback_data="list_categories")],
        [InlineKeyboardButton("💰 Запарсить все товары", callback_data="parsing")],
        [InlineKeyboardButton("💬 Неотвеченные отзывы", callback_data="check_reviews")],
        [InlineKeyboardButton("✅ Проверка авторизации", callback_data="check_auth")],
        [InlineKeyboardButton("🔐 Авторизоваться", callback_data="login")],
        [InlineKeyboardButton("⚙️ Настройки", callback_data="settings")],
    ])

    return InlineKeyboardMarkup(keyboard)


def get_current_category_keyboard(articles, my_art, current_category):
    keyboard = []
    for article in articles:
        label = f"🟢 {article}" if str(article) == my_art else article
        keyboard.append([InlineKeyboardButton(label, callback_data=f"article_{article}")])
    keyboard.extend([
        [InlineKeyboardButton("📁 Добавить артикул", callback_data=f"add_article_{current_category}")],
        [InlineKeyboardButton("💰 Запарсить категорию", callback_data=f"parsing_{current_category}_all")],
        [InlineKeyboardButton("🗑 Удалить категорию", callback_data=f"del_category_{current_category}")],
        [InlineKeyboardButton("🔙 Назад", callback_data="list_categories")]
    ])

    return InlineKeyboardMarkup(keyboard)


def get_current_article_keyboard(current_category, current_article, my_art):
    keyboard = []
    keyboard.append(
        [InlineKeyboardButton("💰 Информация о товаре", callback_data=f"parsing_{current_category}_{current_article}")])
    if current_article != my_art:
        keyboard.append([InlineKeyboardButton("🔖 Отметить как мой", callback_data=f"my_article_{current_article}")])
    keyboard.extend([
        [InlineKeyboardButton("🗑 Удалить артикул", callback_data=f"del_article_{current_article}")],
        [InlineKeyboardButton("🔙 Назад", callback_data=f"category_{current_category}")]
    ])

    return InlineKeyboardMarkup(keyboard)


def get_category_list_menu(articles_data):
    keyboard = []

    if articles_data:
        keyboard.extend([InlineKeyboardButton(cat, callback_data=f"category_{cat}")] for cat in articles_data.keys())

    keyboard.extend([
        [InlineKeyboardButton("📁 Создать категорию", callback_data="add_category")],
        [InlineKeyboardButton("◀️ назад в меню", callback_data="menu")]
    ])

    return InlineKeyboardMarkup(keyboard)

def get_settings_keyboard():
    keyboard = [
        [InlineKeyboardButton("Указать таймаут автопарсинга", callback_data="edit_time_pars")],
        [InlineKeyboardButton("Указать таймаут автоответов", callback_data="edit_time_answ")],
        [InlineKeyboardButton("🔙 Назад", callback_data="menu")]
    ]

    return InlineKeyboardMarkup(keyboard)





















