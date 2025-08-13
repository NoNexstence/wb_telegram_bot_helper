import asyncio

from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup, Bot
from telegram.ext import (Application, ApplicationBuilder, CallbackQueryHandler, CommandHandler,
                          MessageHandler, filters, ConversationHandler, ContextTypes)

from config import *
from utils import load_data, save_data, sort_articles_by_price, send_to_allowed, get_int_price, save_price
from keyboards import *
from wb import get_wb_reviews
from wb_playwright import (login_with_state_check, login_and_wait_for_code,
                           playwright_answer, playwright_only_stars_answer)
from parser import parsing


(CREATE_CATEGORY, ENTER_ARTICLE, ENTER_CODE, ENTER_PASSWORD,
 ENTER_AUTO_PARSING_TIME, ENTER_AUTO_ANSWERS_TIME, WAITING_FOR_MY_REPLY) = range(7)



async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    allowed_ids = load_data(ALLOWED_IDS)

    if chat_id not in allowed_ids:
        await update.message.reply_text("🔐 Введите пароль для доступа:")
        return ENTER_PASSWORD
    else:
        await update.message.reply_text(
            "👋 **Привет!**\n"
            "Я помогу тебе с **Wildberries**.\n\n"
            "Вот что я умею:\n"
            "🛒 — *Парсить цены конкурентов*\n"
            "💬 — *Отвечать на отзывы*\n",
            parse_mode="Markdown"
        )
        await asyncio.sleep(1)

        keyboard = [["☰ Меню"]]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

        await update.message.reply_text(
            "Нажми кнопку ниже, чтобы открыть меню:",
            reply_markup=reply_markup
        )
    return ConversationHandler.END

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("state") == "in_conversation":
        return

    if update.message.text == "☰ Меню":
        await menu(update, context)


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message or update.callback_query.message
    menu_markup = get_menu_keyboard()
    await message.reply_text("Выберите действие:", reply_markup=menu_markup)


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # ====================/ МЕНЮ /==================== #
    if query.data == "menu":
        menu_markup = get_menu_keyboard()
        await query.message.edit_text("Выберите действие:", reply_markup=menu_markup)

    # ====================/ СПИСОК КАТЕГОРИЙ /==================== #
    elif query.data == "list_categories":
        articles_data = load_data(ARTICLES_FILE)

        reply_markup = get_category_list_menu(articles_data)
        await query.edit_message_text("Выберите категорию или создайте новую:", reply_markup=reply_markup)

    # ====================/ ВЫБРАННАЯ КАТЕГОРИЯ /==================== #
    elif query.data.startswith("category_"):
        current_category = query.data[len("category_"):]
        context.user_data["current_category"] = current_category

        articles_data = load_data(ARTICLES_FILE)
        my_articles_data = load_data(MY_ARTICLES)
        articles = articles_data.get(current_category, [])
        my_art = my_articles_data.get(current_category)
        if not articles:
            await query.edit_message_text(f"В категории «{current_category}» пока нет артикулов.")

        reply_markup = get_current_category_keyboard(articles, my_art, current_category)
        await query.edit_message_text(f"Выберите артикул из категории «{current_category}» или создайте новый:",
                                      reply_markup=reply_markup)

    # ====================/ ВЫБРАННЫЙ АРТИКУЛ /==================== #
    elif query.data.startswith("article_"):
        current_article = query.data[len("article_"):]
        context.user_data["current_article"] = current_article
        current_category = context.user_data["current_category"]
        my_articles_data = load_data(MY_ARTICLES)
        my_art = my_articles_data.get(current_category)

        reply_markup = get_current_article_keyboard(current_category, current_article, my_art)
        await query.edit_message_text(f"Артикул «{current_article}»:",
                                      reply_markup=reply_markup)

    # ====================/ УДАЛИТЬ КАТЕГОРИЮ (ЖДЕМ ПОДТВЕРЖДЕНИЯ) /==================== #
    elif query.data.startswith("del_category_"):
        current_category = query.data[len("del_category_"):]
        keyboard = [[InlineKeyboardButton("Удалить", callback_data=f"delete_category_{current_category}")],
                    [InlineKeyboardButton("Отмена", callback_data=f"category_{current_category}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Подтвердите удаление категории «{current_category}»:",
                                      reply_markup=reply_markup)

    # ====================/ УДАЛИТЬ АРТИКУЛ (ЖДЕМ ПОДТВЕРЖДЕНИЯ) /==================== #
    elif query.data.startswith("del_article_"):
        current_article = query.data[len("del_article_"):]
        keyboard = [[InlineKeyboardButton("Удалить", callback_data=f"delete_article_{current_article}")],
                    [InlineKeyboardButton("Отмена", callback_data=f"article_{current_article}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Подтвердите удаление артикула «{current_article}»:",
                                      reply_markup=reply_markup)

    # ====================/ УДАЛИТЬ КАТЕГОРИЮ /==================== #
    elif query.data.startswith("delete_category_"):
        current_category = query.data[len("delete_category_"):]
        articles_data = load_data(ARTICLES_FILE)
        my_articles_data = load_data(MY_ARTICLES)

        if current_category in articles_data.keys():
            articles_data.pop(current_category, None)
            save_data(ARTICLES_FILE, articles_data)

            if current_category in my_articles_data.keys():
                my_articles_data.pop(current_category, None)
                save_data(MY_ARTICLES, my_articles_data)

            reply_markup = get_category_list_menu(articles_data)
            await query.edit_message_text(f"🗑 Категория «{current_category}» была удалёна.\n\n"
                                          "Выберите категорию или создайте новую:", reply_markup=reply_markup)

        else:
            await query.answer("Ошибка: артикул или категория не найдены.", show_alert=False)

    # ====================/ УДАЛИТЬ АРТИКУЛ /==================== #
    elif query.data.startswith("delete_article_"):
        current_article = query.data[len("delete_article_"):]
        current_category = context.user_data.get("current_category")
        articles_data = load_data(ARTICLES_FILE)
        articles = articles_data.get(current_category, [])
        my_articles_data = load_data(MY_ARTICLES)
        my_art = my_articles_data.get(current_category)

        if current_category and current_article in articles_data.get(current_category, []):
            articles_data[current_category].remove(current_article)
            save_data(ARTICLES_FILE, articles_data)

            if not articles:
                await query.edit_message_text(f"В категории «{current_category}» пока нет артикулов.")

            reply_markup = get_current_category_keyboard(articles, my_art, current_category)
            await query.edit_message_text(f"🗑 Артикул «{current_article}» удалён из категории «{current_category}».\n\n"
                                          f"Выберите артикул из категории «{current_category}» или создайте новый:",
                                          reply_markup=reply_markup)
        else:
            await query.answer("Ошибка: артикул или категория не найдены.", show_alert=False)

    # ====================/ ДОБАВИТЬ КАТЕГОРИЮ /==================== #
    elif query.data == "add_category":
        await query.edit_message_text(f"Введите название категории:")
        return CREATE_CATEGORY

    # ====================/ ДОБАВИТЬ АРТИКУЛ /==================== #
    elif query.data.startswith("add_article_"):
        current_category = query.data[len("add_article_"):]
        context.user_data["current_category"] = current_category
        await query.edit_message_text(f"Введите артикул для категории «{current_category}»:")
        return ENTER_ARTICLE

    # ====================/ УКАЗАТЬ АРТИКУЛ СВОИМ ТОВАРОМ /==================== #
    elif query.data.startswith("my_article_"):
        current_article = query.data[len("my_article_"):]
        current_category = context.user_data.get("current_category")
        my_articles_data = load_data(MY_ARTICLES)
        my_articles_data[current_category] = current_article
        save_data(MY_ARTICLES, my_articles_data)

        articles_data = load_data(ARTICLES_FILE)
        articles = articles_data.get(current_category, [])
        my_articles_data = load_data(MY_ARTICLES)
        my_art = my_articles_data.get(current_category)

        if not articles:
            await query.edit_message_text(f"В категории «{current_category}» пока нет артикулов.")

        reply_markup = get_current_category_keyboard(articles, my_art, current_category)
        await query.edit_message_text(f"Артикул «{current_article}» сохранен как мой товар\n\n"
                                      f"Выберите артикул из категории «{current_category}» или создайте новый:",
                                      reply_markup=reply_markup)

    # ====================/ НАСТРОЙКИ /==================== #
    elif query.data == 'settings':

        menu_markup = get_settings_keyboard()
        await query.message.edit_text(f"Таймаут автопарсинга: {auto_parsing_timeout} минут\n"
                                      f"Таймаут автоответов: {auto_answers_timeout} минут"
                                      , reply_markup=menu_markup)

    # ====================/ ИЗМЕНИТЬ ТАЙМАУТ АВТОПАРСИНГА /==================== #
    elif query.data == 'edit_time_pars':
        await query.message.edit_text("⏱️ Введите длительность таймаута для автопарсинга (в минутах):")
        return ENTER_AUTO_PARSING_TIME

    # ====================/ ИЗМЕНИТЬ ТАЙМАУТ АВТООТВЕТОВ /==================== #
    elif query.data == 'edit_time_answ':
        await query.message.edit_text("⏱️ Введите длительность таймаута для автоответов (в минутах):")
        return ENTER_AUTO_ANSWERS_TIME

    # ====================/ ВКЛ/ВЫКЛ АВТОПАРСИНГ /==================== #
    elif query.data == 'start_auto_parsing':

        if auto_parsing_event.is_set():
            auto_parsing_event.clear()
            print("🔴 Парсинг остановлен")
        else:
            auto_parsing_event.set()
            print("🟢 Парсинг запущен")

        menu_markup = get_menu_keyboard()
        await query.message.edit_text("Выберите действие:", reply_markup=menu_markup)

    # ====================/ ВКЛ/ВЫКЛ АВТООТВЕТЫ /==================== #
    elif query.data == 'start_auto_answers':
        if auto_answers_event.is_set():
            auto_answers_event.clear()
            print("🔴 Автоответы остановлены")
        else:
            auto_answers_event.set()
            print("🟢 Автоответы запущены")

        menu_markup = get_menu_keyboard()
        await query.message.edit_text("Выберите действие:", reply_markup=menu_markup)

    # ====================/ ЗАПАРСИТЬ ВСЕ ТОВАРЫ /==================== #
    elif query.data == 'parsing':
        await query.message.reply_text('Загружаю актуальную информацию, ожидайте...')
        parsing_data = await asyncio.create_task(parsing())
        my_articles_data = load_data(MY_ARTICLES)
        for category, articles in parsing_data.items():
            sorted_articles = sort_articles_by_price(articles)
            text = f'🔍 Категория: {category}:\n\n'
            for article_id, params in sorted_articles:
                text += f"[{article_id}]({params.get('link')})  -  {params.get('final_price')}"
                if article_id == my_articles_data.get(category):
                    text += (" 🟢\n")
                else:
                    text += ("\n")
            await query.message.reply_text(text, parse_mode='Markdown', disable_web_page_preview=True)

    # ====================/ ЗАПАРСИТЬ КАТЕГОРИЮ /==================== #
    elif query.data.startswith('parsing_') and query.data.endswith("_all"):
        await query.message.reply_text('Загружаю актуальную информацию, ожидайте...')

        current_category = context.user_data.get("current_category")
        parsing_data = await asyncio.create_task(parsing(current_category))

        my_articles_data = load_data(MY_ARTICLES)
        for category, articles in parsing_data.items():
            sorted_articles = sort_articles_by_price(articles)
            for article_id, params in sorted_articles:
                text = ''
                text += (f"*Артикул:* [{article_id}]({params.get('link')})")
                if article_id == my_articles_data.get(category):
                    text += (" 🟢\n")
                else:
                    text += ("\n")
                text += (
                    f"*Название:* {params.get('title')}\n"
                    f"*Цена:* {params.get('final_price')}\n"
                    f"*Рейтинг:* ⭐ {params.get('rating')}\n"
                    f"*Продавец:* {params.get('seller')}\n\n"
                )
                await query.message.reply_text(text, parse_mode='Markdown', disable_web_page_preview=True)

    # ====================/ ЗАПАРСИТЬ АРТИКУЛ /==================== #
    elif query.data.startswith('parsing_'):
        await query.message.reply_text('Загружаю актуальную информацию, ожидайте...')
        current_category = context.user_data.get("current_category")
        current_article = context.user_data["current_article"]
        parsing_data = await asyncio.create_task(parsing(current_category, current_article))

        for category, articles in parsing_data.items():
            for article_id, params in articles.items():
                text = ''
                text += (
                    f"*Артикул:* [{article_id}]({params.get('link')})\n"
                    f"*Название:* {params.get('title')}\n"
                    f"*Цена:* {params.get('final_price')}\n"
                    f"*Рейтинг:* ⭐ {params.get('rating')}\n"
                    f"*Продавец:* {params.get('seller')}\n"
                    f"[🔗 Перейти к товару]({params.get('link')})\n\n"
                )
            await query.message.reply_text(text, parse_mode='Markdown')

    # ====================/ ОТВЕТИТЬ НА ОТЗЫВЫ ПРИНУДИТЕЛЬНО /==================== #
    elif query.data == 'check_reviews':
        await query.message.reply_text('Загружаю актуальную информацию, ожидайте...')
        feedbacks_for_bot = await get_wb_reviews()

        if feedbacks_for_bot:
            import config
            for feedback in feedbacks_for_bot:
                keyboard = None
                if feedback.get('type') == 'real_feedback':
                    if feedback.get('warning') is False:
                        text = (
                            f"👤 {feedback['username']}\n"
                            f"⭐️ Оценка: {feedback['stars']}/5\n"
                            f"💬 Отзыв: {feedback['text'] or '—'}\n"
                            f"➕ Плюсы: {feedback['pluses'] or '—'}\n"
                            f"➖ Минусы: {feedback['minuses'] or '—'}\n"
                            f"🔖 Теги: {feedback['bables'] or '—'}\n"
                            f"\nОтвет AI:\n\n{feedback['reply']}\n"
                        )
                    else:
                        text = (
                            f"⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️\n"
                            f"Необходимо лично ответить на отзыв\n\n"
                            f"👤 {feedback['username']}\n"
                            f"⭐️ Оценка: {feedback['stars']}/5\n"
                            f"💬 Отзыв: {feedback['text'] or '—'}\n"
                            f"➕ Плюсы: {feedback['pluses'] or '—'}\n"
                            f"➖ Минусы: {feedback['minuses'] or '—'}\n"
                            f"🔖 Теги: {feedback['bables'] or '—'}\n"
                            f"\nПредварительный ответ AI:\n\n{feedback['reply']}\n"
                        )
                        keyboard = InlineKeyboardMarkup([
                            [InlineKeyboardButton("Подтвердить отзыв",
                                                  callback_data=f"confirm_{feedback['lastOrderShkId']}")],
                            [InlineKeyboardButton("Написать свой вариант",
                                                  callback_data=f"my_variant_{feedback['lastOrderShkId']}")],
                        ])

                        print(f'lastOrderShkId: {feedback['lastOrderShkId']}')
                        print(f'reply: {feedback['reply']}')
                        config.bot_replies[str(feedback['lastOrderShkId'])] = feedback['reply']

                elif feedback.get('type') == 'only_stars':
                    if feedback.get('warning') is False:
                        stars = int(feedback.get('stars', 0))
                        text = (
                            f"👤 {feedback['username']}\n"
                            f"{'⭐️' * stars} ({stars}/5)\n"
                            f"\nУниверсальный ответ:\n\n{feedback['reply']}\n"
                        )
                await query.message.reply_text(text, reply_markup=keyboard)

        else:
            await query.message.reply_text('Неотвеченных отзывов нет')


    # ====================/ ПРОВЕРИТЬ АВТОРИЗОВАННОСТЬ /==================== #
    elif query.data == 'check_auth':
        await query.message.reply_text("Проверка на актуальность авторизации, ждите...")
        is_logged_in = await login_with_state_check()
        if is_logged_in:
            await query.message.reply_text("✅ Авторизация актуальна.")
        else:
            await query.message.reply_text("❌ Авторизация НЕ актуальна.")

        await asyncio.sleep(2)
        await menu(update, context)

    # ====================/ АВТОРИЗОВАТЬСЯ /==================== #
    elif query.data == 'login':
        is_logged_in = await login_with_state_check()
        if is_logged_in:
            await query.message.reply_text("✅ Авторизация актуальна.\n\n"
                                           "Вход не требуется")
            await asyncio.sleep(2)
            await menu(update, context)
        else:
            code_event.clear()  # Сбрасываем флаг, чтобы снова ждать
            asyncio.create_task(login_and_wait_for_code())
            await query.message.reply_text("Запросили код. Введите его сюда:")
            return ENTER_CODE

    # ====================/ ПОДТВЕРДИТЬ ОТЗЫВ БОТА /==================== #
    elif query.data.startswith('confirm_'):
        import config
        lastOrderShkId = query.data[len("confirm_"):]
        reply = config.bot_replies.get(lastOrderShkId)
        if reply is not None:
            answers_for_playwright = [{
                'lastOrderShkId': lastOrderShkId,
                'reply': reply
            }]

            asyncio.create_task(playwright_only_stars_answer(answers_for_playwright))
            await update.callback_query.message.reply_text("✅ Отзыв AI принят, начинаю отвечать")

    # ====================/ НАПИСАТЬ СВОЙ ОТВЕТ /==================== #
    elif query.data.startswith('my_variant_'):
        lastOrderShkId = query.data[len("my_variant_"):]
        context.user_data['lastOrderShkId'] = lastOrderShkId
        await query.message.reply_text(
            "Пожалуйста, введите ваш вариант ответа на отзыв."
        )
        return WAITING_FOR_MY_REPLY


# ====================/ ВВОД ТЕКСТА ДЛЯ СВОЕГО ОТВЕТА /==================== #
async def send_my_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = update.message.text
    lastOrderShkId = context.user_data.get('lastOrderShkId')

    if lastOrderShkId is None:
        await update.message.reply_text("❌ Что-то пошло не так, попробуйте заново.")
        return ConversationHandler.END

    if reply is None:
        await update.message.reply_text("❌ Отзыв не может быть пустым")
        return WAITING_FOR_MY_REPLY

    answers_for_playwright = [{
        'lastOrderShkId': lastOrderShkId,
        'reply': reply
    }]

    print(answers_for_playwright)
    asyncio.create_task(playwright_only_stars_answer(answers_for_playwright))
    await update.message.reply_text("✅ Отзыв AI принят, начинаю отвечать")

    return ConversationHandler.END


# ====================/ ВВОД ТАЙМАУТА АВТОПАРСИНГА /==================== #
async def enter_auto_parsing_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global auto_parsing_timeout
    user_input = update.message.text.strip()
    if not user_input.isdigit():
        await update.message.reply_text("❌ Таймаут должен содержать только цифры.\n"
                                        "Введите корректный таймаут:")
        return ENTER_AUTO_PARSING_TIME

    auto_parsing_timeout = user_input

    keyboard = []
    keyboard.append([InlineKeyboardButton("Указать таймаут автопарсинга", callback_data="edit_time_pars")])
    keyboard.append([InlineKeyboardButton("Указать таймаут автоответов", callback_data="edit_time_answ")])
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="menu")])

    menu_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(f"Таймаут автопарсинга: {auto_parsing_timeout} минут\n"
                                    f"Таймаут автоответов: {auto_answers_timeout} минут",
                                    reply_markup=menu_markup)

    return ConversationHandler.END


# ====================/ ВВОД ТАЙМАУТА АВТООТВЕТОВ /==================== #
async def enter_auto_answers_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global auto_answers_timeout
    user_input = update.message.text.strip()
    auto_answers_timeout = user_input
    if not user_input.isdigit():
        await update.message.reply_text("❌ Таймаут должен содержать только цифры.\n"
                                        "Введите корректный таймаут:")
        return ENTER_AUTO_ANSWERS_TIME

    keyboard = []
    keyboard.append([InlineKeyboardButton("Указать таймаут автопарсинга", callback_data="edit_time_pars")])
    keyboard.append([InlineKeyboardButton("Указать таймаут автоответов", callback_data="edit_time_answ")])
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="menu")])

    menu_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(f"Таймаут автопарсинга: {auto_parsing_timeout} минут\n"
                                    f"Таймаут автоответов: {auto_answers_timeout} минут",
                                    reply_markup=menu_markup)

    return ConversationHandler.END


