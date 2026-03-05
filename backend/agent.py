import asyncio
import random
from typing import Callable, Optional
from playwright.async_api import async_playwright, Page, Browser

VICTORY_URL = "https://www.victoryonline.co.il"


class VictoryAgent:
    def __init__(
        self,
        username: str,
        password: str,
        progress_callback: Optional[Callable] = None
    ):
        self.username = username
        self.password = password
        self.progress = progress_callback or (lambda msg: print(f"[Agent] {msg}"))

    async def _human_delay(self, min_ms=300, max_ms=900):
        """עיכוב אנושי למניעת חסימה"""
        await asyncio.sleep(random.uniform(min_ms, max_ms) / 1000)

    async def _login(self, page: Page):
        self.progress("מתחבר לאתר ויקטורי...")
        await page.goto(VICTORY_URL, wait_until="domcontentloaded")
        await self._human_delay(800, 1500)

        # לחיצה על כפתור התחברות
        try:
            login_btn = page.locator("button[class*='login'], a[href*='login'], [data-testid*='login']").first
            await login_btn.click()
            await self._human_delay()
        except Exception:
            await page.goto(f"{VICTORY_URL}/login", wait_until="domcontentloaded")
            await self._human_delay()

        # מילוי פרטים
        try:
            await page.fill("input[type='email'], input[name='email'], input[placeholder*='מייל'], input[placeholder*='אימייל']", self.username)
            await self._human_delay(200, 500)
            await page.fill("input[type='password']", self.password)
            await self._human_delay(200, 400)
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("networkidle", timeout=10000)
            self.progress("✅ התחברות הצליחה")
        except Exception as e:
            self.progress(f"⚠️ בעיה בהתחברות: {e}")

    async def _search_product(self, page: Page, item: dict) -> dict:
        """מחפש מוצר אחד ומנסה להוסיף לעגלה"""
        name = item.get("name", "")
        quantity = item.get("quantity", 1)
        self.progress(f"🔍 מחפש: {name}")

        try:
            # חיפוש
            search_input = page.locator(
                "input[type='search'], input[placeholder*='חיפוש'], input[placeholder*='חפש'], [data-testid*='search'] input"
            ).first
            await search_input.click()
            await search_input.fill("")
            await self._human_delay(100, 200)
            await search_input.type(name, delay=80)
            await self._human_delay(500, 800)
            await page.keyboard.press("Enter")
            await page.wait_for_load_state("domcontentloaded", timeout=8000)
            await self._human_delay(800, 1200)

            # בדיקה שיש תוצאות
            no_results = await page.locator("text=לא נמצאו תוצאות, text=אין תוצאות").count()
            if no_results > 0:
                self.progress(f"❌ לא נמצא: {name}")
                return {"name": name, "status": "not_found", "quantity": quantity}

            # בחירת מוצר ראשון
            product = page.locator(
                "[class*='product-card'], [class*='ProductCard'], [data-testid*='product']"
            ).first

            product_name = ""
            product_price = ""
            try:
                product_name = await product.locator("[class*='name'], [class*='title'], h3, h4").first.inner_text()
                product_price = await product.locator("[class*='price']").first.inner_text()
            except Exception:
                pass

            # הוספה לעגלה
            add_btn = product.locator(
                "button[class*='add'], button[class*='cart'], [data-testid*='add-to-cart'], button:has-text('הוסף'), button:has-text('+')"
            ).first
            await add_btn.click()
            await self._human_delay(400, 700)

            # עדכון כמות אם > 1
            if quantity > 1:
                for _ in range(quantity - 1):
                    await add_btn.click()
                    await self._human_delay(200, 400)

            self.progress(f"✅ נוסף לעגלה: {product_name or name} × {quantity}")
            return {
                "name": name,
                "found_name": product_name or name,
                "price": product_price,
                "status": "added",
                "quantity": quantity
            }

        except Exception as e:
            self.progress(f"⚠️ שגיאה ב-{name}: {str(e)[:60]}")
            return {"name": name, "status": "error", "error": str(e), "quantity": quantity}

    async def _get_cart_total(self, page: Page) -> str:
        """מנסה לקרוא את סכום העגלה"""
        try:
            total = await page.locator(
                "[class*='cart-total'], [class*='CartTotal'], [data-testid*='total']"
            ).first.inner_text()
            return total
        except Exception:
            return "לא זמין"

    async def _get_cart_url(self, page: Page) -> str:
        """מחזיר URL של דף העגלה"""
        try:
            cart_link = await page.locator("a[href*='cart'], a[href*='basket']").first.get_attribute("href")
            if cart_link:
                return cart_link if cart_link.startswith("http") else f"{VICTORY_URL}{cart_link}"
        except Exception:
            pass
        return f"{VICTORY_URL}/cart"

    async def shop(self, items: list) -> dict:
        """פונקציה ראשית – גולש לויקטורי ואוסף את כל המוצרים"""
        results = []

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-blink-features=AutomationControlled",
                ]
            )

            context = await browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
                locale="he-IL",
            )

            # מסתיר זיהוי Playwright
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
            """)

            page = await context.new_page()

            # התחברות
            await self._login(page)

            # חיפוש כל מוצר
            self.progress(f"🛒 מתחיל לאסוף {len(items)} פריטים...")
            for item in items:
                result = await self._search_product(page, item)
                results.append(result)
                await self._human_delay(500, 1000)

            # סיכום
            cart_url = await self._get_cart_url(page)
            cart_total = await self._get_cart_total(page)

            added = [r for r in results if r["status"] == "added"]
            not_found = [r for r in results if r["status"] == "not_found"]
            errors = [r for r in results if r["status"] == "error"]

            self.progress(f"🎉 הושלם! {len(added)}/{len(items)} מוצרים נאספו")

            await browser.close()

        return {
            "summary": {
                "total_items": len(items),
                "added": len(added),
                "not_found": len(not_found),
                "errors": len(errors),
                "cart_total": cart_total,
                "cart_url": cart_url,
            },
            "added": added,
            "not_found": not_found,
            "errors": errors,
        }
