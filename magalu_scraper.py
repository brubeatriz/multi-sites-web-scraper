# -*- coding: utf-8 -*-
import os
import time
import random
from datetime import datetime
from urllib.parse import quote_plus
import pandas as pd
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from rapidfuzz import fuzz

HEADLESS_MODE = False 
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
            return {"modelo": "ERRO CRÍTICO", "precovista": "", "precoparcelado": "", "url": ""}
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
            product_links = [card.get_attribute('href') for card in cards]
            for link in product_links:
                self.driver.get(link)
                time.sleep(1.5)
                try:
                    seller = self.driver.find_element(By.XPATH, "//*[contains(text(),'Vendido e entregue por')]").text
                    if "Magalu" not in seller:
                        continue
                except Exception:
                    continue
                try:
                    title = self.driver.find_element(By.CSS_SELECTOR, '[data-testid="heading-product-title"]').text
                except Exception:
                    title = ""
                try:
                    price_vista = self.driver.find_element(By.CSS_SELECTOR, '[data-testid="price-value"]').text
                except Exception:
                    price_vista = ""
                try:
                    parcels = self.driver.find_element(By.XPATH, "//*[contains(text(),'em até')]").text
                    price_parcelado = parcels
                except Exception:
                    price_parcelado = ""
                return {"modelo": title, "precovista": price_vista, "precoparcelado": price_parcelado, "url": link}
            return {"modelo": "NÃO ENCONTRADO OU NÃO MAGALU", "precovista": "", "precoparcelado": "", "url": ""}
        except Exception:
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}

class AmericanasScraper(SiteScraperBase):
    def __init__(self, headless: bool = HEADLESS_MODE):
        super().__init__("americanas", headless)

    def search_and_extract(self, product_name: str):
        url = f"https://www.americanas.com.br/busca/{product_name.replace(' ', '-')}"
        self.driver.get(url)
        time.sleep(2)
        if "ops! nenhum resultado encontrado" in self.driver.get_page_source().lower():
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}
        try:
            self.driver.wait_for_element_visible('div[class*="product-grid"] > div', timeout=20)
            cards = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="product-grid"] > div')
            product_links = []
            for card in cards:
                try:
                    link_el = card.find_element(By.CSS_SELECTOR, 'a')
                    product_links.append(link_el.get_attribute('href'))
                except Exception:
                    continue
            for link in product_links:
                self.driver.get(link)
                time.sleep(1.5)
                try:
                    seller = self.driver.find_element(By.XPATH, "//*[contains(text(),'Vendido e entregue por')]").text
                    if "Americanas" not in seller:
                        continue
                except Exception:
                    continue
                try:
                    title = self.driver.find_element(By.CSS_SELECTOR, 'h1').text
                except Exception:
                    title = ""
                try:
                    price_vista = self.driver.find_element(By.CSS_SELECTOR, '[class*="price__SalesPrice"] span').text
                except Exception:
                    price_vista = ""
                try:
                    parc = self.driver.find_element(By.XPATH, "//*[contains(text(),'em até') or contains(text(),'sem juros')]").text
                    price_parcelado = parc
                except Exception:
                    price_parcelado = ""
                return {"modelo": title, "precovista": price_vista, "precoparcelado": price_parcelado, "url": link}
            return {"modelo": "NÃO ENCONTRADO OU NÃO AMERICANAS", "precovista": "", "precoparcelado": "", "url": ""}
        except Exception:
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}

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
            product_links = []
            for card in results[:5]:
                try:
                    link = card.find_element(By.CSS_SELECTOR, "h2 a").get_attribute("href")
                    product_links.append(link)
                except Exception:
                    continue
            for link in product_links:
                self.driver.get(link)
                time.sleep(1.5)
                try:
                    seller = self.driver.find_element(By.ID, "sellerProfileTriggerId").text
                    if "Amazon.com.br" not in seller:
                        continue
                except Exception:
                    try:
                        sold_by = self.driver.find_element(By.ID, "merchant-info").text
                        if "vendido e entregue por Amazon.com.br" not in sold_by:
                            continue
                    except Exception:
                        continue
                try:
                    title = self.driver.find_element(By.ID, 'productTitle').text
                except Exception:
                    title = ""
                try:
                    price_vista = self.driver.find_element(By.CSS_SELECTOR, ".a-price .a-offscreen").text
                except Exception:
                    price_vista = ""
                try:
                    price_parcelado = self.driver.find_element(By.XPATH, "//*[contains(text(),'parcela') or contains(text(),'em até') or contains(text(),'sem juros')]").text
                except Exception:
                    price_parcelado = ""
                return {"modelo": title, "precovista": price_vista, "precoparcelado": price_parcelado, "url": link}
            return {"modelo": "NÃO ENCONTRADO OU NÃO AMAZON", "precovista": "", "precoparcelado": "", "url": ""}
        except Exception:
            return {"modelo": "NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}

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
                emoji = "✅" if status not in ["NÃO ENCONTRADO", "NÃO ENCONTRADO (SEM MATCH)", "ERRO CRÍTICO", "NÃO ENCONTRADO OU NÃO MAGALU", "NÃO ENCONTRADO OU NÃO AMERICANAS", "NÃO ENCONTRADO OU NÃO AMAZON"] else "❌"
                print(f"   {sitename.upper():<12}: {prod[:20]:<20}... → {emoji} {status[:60]}...")
                row[f"{sitename}_modelo"] = data["modelo"]
                row[f"{sitename}_precovista"] = data["precovista"]
                row[f"{sitename}_precoparcelado"] = data["precoparcelado"]
                row[f"{sitename}_url"] = data["url"]
            self.results.append(row)

    def save(self):
        if not self.results:
            return
        filename = f"resultado_magalu_amer_amazon_{datetime.now().strftime('%Y%m%d-%H%M')}.xlsx"
        df = pd.DataFrame(self.results)
        cols_order = ["produto_buscado"]
        for site in ["magalu", "americanas", "amazon"]:
            cols_order.extend([f"{site}_modelo", f"{site}_precovista", f"{site}_precoparcelado", f"{site}_url"])
        df = df.reindex(columns=[c for c in cols_order if c in df.columns])
        df.to_excel(filename, index=False)
        print(f"\n💾 Arquivo salvo: {filename}")

    def run(self, filepath: str, max_products: int = None):
        try:
            if filepath.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(filepath)
            else:
                try:
                    df = pd.read_csv(filepath, encoding='utf-8-sig', sep=None, engine='python')
                except Exception:
                    try:
                        df = pd.read_csv(filepath, encoding='utf-8-sig', sep=';', engine='python')
                    except:
                        df = pd.read_csv(filepath, encoding='utf-8-sig', sep=',', engine='python')
            col_name = next((c for c in df.columns if "prod" in c.lower()), df.columns[0])
            products = [str(p).strip() for p in df[col_name].dropna() if str(p).strip()]
            if max_products:
                products = products[:max_products]
            self.scrape(products)
            self.save()
        except Exception as e:
            print(f"Erro ao ler arquivo '{filepath}': {e}")
            print("Sugestão: verifique se o arquivo está salvo como XLSX ou se todas as linhas do CSV têm o mesmo número de colunas.")

if __name__ == "__main__":
    filepath = input("Digite o caminho completo para o arquivo de produtos (xlsx/csv): ").strip().strip('"')
    print("\n---\n1. Rodar lista completa\n2. Teste rápido (3 produtos)")
    option = input("Escolha uma opção: ").strip()
    max_products = None
    if option == '2':
        max_products = 3
    scraper = MultiSiteScraper()
    scraper.run(filepath, max_products=max_products)