# ====================/ ВВОД ПАРОЛЯ /==================== #
async def enter_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print('def enter_password')
    user_input = update.message.text.strip()

    if user_input != password:
        await update.message.reply_text("Введен неверный пароль")
        await update.message.reply_text("Попробуйте еще раз:")
        return ENTER_PASSWORD
    else:
        chat_id = update.effective_chat.id
        allowed_ids = load_data(ALLOWED_IDS)
        allowed_ids.append(chat_id)
        save_data(ALLOWED_IDS, allowed_ids)

        await update.message.reply_text("✅ Пароль принят. Добро пожаловать!")

        # продолжаем как в start
        await update.message.reply_text(
            "👋 **Привет!**\n"
            "Я помогу тебе с **Wildberries**.\n\n"
            "Вот что я умею:\n"
            "🛒 — *Парсить цены конкурентов*\n"
            "💬 — *Отвечать на отзывы*\n",
            parse_mode="Markdown"
        )

        keyboard = [["☰ Меню"]]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)
        await update.message.reply_text("Нажми кнопку ниже, чтобы открыть меню:", reply_markup=reply_markup)

        return ConversationHandler.END


# ====================/ ВВОД SMS-КОДА /==================== #
async def enter_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    import config
    user_input = update.message.text.strip()
    if not user_input.isdigit() or len(user_input) != 6:
        await update.message.reply_text("❗ Введите КОРРЕКТНЫЙ 6-значный код.")
        return ENTER_CODE

    config.code_value = user_input
    code_event.set()
    await update.message.reply_text("✅ Код принят, продолжаем вход.")
    await asyncio.sleep(2)
    await update.message.reply_text("✅ Проверьте актуальность входа.")

    await asyncio.sleep(1)
    await menu(update, context)

    return ConversationHandler.END


