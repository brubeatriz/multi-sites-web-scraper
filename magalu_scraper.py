import os
import time
import random
from datetime import datetime
from urllib.parse import quote_plus
import pandas as pd
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from rapidfuzz import fuzz
from concurrent.futures import ThreadPoolExecutor, as_completed

HEADLESS_MODE = False 
MAX_WORKERS_DEFAULT = 1
FUZZY_THRESHOLD = 75  

class SiteScraperBase:
    def __init__(self, sitename: str, headless: bool = HEADLESS_MODE):
        self.sitename = sitename
        self.headless = headless
        self.driver = None

    def get_driver(self):
        return Driver(
            uc=True,
            headless2=self.headless,
            agent=random.choice([
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ]),
            page_load_strategy="eager",
            block_images=True
        )

    def process_product(self, product_name: str):
        try:
            self.driver = self.get_driver()
            self.driver.set_page_load_timeout(60)
            return self.search_and_extract(product_name)
        except Exception:
            return {"modelo": "ERRO CRÍTICO", "precovista": "", "url": ""}
        finally:
            if self.driver:
                self.driver.quit()

    def search_and_extract(self, product_name: str):
        raise NotImplementedError

class MagaluScraper(SiteScraperBase):
    def __init__(self, headless: bool = HEADLESS_MODE):
        super().__init__("magalu", headless)

    def search_and_extract(self, product_name: str):
        url = f"https://www.magazineluiza.com.br/busca/{product_name.replace(' ', '-')}/"
        self.driver.get(url)
        time.sleep(2)
        try:
            self.driver.wait_for_element_visible('[data-testid="product-list"]', timeout=20)
            cards = self.driver.find_elements(By.CSS_SELECTOR, 'a[data-testid="product-card-container"]')
            if cards:
                card = cards[0]
                title = card.find_element(By.CSS_SELECTOR, '[data-testid="product-title"]').text
                price = card.find_element(By.CSS_SELECTOR, '[data-testid="price-value"]').text
                link = card.get_attribute('href')
                return {"modelo": title, "precovista": price, "url": link}
            else:
                return {"modelo": "NÃO ENCONTRADO", "precovista": "", "url": ""}
        except Exception:
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "url": ""}

class AmericanasScraper(SiteScraperBase):
    def __init__(self, headless: bool = HEADLESS_MODE):
        super().__init__("americanas", headless)

    def search_and_extract(self, product_name: str):
        url = f"https://www.americanas.com.br/busca/{product_name.replace(' ', '-')}"
        self.driver.get(url)
        time.sleep(2)
        if "ops! nenhum resultado encontrado" in self.driver.get_page_source().lower():
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "url": ""}
        try:
            self.driver.wait_for_element_visible('div[class*="product-grid"] > div', timeout=20)
            cards = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="product-grid"] > div')
            if cards:
                card = cards[0]
                title = card.find_element(By.CSS_SELECTOR, 'h3').text
                price = card.find_element(By.CSS_SELECTOR, '[class*="price"]').text
                link = card.find_element(By.CSS_SELECTOR, 'a').get_attribute('href')
                return {"modelo": title, "precovista": price, "url": link}
            else:
                return {"modelo": "NÃO ENCONTRADO", "precovista": "", "url": ""}
        except Exception:
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "url": ""}

