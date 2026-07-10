import os
import time
import random
import re
from datetime import datetime
from urllib.parse import quote_plus
import pandas as pd
from seleniumbase import Driver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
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


    def wait_for_page_ready(self, timeout=30):
        """Espera a página estar completamente carregada"""
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            time.sleep(1)
        except Exception:
            pass


    ACCESSORY_KEYWORDS = [
        'capa', 'capinha', 'pelicula', 'película', 'case', 'suporte',
        'carregador', 'cabo', 'fone', 'adaptador', 'kit', 'skin', 'bolsa'
    ]

    def fuzzy_match(self, search_term: str, found_title: str) -> bool:
        """Verifica se o título encontrado é similar ao termo buscado"""
        if not found_title or not search_term:
            return False

        search_lower = search_term.lower()
        title_lower = found_title.lower()

        # Evita casar com acessórios (capinha, película etc.) quando a busca
        # não é por um acessório - antes isso passava porque partial_ratio
        # dava nota alta sempre que o termo buscado aparecia dentro do título
        title_has_accessory = any(kw in title_lower for kw in self.ACCESSORY_KEYWORDS)
        search_has_accessory = any(kw in search_lower for kw in self.ACCESSORY_KEYWORDS)
        if title_has_accessory and not search_has_accessory:
            return False

        # token_set_ratio compara o conjunto de palavras, então é mais rígido
        # que partial_ratio (que dava match só por o termo estar contido no título)
        ratio = fuzz.token_set_ratio(search_lower, title_lower)
        return ratio >= FUZZY_THRESHOLD


    def clean_installment_text(self, text):
        """Limpa texto de parcelamento sem cortar valores decimais"""
        if not text:
            return ""

        text = text.split('\n')[0].strip()
        match = re.search(r'\.\s+[A-Z]', text)
        if match:
            text = text[:match.start()].strip()

        if len(text) > 100:
            text = text[:100].strip()

        return text


    def extract_installment_price(self):
        """Extrai preço parcelado com validações robustas"""
        price_parcelado = ""

        try:
            parcel_selectors = [
                '[data-testid*="installment"]',
                '[data-testid*="price-installment"]',
                'p[data-testid*="installment"]',
                'div[data-testid*="installment"]',
                'span[data-testid*="installment"]',
                '[class*="installment"]',
                '[class*="parcel"]',
                '[class*="price-detail"]',
                'p[class*="price"]',
                'div[class*="price-info"]'
            ]

            for selector in parcel_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for el in elements:
                        text = el.text.strip()
                        if not text or len(text) > 150:
                            continue

                        keywords = ['em até', 'sem juros', 'ou ', 'x de r$', 'parcela']
                        if any(kw in text.lower() for kw in keywords):
                            exclude = ['devolução', 'grátis', 'entrega', 'dias corridos', 'frete', 'prazo']
                            if not any(excl in text.lower() for excl in exclude):
                                clean_text = self.clean_installment_text(text)
                                if ('r$' in clean_text.lower() or 'x' in clean_text.lower()) and len(clean_text) < 100:
                                    price_parcelado = clean_text
                                    return price_parcelado
                except:
                    continue

            if not price_parcelado:
                xpath_queries = [
                    "//p[contains(text(),'em até') or contains(text(),'sem juros') or contains(text(),'ou ')]",
                    "//span[contains(text(),'em até') or contains(text(),'sem juros')]",
                    "//*[contains(text(),'x de') and contains(text(),'R$')]"
                ]

                for xpath in xpath_queries:
                    try:
                        elements = self.driver.find_elements(By.XPATH, xpath)
                        for el in elements:
                            text = el.text.strip()
                            if not text or len(text) > 150:
                                continue

                            exclude = ['devolução', 'grátis', 'entrega', 'dias corridos', 'frete', 'prazo']
                            if not any(excl in text.lower() for excl in exclude):
                                clean_text = self.clean_installment_text(text)
                                if ('r$' in clean_text.lower() or 'x' in clean_text.lower()) and len(clean_text) < 100:
                                    price_parcelado = clean_text
                                    return price_parcelado
                    except:
                        continue

        except Exception:
            pass

        return price_parcelado


    def process_product(self, product_name: str):
        try:
            self.driver = self.get_driver()
            self.driver.set_page_load_timeout(60)
            return self.search_and_extract(product_name)
        except Exception as e:
            print(f"      ⚠️  ERRO CRÍTICO: {str(e)[:100]}")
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
        self.wait_for_page_ready()

        try:
            WebDriverWait(self.driver, 30).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="product-list"], ul[data-testid*="product"], div[data-testid*="product"]'))
            )
            time.sleep(2)

            cards = []
            selectors = [
                'a[data-testid="product-card-container"]',
                'a[href*="/p/"]',
                'li[data-testid*="product"] a'
            ]

            for selector in selectors:
                cards = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if cards:
                    break

            if not cards:
                return {"modelo": "NÃO ENCONTRADO (SEM CARDS)", "precovista": "", "precoparcelado": "", "url": ""}

            product_links = [card.get_attribute('href') for card in cards[:10] if card.get_attribute('href')]

            for link in product_links:
                self.driver.get(link)
                self.wait_for_page_ready()
                time.sleep(1.5)

                try:
                    seller_selectors = [
                        "//*[contains(text(),'Vendido e entregue por')]",
                        "//*[contains(text(),'Vendido por')]",
                        '[data-testid*="seller"]'
                    ]
                    seller = None
                    for sel in seller_selectors:
                        try:
                            seller = self.driver.find_element(By.XPATH, sel).text
                            break
                        except:
                            continue

                    # O site mostra "Vendido e entregue por Magazine Luiza",
                    # não "Magalu" - a checagem antiga nunca batia e descartava
                    # todo produto vendido pela própria loja
                    seller_lower = (seller or "").lower()
                    if not seller or not any(name in seller_lower for name in ["magazine luiza", "magalu"]):
                        continue
                except Exception:
                    continue

                try:
                    title_selectors = [
                        '[data-testid="heading-product-title"]',
                        'h1[data-testid*="title"]',
                        'h1'
                    ]
                    title = ""
                    for sel in title_selectors:
                        try:
                            title = self.driver.find_element(By.CSS_SELECTOR, sel).text
                            if title:
                                break
                        except:
                            continue

                    if not self.fuzzy_match(product_name, title):
                        continue

                except Exception:
                    title = ""

                try:
                    price_vista = self.driver.find_element(By.CSS_SELECTOR, '[data-testid="price-value"]').text
                except Exception:
                    try:
                        price_vista = self.driver.find_element(By.CSS_SELECTOR, '[data-testid*="price"]').text
                    except:
                        price_vista = ""

                price_parcelado = self.extract_installment_price()

                return {"modelo": title, "precovista": price_vista, "precoparcelado": price_parcelado, "url": link}

            return {"modelo": "NÃO ENCONTRADO (SEM MATCH)", "precovista": "", "precoparcelado": "", "url": ""}
        except Exception as e:
            return {"modelo": f"NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}


class AmericanasScraper(SiteScraperBase):
    def __init__(self, headless: bool = HEADLESS_MODE):
        super().__init__("americanas", headless)


    def search_and_extract(self, product_name: str):
        url = f"https://www.americanas.com.br/busca/{product_name.replace(' ', '-')}"
        self.driver.get(url)
        self.wait_for_page_ready()
        time.sleep(3)

        if "nenhum resultado encontrado" in self.driver.page_source.lower():
            return {"modelo": "NÃO ENCONTRADO (SEM RESULTADOS)", "precovista": "", "precoparcelado": "", "url": ""}

        try:
            wait = WebDriverWait(self.driver, 30)
            selectors_to_try = [
                (By.CSS_SELECTOR, 'div[class*="product-grid"]'),
                (By.CSS_SELECTOR, 'div[data-testid*="product"]'),
                (By.CSS_SELECTOR, 'a[href*="/produto/"]'),
                (By.CSS_SELECTOR, 'section[class*="grid"] a')
            ]

            grid_found = False
            for by, selector in selectors_to_try:
                try:
                    wait.until(EC.presence_of_element_located((by, selector)))
                    grid_found = True
                    break
                except:
                    continue

            if not grid_found:
                return {"modelo": "NÃO ENCONTRADO (TIMEOUT)", "precovista": "", "precoparcelado": "", "url": ""}

            time.sleep(2)

            product_links = []
            link_selectors = [
                'a[href*="/produto/"]',
                'div[class*="product"] a[href*="americanas.com.br"]',
                'article a[href*="/produto/"]'
            ]

            for selector in link_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    product_links = [el.get_attribute('href') for el in elements if el.get_attribute('href')]
                    if product_links:
                        break
                except:
                    continue

            if not product_links:
                return {"modelo": "NÃO ENCONTRADO (SEM LINKS)", "precovista": "", "precoparcelado": "", "url": ""}

            for link in product_links[:10]:
                try:
                    self.driver.get(link)
                    self.wait_for_page_ready()
                    time.sleep(2)

                    seller_found = False
                    seller_selectors = [
                        "//*[contains(text(),'Vendido e entregue por')]",
                        "//*[contains(text(),'Vendido por')]",
                        'div[class*="seller"]'
                    ]

                    for sel in seller_selectors:
                        try:
                            seller = self.driver.find_element(By.XPATH, sel).text
                            if "Americanas" in seller or "americanas" in seller:
                                seller_found = True
                                break
                        except:
                            continue

                    if not seller_found:
                        continue

                    title = ""
                    title_selectors = ['h1', 'h1[data-testid*="title"]', '[class*="product-title"]']
                    for sel in title_selectors:
                        try:
                            title = self.driver.find_element(By.CSS_SELECTOR, sel).text
                            if title:
                                break
                        except:
                            continue

                    if not self.fuzzy_match(product_name, title):
                        continue

                    price_vista = ""
                    price_selectors = [
                        '[class*="price__SalesPrice"] span',
                        '[data-testid*="price"]',
                        'span[class*="price"]'
                    ]
                    for sel in price_selectors:
                        try:
                            price_vista = self.driver.find_element(By.CSS_SELECTOR, sel).text
                            if price_vista and "R$" in price_vista:
                                break
                        except:
                            continue

                    price_parcelado = self.extract_installment_price()

                    return {"modelo": title, "precovista": price_vista, "precoparcelado": price_parcelado, "url": link}

                except Exception as e:
                    continue

            return {"modelo": "NÃO ENCONTRADO (SEM MATCH)", "precovista": "", "precoparcelado": "", "url": ""}

        except Exception as e:
            return {"modelo": f"NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}


class AmazonScraper(SiteScraperBase):
    def __init__(self, headless: bool = HEADLESS_MODE):
        super().__init__("amazon", headless)


    def search_and_extract(self, product_name: str):
        url = f"https://www.amazon.com.br/s?k={quote_plus(product_name)}"
        self.driver.get(url)
        self.wait_for_page_ready()
        time.sleep(3)

        try:
            wait = WebDriverWait(self.driver, 35)
            wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, 'div[data-component-type="s-search-result"], div[class*="s-result"]'))
            )
            time.sleep(2)

            results = self.driver.find_elements(By.CSS_SELECTOR, 'div[data-component-type="s-search-result"]')
            if not results:
                results = self.driver.find_elements(By.CSS_SELECTOR, 'div[class*="s-result-item"][data-asin]')

            product_links = []
            for card in results[:8]:
                try:
                    link_selectors = ["h2 a", "a.a-link-normal[href*='/dp/']", "a[href*='/dp/']"]
                    for sel in link_selectors:
                        try:
                            link = card.find_element(By.CSS_SELECTOR, sel).get_attribute("href")
                            if link and '/dp/' in link:
                                product_links.append(link)
                                break
                        except:
                            continue
                except Exception:
                    continue

            if not product_links:
                return {"modelo": "NÃO ENCONTRADO (SEM LINKS)", "precovista": "", "precoparcelado": "", "url": ""}

            for link in product_links:
                try:
                    self.driver.get(link)
                    self.wait_for_page_ready()
                    time.sleep(2)

                    is_amazon_seller = False

                    try:
                        seller = self.driver.find_element(By.ID, "sellerProfileTriggerId").text
                        if "Amazon" in seller:
                            is_amazon_seller = True
                    except:
                        pass

                    if not is_amazon_seller:
                        try:
                            sold_by = self.driver.find_element(By.ID, "merchant-info").text
                            if "Amazon" in sold_by or "amazon" in sold_by.lower():
                                is_amazon_seller = True
                        except:
                            pass

                    if not is_amazon_seller:
                        try:
                            page_text = self.driver.find_element(By.TAG_NAME, "body").text
                            if "Vendido por: Amazon" in page_text or "Ships from: Amazon" in page_text:
                                is_amazon_seller = True
                        except:
                            pass

                    if not is_amazon_seller:
                        continue

                    title = ""
                    title_selectors = ['#productTitle', 'h1[id*="title"]', 'span[id*="productTitle"]']
                    for sel in title_selectors:
                        try:
                            title = self.driver.find_element(By.CSS_SELECTOR, sel).text.strip()
                            if title:
                                break
                        except:
                            continue

                    if not self.fuzzy_match(product_name, title):
                        continue

                    # EXTRAÇÃO DE PREÇO MELHORADA
                    price_vista = ""
                    price_selectors = [
                        ".a-price .a-offscreen",
                        "span.a-price-whole",
                        ".a-price-whole",
                        'span[class*="a-price"] span[class="a-offscreen"]',
                        'span[class*="priceToPay"] span',
                        '.a-price[data-a-color="price"] .a-offscreen',
                        '#priceblock_ourprice',
                        '#priceblock_dealprice',
                        '#price_inside_buybox',
                        'span[class*="price"]',
                        'div[class*="price"] span',
                        'span'
                    ]

                    price_containers = [
                        "#corePriceDisplay_desktop_feature_div",
                        "#corePrice_feature_div",
                        "#apex_desktop",
                        "#buybox",
                    ]

                    for sel in price_selectors:
                        try:
                            if sel == 'span':
                                # Antes isso buscava em TODA a página, podendo
                                # pegar preço de frete, cupom ou produto
                                # relacionado. Agora restringe aos containers
                                # de preço reais do produto.
                                elements = []
                                for container_sel in price_containers:
                                    try:
                                        container = self.driver.find_element(By.CSS_SELECTOR, container_sel)
                                        elements = container.find_elements(By.CSS_SELECTOR, 'span')
                                        if elements:
                                            break
                                    except:
                                        continue
                                for el in elements:
                                    text = el.text.strip()
                                    if text and 'R$' in text and ',' in text:
                                        if 'x' not in text.lower() and 'parcela' not in text.lower():
                                            if len(text) < 30:
                                                price_vista = text
                                                break
                            else:
                                price_vista = self.driver.find_element(By.CSS_SELECTOR, sel).text.strip()

                            if price_vista and 'R$' in price_vista:
                                break
                        except:
                            continue

                    # Fallback XPath
                    if not price_vista:
                        try:
                            xpath_selectors = [
                                "//*[@id='corePrice_feature_div']//span[@class='a-offscreen']",
                                "//*[contains(@class, 'a-price')]//span[@class='a-offscreen']",
                                "//span[contains(text(), 'R$') and contains(@class, 'price')]"
                            ]

                            for xpath in xpath_selectors:
                                try:
                                    price_vista = self.driver.find_element(By.XPATH, xpath).text.strip()
                                    if price_vista and 'R$' in price_vista:
                                        break
                                except:
                                    continue
                        except:
                            pass

                    price_parcelado = self.extract_installment_price()

                    return {"modelo": title, "precovista": price_vista, "precoparcelado": price_parcelado, "url": link}

                except Exception as e:
                    continue

            return {"modelo": "NÃO ENCONTRADO (SEM MATCH)", "precovista": "", "precoparcelado": "", "url": ""}

        except Exception as e:
            return {"modelo": f"NÃO ENCONTRADO", "precovista": "", "precoparcelado": "", "url": ""}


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
        print(f"🚀 SCRAPER MULTI-SITES V5 FINAL (Magalu + Americanas + Amazon)")
        print(f"PRODUTOS: {len(products)}, THRESHOLD: {FUZZY_THRESHOLD}%")
        print("="*70 + "\n")
        for i, prod in enumerate(products, 1):
            print(f"📦 [{i}/{len(products)}] {prod}")
            row = {"produto_buscado": prod}
            for sitename, scraper_cls in self.sites.items():
                scraper = scraper_cls(headless=HEADLESS_MODE)
                data = scraper.process_product(prod)
                status = data["modelo"]
                emoji = "✅" if status not in ["NÃO ENCONTRADO", "NÃO ENCONTRADO (SEM MATCH)", "ERRO CRÍTICO", "NÃO ENCONTRADO (SEM CARDS)", "NÃO ENCONTRADO (SEM RESULTADOS)", "NÃO ENCONTRADO (TIMEOUT)", "NÃO ENCONTRADO (SEM LINKS)"] and "NÃO ENCONTRADO" not in status else "❌"
                print(f"   {sitename.upper():<12}: → {emoji} {status[:80]}...")
                row[f"{sitename}_modelo"] = data["modelo"]
                row[f"{sitename}_precovista"] = data["precovista"]
                row[f"{sitename}_precoparcelado"] = data["precoparcelado"]
                row[f"{sitename}_url"] = data["url"]
            self.results.append(row)
            print()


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
                    df = pd.read_csv(filepath, encoding='ISO-8859-1')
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