# ====================/ ВВОД НАЗВАНИЯ КАТЕГОРИИ /==================== #
async def handle_create_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    new_category = update.message.text.strip()
    articles_data = load_data(ARTICLES_FILE)
    if not new_category:
        await update.message.reply_text("❗ Название не может быть пустым. Введите снова:")
        return CREATE_CATEGORY

    if new_category in articles_data:
        await update.message.reply_text("❗ Такая категория уже есть. Введите другое название:")
        return CREATE_CATEGORY

    articles_data[new_category] = []
    save_data(ARTICLES_FILE, articles_data)
    context.user_data["current_category"] = new_category
    articles = articles_data.get(new_category, [])
    my_articles_data = load_data(MY_ARTICLES)
    my_art = my_articles_data.get(new_category)

    await update.message.reply_text(f"✅ Категория «{new_category}» создана.")

    reply_markup = get_current_category_keyboard(articles, my_art, new_category)
    await update.message.reply_text(
        f"Выберите артикул из категории «{new_category}» или создайте новый:",
        reply_markup=reply_markup
    )


    return ConversationHandler.END


# ====================/ ВВОД НАЗВАНИЯ АРТИКУЛА /==================== #
async def handle_create_article(update: Update, context: ContextTypes.DEFAULT_TYPE):
    current_article = update.message.text.strip()
    current_category = context.user_data.get("current_category")
    if not current_article.isdigit():
        await update.message.reply_text("❌ Артикул должен содержать только цифры.\n"
                                        "Введите корректный артикул:")
        return ENTER_ARTICLE
    if not current_category:
        await update.message.reply_text("❌ Ошибка. Категория не найдена.")
        return ConversationHandler.END

    articles_data = load_data(ARTICLES_FILE)
    articles_data[current_category].append(current_article)
    save_data(ARTICLES_FILE, articles_data)
    articles = articles_data.get(current_category, [])
    my_articles_data = load_data(MY_ARTICLES)
    my_art = my_articles_data.get(current_category)
    await update.message.reply_text(f"✅ Артикул «{current_article}» добавлен в «{current_category}».")

    if not articles:
        await update.message.reply_text(f"В категории «{current_category}» пока нет артикулов.")

    reply_markup = get_current_category_keyboard(articles, my_art, current_category)
    await update.message.reply_text(
        f"Обновлённый список артикулов в категории «{current_category}»:",
        reply_markup=reply_markup
    )

    return ConversationHandler.END


