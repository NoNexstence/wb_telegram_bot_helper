import asyncio
from playwright.async_api import async_playwright
from config import STATE_PATH, LOGIN_PHONE, code_event
import config


# ====================/ АВТОРИЗАЦИЯ /==================== #
async def login_and_wait_for_code():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        if STATE_PATH.exists():
            context = await browser.new_context(storage_state=STATE_PATH)
            print("✅ Загружено состояние из state.json")
        else:
            context = await browser.new_context(user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                                                        "Chrome/114.0.0.0 Safari/537.36"))
            print("⚠️ Файл состояния не найден")

        page = await context.new_page()
        url = "https://seller-auth.wildberries.ru/"

        await page.goto(url)
        await page.fill('[data-testid="phone-input"]', LOGIN_PHONE)
        await page.click('[data-testid="submit-phone-button"]')

        print("⌛ Жду код от пользователя...")
        await code_event.wait()

        print('Пытаюсь ввести код')
        print(f'код: {config.code_value}')
        await page.wait_for_selector('input[data-testid="sms-code-input"]')
        inputs = page.locator('input[data-testid="sms-code-input"]')
        for i, digit in enumerate(str(config.code_value)):
            await inputs.nth(i).type(digit, delay=1000)
        await asyncio.sleep(10)
        current_url = page.url
        if url not in current_url:
            print(f'url: {url}')
            print(f'current_url: {current_url}')
            print("Редиректа не было, пользователь не авторизован")
            await context.storage_state(path=STATE_PATH)
            print("✅ Код введён, состояние сохранено.")
            await browser.close()
            return True

        else:
            print("Был редирект, пользователь не авторизован")
            await browser.close()
            return False


# ====================/ ПРОВЕРКА АВТОРИЗАЦИИ /==================== #
async def login_with_state_check():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        if STATE_PATH.exists():
            context = await browser.new_context(storage_state=STATE_PATH)
            print("✅ Загружено состояние из state.json")
        else:
            context = await browser.new_context()
            print("⚠️ Файл состояния не найден")

        page = await context.new_page()
        url = "https://seller.wildberries.ru/"
        await page.goto(url)
        await asyncio.sleep(2)
        current_url = page.url

        try:
            if current_url in url:
                print(f'url: {url}')
                print(f'current_url: {current_url}')
                print("Редиректа не было, пользователь авторизован")
                return True
            else:
                print("Был редирект, пользователь не авторизован")
                await browser.close()
                return False
        except ValueError as e:
            print(f"ValueError: {e}")
            return False
        except TimeoutError as e:
            print(f"Timeout: {e}")
            return False
        except Exception as e:
            print(f"Непредвиденная ошибка: {e}")
            return False


# ====================/ ОТВЕТ НА ОТЗЫВЫ (ГДЕ НЕ ТОЛЬКО ЦЕНКА) /==================== #
async def playwright_answer(answers_list_for_playwright):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        if STATE_PATH.exists():
            context = await browser.new_context(storage_state=STATE_PATH)
            print("✅ Загружено состояние из state.json")
        else:
            context = await browser.new_context()
            print("⚠️ Файл состояния не найден")
            print("⚠️ Отмена ответов")
            return False

        page = await context.new_page()
        for answer in answers_list_for_playwright:
            try:
                await page.goto(f"https://seller.wildberries.ru/feedbacks/feedbacks-tab/not-answered",
                                wait_until="domcontentloaded")
                await asyncio.sleep(5)
                barcode = answer['lastOrderShkId']
                reply = answer['reply']
                print(f'barcode = {barcode}')
                print(f'reply = {reply}')
                locator = page.locator("span", has_text=str(barcode))
                await locator.wait_for()
                parent_block = locator.locator("xpath=ancestor::div[2]")
                await parent_block.click()
                await asyncio.sleep(2)

                textarea = page.locator('#answerText')
                await textarea.wait_for(state='visible')
                await textarea.fill(reply)
                await asyncio.sleep(2)

                publish_button = page.locator("span", has_text="Опубликовать")
                await publish_button.wait_for(state='visible')
                await publish_button.click()
                await asyncio.sleep(5)

            except Exception as e:
                print("Ошибка:", e)
            finally:
                pass
        await browser.close()


# ====================/ ОТВЕТ НА ОТЗЫВЫ (ГДЕ ТОЛЬКО ЦЕНКА) /==================== #
async def playwright_only_stars_answer(answers_list_for_playwright):
    print("Начинаю отвечать на отзывы")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        if STATE_PATH.exists():
            context = await browser.new_context(storage_state=STATE_PATH)
            print("✅ Загружено состояние из state.json")
        else:
            context = await browser.new_context()
            print("⚠️ Файл состояния не найден")
            print("⚠️ Отмена ответов")
            return False

        page = await context.new_page()
        for answer in answers_list_for_playwright:
            try:
                await page.goto(f"https://seller.wildberries.ru/feedbacks/feedbacks-tab/answered",
                                wait_until="domcontentloaded")
                await asyncio.sleep(3)
                refresh_button = page.locator('button:has(span:text("Обновить"))')
                if await refresh_button.is_visible():
                    await refresh_button.click()
                    await asyncio.sleep(1)
                    print('Пришлось обновить страницу')

                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(1)

                show_number = page.locator('input[name="pagination-select"]')
                show_number_parent = show_number.locator("xpath=ancestor::div[1]")
                await show_number_parent.wait_for()
                await show_number_parent.click()

                number = page.locator('button >> text=100')
                await number.wait_for()
                await number.click()
                await asyncio.sleep(2)


                barcode = answer['lastOrderShkId']
                reply = answer['reply']
                locator = page.locator("span", has_text=str(barcode))
                await locator.wait_for()
                parent_block = locator.locator("xpath=ancestor::div[2]")
                await parent_block.click()
                await asyncio.sleep(2)

                textarea = page.locator('#answerText')
                await textarea.wait_for(state='visible')
                await textarea.fill(reply)
                await asyncio.sleep(2)

                publish_button = page.locator("span", has_text="Опубликовать")
                await publish_button.wait_for(state='visible')
                await publish_button.click()
                await asyncio.sleep(5)

            except Exception as e:
                print("Ошибка:", e)
            finally:
                pass
        await browser.close()

