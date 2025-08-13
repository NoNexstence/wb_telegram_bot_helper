from playwright.async_api import async_playwright
from config import ARTICLES_FILE
from utils import load_data

async def parsing(current_category='all', current_article='all'):
    my_articles_data = load_data(ARTICLES_FILE)
    parsing_data = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                                                        "Chrome/114.0.0.0 Safari/537.36"))
        page = await context.new_page()

        # ====================/ ЗАПАРСИТЬ ВСЕ /==================== #
        if current_category == 'all':
            for category in my_articles_data.keys():
                parsing_data[category] = {}
                for article in my_articles_data.get(category, []):
                    parsing_data[category][article] = {}
                    for attempt in range(3):
                        try:
                            await page.goto(f"https://www.wildberries.ru/catalog/{article}/detail.aspx",
                                            wait_until="domcontentloaded")
                            await page.mouse.click(1, 1)

                            await page.wait_for_selector("ins.price-block__final-price", timeout=30000)
                            final_price = await page.locator("ins.price-block__final-price").first.inner_text()
                            await page.wait_for_selector("h1.product-page__title", timeout=30000)
                            title = await page.locator("h1.product-page__title").first.inner_text()
                            await page.wait_for_selector("span.product-review__rating", timeout=3000)
                            rating = await page.locator("span.product-review__rating").first.inner_text()
                            await page.wait_for_selector("span.seller-info__name", timeout=30000)
                            seller = await page.locator("span.seller-info__name").first.inner_text()
                            link = page.url

                            parsing_data[category][article]['title'] = title
                            parsing_data[category][article]['final_price'] = final_price
                            parsing_data[category][article]['rating'] = rating
                            parsing_data[category][article]['seller'] = seller
                            parsing_data[category][article]['link'] = link

                            print(f"{title} - рейтинг: {rating} - Цена: {final_price}")
                            print(f'Продавец: {seller}')
                            print(link)
                            break
                        except Exception as e:
                            print(f"❌ Ошибка на попытке {attempt + 1}: {e}")
                            if attempt < 2:  # только если это не последняя попытка
                                print("Перезагружаю страницу...")
                                await page.goto(f"https://www.wildberries.ru/catalog/{article}/detail.aspx",
                                                wait_until="domcontentloaded")
                            else:
                                print("❌ Все попытки неудачны")

            await browser.close()

        # ====================/ ЗАПАРСИТЬ КАТЕГОРИЮ /==================== #
        elif current_category != 'all' and current_article == 'all':
            parsing_data[current_category] = {}
            for article in my_articles_data.get(current_category, []):
                parsing_data[current_category][article] = {}
                for attempt in range(3):
                    try:
                        await page.goto(f"https://www.wildberries.ru/catalog/{article}/detail.aspx",
                                            wait_until="domcontentloaded")
                        await page.mouse.click(1, 1)

                        await page.wait_for_selector("ins.price-block__final-price", timeout=30000)
                        final_price = await page.locator("ins.price-block__final-price").first.inner_text()
                        await page.wait_for_selector("h1.product-page__title", timeout=10000)
                        title = await page.locator("h1.product-page__title").first.inner_text()
                        await page.wait_for_selector("span.product-review__rating", timeout=10000)
                        rating = await page.locator("span.product-review__rating").first.inner_text()
                        await page.wait_for_selector("span.seller-info__name", timeout=10000)
                        seller = await page.locator("span.seller-info__name").first.inner_text()

                        link = page.url

                        parsing_data[current_category][article]['title'] = title
                        parsing_data[current_category][article]['final_price'] = final_price
                        parsing_data[current_category][article]['rating'] = rating
                        parsing_data[current_category][article]['seller'] = seller
                        parsing_data[current_category][article]['link'] = link

                        print(f"{title} - рейтинг: {rating} - Цена: {final_price}")
                        print(f'Продавец: {seller}')
                        print(link)

                        break
                    except Exception as e:
                        print(f"❌ Ошибка на попытке {attempt + 1}: {e}")
                        if attempt < 2:  # только если это не последняя попытка
                            print("Перезагружаю страницу...")
                            await page.reload(wait_until="domcontentloaded")
                        else:
                            print("❌ Все попытки неудачны")
            await browser.close()

        # ====================/ ЗАПАРСИТЬ АРТИКУЛ /==================== #
        elif current_category != 'all' and current_article != 'all':
            parsing_data[current_category] = {}
            parsing_data[current_category][current_article] = {}

            try:
                await page.goto(f"https://www.wildberries.ru/catalog/{current_article}/detail.aspx",
                                        wait_until="domcontentloaded")
                await page.mouse.click(1, 1)

                await page.wait_for_selector("ins.price-block__final-price", timeout=30000)
                final_price = await page.locator("ins.price-block__final-price").first.inner_text()
                await page.wait_for_selector("h1.product-page__title", timeout=10000)
                title = await page.locator("h1.product-page__title").first.inner_text()
                await page.wait_for_selector("span.product-review__rating", timeout=10000)
                rating = await page.locator("span.product-review__rating").first.inner_text()
                await page.wait_for_selector("span.seller-info__name", timeout=10000)
                seller = await page.locator("span.seller-info__name").first.inner_text()

                link = page.url

                print(f"{title} - рейтинг: {rating} - Цена: {final_price}")
                print(f'Продавец: {seller}')
                print(link)

                parsing_data[current_category][current_article]['title'] = title
                parsing_data[current_category][current_article]['final_price'] = final_price
                parsing_data[current_category][current_article]['rating'] = rating
                parsing_data[current_category][current_article]['seller'] = seller
                parsing_data[current_category][current_article]['link'] = link

            except Exception as e:
                print("Ошибка:", e)
            finally:
                await browser.close()
        return parsing_data