# ====================/ АВТОПАРСИНГ /==================== #
async def background_parsing(app: Application):
    bot: Bot = app.bot
    while True:
        await auto_parsing_event.wait()
        await asyncio.sleep(1)
        parsing_data = await parsing()
        last_data = load_data(LAST_DATA)
        my_articles_data = load_data(MY_ARTICLES)

        for category, articles in parsing_data.items():
            text = f'⚠️ Изменение цен в категории {category}:\n\n'
            has_changes = False
            sorted_articles = sort_articles_by_price(articles)

            for article_id, params in sorted_articles:
                new_final_price = params.get('final_price')
                old_final_price = last_data.get(category, {}).get(article_id, {}).get('final_price')
                article_has_changes = False


                if article_id not in last_data.get(category, {}):
                    save_price(article_id, get_int_price(new_final_price))
                    has_changes = True
                    text += (f"*Продавец:* {params.get('seller')}\n"
                             f"[{article_id}]({params.get('link')}) - новый артикул\n"
                             f"Текущая цена: {new_final_price} ₽\n\n")
                    continue

                if new_final_price is None:
                    new_final_price = old_final_price

                if new_final_price != old_final_price:
                    save_price(article_id, get_int_price(new_final_price))
                    has_changes = True
                    article_has_changes = True

                try:
                    new_final_price = get_int_price(new_final_price)
                    old_final_price = get_int_price(old_final_price)
                    price_difference = new_final_price - old_final_price
                    percentages = price_difference / old_final_price if old_final_price else 0

                    text += f"*Продавец:* {params.get('seller')}"
                    if article_id == my_articles_data.get(category):
                        text += " 🟢\n"
                    else:
                        text += "\n"
                    text += (f"[{article_id}]({params.get('link')})\n"
                             f"Текущая цена: {new_final_price} ₽")
                    if price_difference > 0 and article_has_changes:
                        text += f" 🔺 {abs(price_difference)} ₽ "
                        text += f"({round(abs(percentages) * 100)} %)\n\n"

                    elif price_difference < 0 and article_has_changes:
                        text += f" 🔻 {abs(price_difference)} ₽ "
                        text += f"({round(abs(percentages) * 100)} %)\n\n"
                    else:
                        text += '\n\n'

                except Exception as e:
                    print(f"Ошибка преобразования new_final_price для {article_id}: {e}")
                    text += f"*Продавец:* {params.get('seller')}\n[{article_id}]({params.get('link')})\n"
                    text += f"Текущая цена: {new_final_price} ₽ (не удалось вычислить изменение)\n\n"

            if has_changes:
                await send_to_allowed(bot, text, ALLOWED_IDS)

            else:
                print(f'Категория "{category}" - Без изменений')

        save_data(LAST_DATA, parsing_data)
        total_sleep = 0
        while total_sleep < 60 * int(auto_parsing_timeout):
            await asyncio.sleep(5)
            total_sleep += 5