class AmazonScraper(SiteScraperBase):
    def __init__(self, headless: bool = HEADLESS_MODE):
        super().__init__("amazon", headless)

    def search_and_extract(self, product_name: str):
        url = f"https://www.amazon.com.br/s?k={quote_plus(product_name)}"
        self.driver.get(url)
        time.sleep(3)
        try:
            self.driver.wait_for_element_visible('div[data-component-type="s-search-result"]', timeout=25)
            results = self.driver.find_elements(By.CSS_SELECTOR, 'div[data-component-type="s-search-result"]')
            for card in results[:5]:
                try:
                    title = card.find_element(By.CSS_SELECTOR, "h2 a span").text

                    score = fuzz.ratio(product_name.lower(), title.lower())
                    if score >= FUZZY_THRESHOLD:
                        product_numbers = ''.join(filter(str.isdigit, product_name))
                        title_numbers = ''.join(filter(str.isdigit, title))
                        number_match = (product_numbers in title_numbers) or (title_numbers in product_numbers) or (not product_numbers and not title_numbers)

                        keywords = ["pro", "max", "airpods", "airpods 4", "airpods pro 3"]
                        product_keywords = [w for w in keywords if w in product_name.lower()]
                        title_keywords = [w for w in keywords if w in title.lower()]
                        keyword_match = all(k in title_keywords for k in product_keywords)

                        if not (number_match and keyword_match):
                            continue

                        link = card.find_element(By.CSS_SELECTOR, "h2 a").get_attribute("href")
                        try:
                            price = card.find_element(By.CSS_SELECTOR, ".a-price").text.replace("\n", ",")
                        except:
                            price = "N/D"
                        return {"modelo": title, "precovista": price, "url": link}
                except Exception:
                    continue
            return {"modelo": "NÃO ENCONTRADO (SEM MATCH)", "precovista": "", "url": ""}
        except Exception:
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "url": ""}

class MultiSiteScraper:
    def __init__(self):
        self.sites = {
            "magalu": MagaluScraper,
            "americanas": AmericanasScraper,
            "amazon": AmazonScraper
        }
        self.results = []

    def scrape(self, products: list):
        print("\n" + "="*70)
        print(f"🚀 SCRAPER MULTI-SITES (Magalu + Americanas + Amazon)")
        print(f"PRODUTOS: {len(products)}, THRESHOLD: {FUZZY_THRESHOLD}%")
        print("="*70 + "\n")

        for i, prod in enumerate(products, 1):
            print(f"📦 [{i}/{len(products)}] {prod}")
            row = {"produto_buscado": prod}
            for sitename, scraper_cls in self.sites.items():
                scraper = scraper_cls(headless=HEADLESS_MODE)
                data = scraper.process_product(prod)
                status = data["modelo"]
                emoji = "✅" if status not in ["NÃO ENCONTRADO", "NÃO ENCONTRADO (SEM MATCH)", "ERRO CRÍTICO"] else "❌"
                print(f"    {sitename.upper():<12}: {prod[:20]:<20}... → {emoji} {status[:60]}...")
                row[f"{sitename}_modelo"] = data["modelo"]
                row[f"{sitename}_precovista"] = data["precovista"]
                row[f"{sitename}_url"] = data["url"]
            self.results.append(row)

    def save(self):
        if not self.results:
            return
        filename = f"resultado_magalu_amer_amazon_{datetime.now().strftime('%Y%m%d-%H%M')}.xlsx"
        df = pd.DataFrame(self.results)
        cols_order = ["produto_buscado"]
        for site in ["magalu", "americanas", "amazon"]:
            cols_order.extend([f"{site}_modelo", f"{site}_precovista", f"{site}_url"])
        df = df.reindex(columns=[c for c in cols_order if c in df.columns])
        df.to_excel(filename, index=False)
        print(f"\n💾 Arquivo salvo: {filename}")

    def run(self, filepath: str, max_products: int = None):
        try:
            if filepath.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(filepath)
            else:
                df = pd.read_csv(filepath, encoding='utf-8-sig', sep=None, engine='python')
            col_name = next((c for c in df.columns if "prod" in c.lower()), df.columns[0])
            products = [str(p).strip() for p in df[col_name].dropna() if str(p).strip()]
            if max_products:
                products = products[:max_products]
            self.scrape(products)
            self.save()
        except Exception as e:
            print(f"Erro ao ler arquivo '{filepath}': {e}")

if __name__ == "__main__":
    filepath = input("Digite o caminho completo para o arquivo de produtos (xlsx/csv): ").strip().strip('"')
    print("\n---\n1. Rodar lista completa\n2. Teste rápido (3 produtos)")
    option = input("Escolha uma opção: ").strip()
    max_products = None
    if option == '2':
        max_products = 3
    scraper = MultiSiteScraper()
    scraper.run(filepath, max_products=max_products)