# ====================/ АВТОТВЕТЫ /==================== #
async def background_answers(app: Application):
    import config
    bot: Bot = app.bot
    while True:
        await auto_answers_event.wait()
        await asyncio.sleep(1)
        feedbacks_for_bot = await get_wb_reviews()

        if feedbacks_for_bot != []:
            for feedback in feedbacks_for_bot:
                keyboard = None
                if feedback.get('type') == 'real_feedback':
                    if feedback.get('warning') is False:
                        text = (
                            f"👤 {feedback['username']}\n"
                            f"⭐️ Оценка: {feedback['stars']}/5\n"
                            f"💬 Отзыв: {feedback['text'] or '—'}\n"
                            f"➕ Плюсы: {feedback['pluses'] or '—'}\n"
                            f"➖ Минусы: {feedback['minuses'] or '—'}\n"
                            f"🔖 Теги: {feedback['bables'] or '—'}\n"
                            f"\nОтвет AI:\n\n{feedback['reply']}\n"
                        )
                    else:
                        text = (
                            f"⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️⚠️\n"
                            f"Необходимо лично ответить на отзыв\n\n"
                            f"👤 {feedback['username']}\n"
                            f"⭐️ Оценка: {feedback['stars']}/5\n"
                            f"💬 Отзыв: {feedback['text'] or '—'}\n"
                            f"➕ Плюсы: {feedback['pluses'] or '—'}\n"
                            f"➖ Минусы: {feedback['minuses'] or '—'}\n"
                            f"🔖 Теги: {feedback['bables'] or '—'}\n"
                            f"\nПредварительный ответ AI:\n\n{feedback['reply']}\n"
                        )
                        keyboard = InlineKeyboardMarkup([
                            [InlineKeyboardButton("Подтвердить отзыв", callback_data=f"confirm_{feedback['lastOrderShkId']}")],
                            [InlineKeyboardButton("Написать свой вариант", callback_data=f"my_variant_{feedback['lastOrderShkId']}")],
                        ])

                        print(f'lastOrderShkId: {feedback['lastOrderShkId']}')
                        print(f'reply: {feedback['reply']}')
                        config.bot_replies[str(feedback['lastOrderShkId'])] = feedback['reply']


                elif feedback.get('type') == 'only_stars':
                    if feedback.get('warning') is False:
                        stars = int(feedback.get('stars', 0))
                        text = (
                            f"👤 {feedback['username']}\n"
                            f"{'⭐️' * stars} ({stars}/5)\n"
                            f"\nУниверсальный ответ:\n\n{feedback['reply']}\n"
                        )

                await send_to_allowed(bot, text, ALLOWED_IDS, reply_markup=keyboard)

        total_sleep = 0
        while total_sleep < 60 * int(auto_answers_timeout):
            await asyncio.sleep(5)
            total_sleep += 5


# ====================/ ЗАПУСКАЕМ Ф-ЦИИ ПРИ СТАРТЕ БОТА /==================== #
async def on_startup(app):
    asyncio.create_task(background_parsing(app))
    asyncio.create_task(background_answers(app))


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(on_startup).read_timeout(20).write_timeout(20).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(callback_handler),
            CommandHandler('start', start),
        ],
        states={
            CREATE_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_create_category)],
            ENTER_ARTICLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_create_article)],
            ENTER_CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_code)],
            ENTER_PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_password)],
            ENTER_AUTO_PARSING_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_auto_parsing_time)],
            ENTER_AUTO_ANSWERS_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_auto_answers_time)],
            WAITING_FOR_MY_REPLY: [MessageHandler(filters.TEXT & ~filters.COMMAND, send_my_reply)],
        },
        fallbacks=[],
    )

    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("Бот запущен...")
    app.run_polling()


if __name__ == "__main__":
    main()

