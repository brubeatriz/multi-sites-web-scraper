from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from rapidfuzz import fuzz
import pandas as pd
import time
import os
import threading
from datetime import datetime
from urllib.parse import quote_plus
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from bs4 import BeautifulSoup
import random

logging.getLogger('selenium').setLevel(logging.WARNING)
logging.getLogger('urllib3').setLevel(logging.WARNING)

class SiteScraperBase:
    """Classe base otimizada com correções específicas"""
    
    def __init__(self, site_name, headless=True):
        self.site_name = site_name
        self.headless = headless
        self.driver = None
        self.setup_driver()
    
    def setup_driver(self):
        """Configurações específicas otimizadas por site"""
        options = Options()
        
        # Configurações base otimizadas
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")
        
        # Configurações específicas por site
        if self.site_name == 'amazon':
            # Amazon: mais stealth
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
        elif self.site_name in ['americanas', 'casas_bahia']:
            # Sites que precisam de JavaScript
            options.add_argument("--disable-web-security")
            options.add_argument("--allow-running-insecure-content")
        
        # Anti-timeout otimizado
        port = 9222 + abs(hash(self.site_name)) % 1000
        options.add_argument(f"--remote-debugging-port={port}")
        options.add_argument("--disable-features=VizDisplayCompositor")
        options.page_load_strategy = 'eager'
        
        # User agents rotativos por site
        user_agents = {
            'magalu': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'amazon': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'americanas': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'casas_bahia': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'fast_shop': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        options.add_argument(f"--user-agent={user_agents.get(self.site_name, user_agents['magalu'])}")
        
        # Logs mínimos
        options.add_argument("--log-level=3")
        if self.headless:
            options.add_argument("--headless=new")
        
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
        except:
            self.driver = webdriver.Chrome(options=options)
        
        # Timeouts otimizados por site
        timeout_map = {'amazon': 45, 'americanas': 35, 'casas_bahia': 35, 'fast_shop': 25, 'magalu': 30}
        self.driver.set_page_load_timeout(timeout_map.get(self.site_name, 30))
        self.driver.implicitly_wait(8 if self.site_name in ['americanas', 'casas_bahia'] else 5)
        
        # Anti-detecção específica
        if self.site_name != 'fast_shop':  # Fast Shop mais simples
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    def safe_get(self, url, retries=3):
        """Navegação segura otimizada"""
        for attempt in range(retries):
            try:
                self.driver.get(url)
                
                # Delays específicos por site
                delay_map = {'amazon': 6, 'americanas': 4, 'casas_bahia': 4, 'fast_shop': 2, 'magalu': 3}
                time.sleep(delay_map.get(self.site_name, 3))
                
                return True
            except Exception as e:
                if attempt < retries - 1:
                    wait_time = (attempt + 1) * 3
                    time.sleep(wait_time)
                    continue
                return False
        return False
    
    def close(self):
        """Fecha driver"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

class MagaluScraperFixed(SiteScraperBase):
    """Magalu - mantém funcionando (70% sucesso)"""
    
    def __init__(self, headless=True):
        super().__init__('magalu', headless)
    
    def search_and_extract(self, product_name):
        try:
            search_url = f"https://www.magazineluiza.com.br/busca/{quote_plus(product_name)}/"
            
            if not self.safe_get(search_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            product_link = self.get_best_product_link(product_name)
            if not product_link:
                return {'modelo': 'NÃO ENCONTRADO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            return self.extract_product_info(product_link, product_name)
            
        except Exception as e:
            return {'modelo': f'ERRO: {str(e)[:30]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
    
    def get_best_product_link(self, search_term):
        try:
            time.sleep(2)
            
            selectors = ["a[data-testid='product-card-container']", "a[href*='/p/']"]
            
            # Validação de marca
            search_lower = search_term.lower()
            marca_obrigatoria = None
            marcas = {'i2go': 'i2go', 'amvox': 'amvox', 'renpho': 'renpho', 'apple': 'apple', 
                     'samsung': 'samsung', 'jbl': 'jbl', 'motorola': 'moto', 'amazon': 'amazon'}
            
            for marca, variacao in marcas.items():
                if marca in search_lower:
                    marca_obrigatoria = variacao
                    break
            
            best_product = None
            best_score = 0
            
            for selector in selectors:
                try:
                    products = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for product in products[:6]:
                        href = product.get_attribute('href')
                        if not (href and '/p/' in href):
                            continue
                        
                        title = product.text.strip().replace('\n', ' ')
                        if len(title) < 5:
                            continue
                        
                        title_lower = title.lower()
                        
                        # Validação obrigatória de marca
                        if marca_obrigatoria and marca_obrigatoria not in title_lower:
                            continue
                        
                        score = fuzz.partial_ratio(search_term.lower(), title_lower)
                        if score > best_score:
                            best_score = score
                            best_product = href
                    
                    if best_product and best_score > (70 if marca_obrigatoria else 55):
                        return best_product
                except:
                    continue
            
            return None
        except:
            return None
    
    def extract_product_info(self, product_url, search_term):
        try:
            if not self.safe_get(product_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
            
            # Nome
            modelo = 'N/A'
            for selector in ["h1[data-testid='heading-product-title']", "h1"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    modelo = elem.text.strip()
                    break
                except:
                    continue
            
            # Preço à vista
            preco_vista = 'N/A'
            for selector in ["[data-testid='price-value']", ".price-pix"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text:
                        preco_vista = elem.text.strip()
                        break
                except:
                    continue
            
            # Preço parcelado
            preco_parcelado = 'N/A'
            for selector in ["[data-testid='price-installments']", ".price-installments"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text and 'x' in elem.text:
                        preco_parcelado = elem.text.strip()
                        break
                except:
                    continue
            
            return {
                'modelo': modelo,
                'preco_vista': preco_vista,
                'preco_parcelado': preco_parcelado,
                'url': product_url
            }
        except:
            return {'modelo': 'ERRO EXTRAÇÃO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}

class AmazonScraperFixed(SiteScraperBase):
    """Amazon - Approach híbrido com requests para bypass"""
    
    def __init__(self, headless=True):
        super().__init__('amazon', headless)
        # Session para requests como fallback
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
    
    def search_and_extract(self, product_name):
        # Tenta Selenium primeiro
        selenium_result = self.try_selenium(product_name)
        if selenium_result['modelo'] not in ['BLOQUEADO CAPTCHA', 'ERRO ACESSO']:
            return selenium_result
        
        # Fallback: requests
        return self.try_requests(product_name)
    
    def try_selenium(self, product_name):
        try:
            search_url = f"https://www.amazon.com.br/s?k={quote_plus(product_name)}&ref=nb_sb_noss"
            
            if not self.safe_get(search_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            # Verifica captcha
            if any(word in self.driver.page_source.lower() for word in ['captcha', 'robot', 'verificação']):
                return {'modelo': 'BLOQUEADO CAPTCHA', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            # Busca produtos com seletores corrigidos
            selectors = [
                "[data-component-type='s-search-result'] h2 a",
                ".s-result-item h2 a", 
                "h2 .a-link-normal"
            ]
            
            for selector in selectors:
                try:
                    products = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if products:
                        first_product = products[0]
                        href = first_product.get_attribute('href')
                        if href:
                            return self.extract_product_info_selenium(href, product_name)
                except:
                    continue
            
            return {'modelo': 'NÃO ENCONTRADO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
        except Exception as e:
            return {'modelo': f'ERRO SELENIUM: {str(e)[:20]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
    
    def try_requests(self, product_name):
        """Fallback usando requests + BeautifulSoup"""
        try:
            search_url = f"https://www.amazon.com.br/s?k={quote_plus(product_name)}"
            
            response = self.session.get(search_url, timeout=15)
            if response.status_code != 200:
                return {'modelo': 'ERRO REQUESTS', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Busca primeiro produto
            product_links = soup.select('h2 a[href*="/dp/"]')
            if not product_links:
                product_links = soup.select('a[href*="/dp/"]')
            
            if product_links:
                first_link = product_links[0]
                href = first_link.get('href')
                if not href.startswith('http'):
                    href = 'https://www.amazon.com.br' + href
                
                return self.extract_product_info_requests(href, product_name)
            
            return {'modelo': 'NÃO ENCONTRADO REQUESTS', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
        except Exception as e:
            return {'modelo': f'ERRO REQUESTS: {str(e)[:20]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
    
    def extract_product_info_selenium(self, product_url, search_term):
        try:
            if not self.safe_get(product_url):
                return {'modelo': 'ERRO ACESSO PRODUTO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
            
            # Nome
            modelo = 'N/A'
            for selector in ["#productTitle", "h1 span"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    modelo = elem.text.strip()
                    break
                except:
                    continue
            
            # Preço
            preco_vista = 'N/A'
            for selector in [".a-price-whole", ".a-price .a-offscreen"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    price_text = elem.text.strip()
                    if price_text and any(c.isdigit() for c in price_text):
                        preco_vista = f"R$ {price_text}"
                        break
                except:
                    continue
            
            return {
                'modelo': modelo,
                'preco_vista': preco_vista,
                'preco_parcelado': 'N/A',
                'url': product_url
            }
        except:
            return {'modelo': 'ERRO EXTRAÇÃO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
    
    def extract_product_info_requests(self, product_url, search_term):
        """Extração via requests"""
        try:
            response = self.session.get(product_url, timeout=15)
            if response.status_code != 200:
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Nome
            modelo = 'N/A'
            title_elem = soup.select_one('#productTitle')
            if title_elem:
                modelo = title_elem.get_text(strip=True)
            
            # Preço
            preco_vista = 'N/A'
            price_selectors = ['.a-price-whole', '.a-price .a-offscreen']
            for selector in price_selectors:
                price_elem = soup.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    if price_text and any(c.isdigit() for c in price_text):
                        preco_vista = f"R$ {price_text}"
                        break
            
            return {
                'modelo': modelo,
                'preco_vista': preco_vista,
                'preco_parcelado': 'N/A',
                'url': product_url
            }
        except:
            return {'modelo': 'ERRO EXTRAÇÃO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}

class AmericanasScrapeFixed(SiteScraperBase):
    """Americanas - Seletores corrigidos + aguarda JavaScript"""
    
    def __init__(self, headless=True):
        super().__init__('americanas', headless)
    
    def search_and_extract(self, product_name):
        try:
            # URL corrigida
            search_url = f"https://www.americanas.com.br/busca/{quote_plus(product_name)}"
            
            if not self.safe_get(search_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            # Aguarda JavaScript carregar
            wait = WebDriverWait(self.driver, 10)
            try:
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='produto'], [data-testid*='product'], .product")))
            except TimeoutException:
                pass
            
            time.sleep(3)  # Aguarda carregamento adicional
            
            # Seletores corrigidos (mais genéricos)
            selectors = [
                "a[href*='/produto/']",  # Mais genérico
                "[data-testid*='product'] a", 
                ".product a",
                "a[href*='americanas.com.br/produto/']",
                ".shelf-item a",
                ".grid-item a"
            ]
            
            for selector in selectors:
                try:
                    products = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if products:
                        first_product = products[0]
                        href = first_product.get_attribute('href')
                        
                        if href and 'produto' in href.lower():
                            if not href.startswith('http'):
                                href = f"https://www.americanas.com.br{href}"
                            return self.extract_product_info(href, product_name)
                except:
                    continue
            
            return {'modelo': 'NÃO ENCONTRADO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
        except Exception as e:
            return {'modelo': f'ERRO: {str(e)[:30]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
    
    def extract_product_info(self, product_url, search_term):
        try:
            if not self.safe_get(product_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
            
            # Aguarda carregamento
            time.sleep(4)
            
            # Nome - seletores atualizados
            modelo = 'N/A'
            for selector in ["h1", ".product-title", "[data-testid*='title']", ".title"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    texto = elem.text.strip()
                    if len(texto) > 10:  # Título deve ter pelo menos 10 chars
                        modelo = texto
                        break
                except:
                    continue
            
            # Preços - seletores mais genéricos
            preco_vista = 'N/A'
            for selector in [".price", "[data-testid*='price']", ".valor", "[class*='preco']"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text:
                        preco_vista = elem.text.strip()
                        break
                except:
                    continue
            
            preco_parcelado = 'N/A'
            for selector in [".installment", "[data-testid*='installment']", "[class*='parcela']"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text and 'x' in elem.text:
                        preco_parcelado = elem.text.strip()
                        break
                except:
                    continue
            
            return {
                'modelo': modelo,
                'preco_vista': preco_vista,
                'preco_parcelado': preco_parcelado,
                'url': product_url
            }
        except:
            return {'modelo': 'ERRO EXTRAÇÃO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}

class CasasBahiaScraperFixed(SiteScraperBase):
    """Casas Bahia - Seletor correto + validação flexível"""
    
    def __init__(self, headless=True):
        super().__init__('casas_bahia', headless)
    
    def search_and_extract(self, product_name):
        try:
            # URL corrigida
            search_url = f"https://www.casasbahia.com.br/{quote_plus(product_name)}/b"
            
            if not self.safe_get(search_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            time.sleep(4)
            
            # Seletores identificados no debug + genéricos
            selectors = [
                "a[data-testid='showcase-item']",  # Seletor correto identificado
                "a[data-testid='product-card']",
                "a[href*='/produto/']",
                ".showcase a",
                ".product-card a",
                ".item a"
            ]
            
            for selector in selectors:
                try:
                    products = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if products:
                        for product in products[:3]:  # Testa os primeiros 3
                            href = product.get_attribute('href')
                            
                            # Validação flexível de URL
                            if href and any(keyword in href.lower() for keyword in ['/produto/', '/showcase/', '/item/', 'casasbahia.com.br']):
                                return self.extract_product_info(href, product_name)
                except:
                    continue
            
            return {'modelo': 'NÃO ENCONTRADO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
        except Exception as e:
            return {'modelo': f'ERRO: {str(e)[:30]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
    
    def extract_product_info(self, product_url, search_term):
        try:
            if not self.safe_get(product_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
            
            # Nome
            modelo = 'N/A'
            for selector in ["h1", ".product-name", "[data-testid*='name']", ".title"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    texto = elem.text.strip()
                    if len(texto) > 8:
                        modelo = texto
                        break
                except:
                    continue
            
            # Preços
            preco_vista = 'N/A'
            for selector in [".price-value", ".price", "[data-testid*='price']"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text:
                        preco_vista = elem.text.strip()
                        break
                except:
                    continue
            
            preco_parcelado = 'N/A'
            for selector in [".installment-price", ".price-installment", "[data-testid*='installment']"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text and 'x' in elem.text:
                        preco_parcelado = elem.text.strip()
                        break
                except:
                    continue
            
            return {
                'modelo': modelo,
                'preco_vista': preco_vista,
                'preco_parcelado': preco_parcelado,
                'url': product_url
            }
        except:
            return {'modelo': 'ERRO EXTRAÇÃO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}

class FastShopScraperFixed(SiteScraperBase):
    """Fast Shop - URL de busca corrigida"""
    
    def __init__(self, headless=True):
        super().__init__('fast_shop', headless)
    
    def search_and_extract(self, product_name):
        try:
            # URL CORRIGIDA identificada no debug
            search_url = f"https://www.fastshop.com.br/web/s?Ntt={quote_plus(product_name)}"
            
            if not self.safe_get(search_url):
                # Fallback: URL alternativa
                search_url_alt = f"https://www.fastshop.com.br/busca?q={quote_plus(product_name)}"
                if not self.safe_get(search_url_alt):
                    return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
            time.sleep(3)
            
            # Seletores Fast Shop
            selectors = [
                ".product-tile a",
                ".product-item a", 
                "a[href*='/produto/']",
                ".showcase a",
                ".item-card a",
                "a[href*='fastshop.com.br']"
            ]
            
            for selector in selectors:
                try:
                    products = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if products:
                        first_product = products[0]
                        href = first_product.get_attribute('href')
                        
                        if href:
                            # Converte para URL completa se necessário
                            if not href.startswith('http'):
                                href = f"https://www.fastshop.com.br{href}"
                            
                            return self.extract_product_info(href, product_name)
                except:
                    continue
            
            return {'modelo': 'NÃO ENCONTRADO', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
            
        except Exception as e:
            return {'modelo': f'ERRO: {str(e)[:30]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
    
    def extract_product_info(self, product_url, search_term):
        try:
            if not self.safe_get(product_url):
                return {'modelo': 'ERRO ACESSO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}
            
            # Nome
            modelo = 'N/A'
            for selector in ["h1.product-name", "h1", ".product-title", ".title"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    modelo = elem.text.strip()
                    if modelo:
                        break
                except:
                    continue
            
            # Preços
            preco_vista = 'N/A'
            for selector in [".price-value", ".price", ".product-price", ".valor"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text:
                        preco_vista = elem.text.strip()
                        break
                except:
                    continue
            
            preco_parcelado = 'N/A'
            for selector in [".installment-price", ".price-installment", ".parcelas"]:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if 'R$' in elem.text and 'x' in elem.text:
                        preco_parcelado = elem.text.strip()
                        break
                except:
                    continue
            
            return {
                'modelo': modelo,
                'preco_vista': preco_vista,
                'preco_parcelado': preco_parcelado,
                'url': product_url
            }
        except:
            return {'modelo': 'ERRO EXTRAÇÃO', 'preco_vista': '', 'preco_parcelado': '', 'url': product_url}

class MultiSiteScraperFixed:
    """Scraper multi-sites com todas as correções implementadas"""
    
    def __init__(self, headless=True, max_workers=5):
        self.headless = headless
        self.max_workers = max_workers
        self.sites = {
            'magalu': MagaluScraperFixed,
            'amazon': AmazonScraperFixed,
            'americanas': AmericanasScrapeFixed,
            'casas_bahia': CasasBahiaScraperFixed,
            'fast_shop': FastShopScraperFixed
        }
        self.all_results = []
        self.progress_lock = threading.Lock()
        self.progress_counter = {'completed': 0, 'total': 0}
        
        print("🚀 MULTI-SITES SCRAPER V2.0 - VERSÃO CORRIGIDA")
        print("=" * 60)
        print("✅ MAGALU: Mantido (70% sucesso)")
        print("🔧 AMAZON: Híbrido Selenium + Requests")
        print("🔧 AMERICANAS: Seletores corrigidos + JS wait")
        print("🔧 CASAS BAHIA: Seletor correto + validação flexível")
        print("🔧 FAST SHOP: URL de busca corrigida")
    
    def read_products_list(self, file_path):
        """Lê lista de produtos com detecção MELHORADA de arquivos"""
        try:
            print(f"📋 Tentando ler arquivo: {file_path}")
            
            # Verifica se arquivo existe
            if not os.path.exists(file_path):
                print(f"❌ Arquivo não encontrado: {file_path}")
                
                # Lista arquivos disponíveis para ajudar o usuário
                print("📂 Arquivos disponíveis no diretório atual:")
                try:
                    files = [f for f in os.listdir('.') if f.endswith(('.csv', '.xlsx', '.xls', '.txt')) or '.' not in f]
                    if files:
                        for f in files:
                            print(f"   📄 {f}")
                    else:
                        print("   ❌ Nenhum arquivo encontrado")
                except:
                    pass
                
                return []
            
            # Detecta extensão
            file_extension = os.path.splitext(file_path)[1].lower()
            print(f"📄 Extensão detectada: '{file_extension}' (arquivo: {file_path})")
            
            # Tenta diferentes formatos
            df = None
            
            if file_extension in ['.xlsx', '.xls']:
                df = pd.read_excel(file_path)
                print("✅ Lido como Excel")
            elif file_extension == '.csv':
                # Tenta diferentes encodings para CSV
                for encoding in ['utf-8-sig', 'utf-8', 'latin1', 'cp1252']:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding)
                        print(f"✅ Lido como CSV com encoding: {encoding}")
                        break
                    except:
                        continue
            else:
                # Arquivo sem extensão ou extensão desconhecida - tenta como CSV
                print("⚠️ Extensão desconhecida ou sem extensão, tentando como CSV...")
                for encoding in ['utf-8-sig', 'utf-8', 'latin1', 'cp1252']:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding)
                        print(f"✅ Lido como CSV com encoding: {encoding}")
                        break
                    except:
                        continue
                
                # Se ainda não funcionou, tenta como Excel
                if df is None:
                    try:
                        df = pd.read_excel(file_path)
                        print("✅ Lido como Excel (sem extensão)")
                    except:
                        pass
            
            if df is None:
                raise ValueError("Não foi possível ler o arquivo com nenhum formato")
            
            print(f"📊 Arquivo lido com sucesso: {len(df)} linhas, {len(df.columns)} colunas")
            print(f"📋 Colunas encontradas: {list(df.columns)}")
            
            # Identifica coluna de produtos
            possible_columns = ['produto', 'produtos', 'item', 'modelo', 'nome', 'busca', 'search']
            product_column = df.columns[0]  # Padrão: primeira coluna
            
            for col in df.columns:
                if col.lower().strip() in possible_columns:
                    product_column = col
                    break
            
            print(f"✅ Usando coluna: '{product_column}'")
            
            # Extrai produtos
            products_list = df[product_column].dropna().tolist()
            products_list = [str(product).strip() for product in products_list if str(product).strip()]
            
            print(f"📦 {len(products_list)} produtos válidos encontrados")
            
            # Mostra primeiros produtos para confirmação
            if products_list:
                print(f"🔍 Primeiros produtos:")
                for i, produto in enumerate(products_list[:3], 1):
                    print(f"   {i}. {produto}")
                if len(products_list) > 3:
                    print(f"   ... e mais {len(products_list)-3} produtos")
            
            return products_list
            
        except Exception as e:
            print(f"❌ Erro detalhado ao ler arquivo: {e}")
            return []
    
    def scrape_product_single_site(self, product_name, site_name, scraper_class):
        """Busca produto em um site específico"""
        scraper = None
        try:
            scraper = scraper_class(headless=self.headless)
            result = scraper.search_and_extract(product_name)
            
            # Atualiza progresso
            with self.progress_lock:
                self.progress_counter['completed'] += 1
                completed = self.progress_counter['completed']
                total = self.progress_counter['total']
                
                # Status mais detalhado
                if result['modelo'] in ['ERRO ACESSO', 'NÃO ENCONTRADO', 'ERRO EXTRAÇÃO', 'BLOQUEADO CAPTCHA']:
                    status = f"❌ {result['modelo']}"
                elif 'ERRO' in result['modelo']:
                    status = f"⚠️ {result['modelo']}"
                else:
                    status = f"✅ {result['modelo'][:30]}..."
                
                print(f"{site_name.upper()}: {product_name[:25]}... → {status} ({completed}/{total})")
            
            return site_name, result
            
        except Exception as e:
            return site_name, {'modelo': f'ERRO CRÍTICO: {str(e)[:20]}', 'preco_vista': '', 'preco_parcelado': '', 'url': ''}
        finally:
            if scraper:
                scraper.close()
    
    def scrape_product_all_sites(self, product_name):
        """Busca produto em todos os sites usando threading otimizado"""
        results = {
            'produto_buscado': product_name,
            'magalu_modelo': '', 'magalu_preco_vista': '', 'magalu_preco_parcelado': '', 'magalu_url': '',
            'amazon_modelo': '', 'amazon_preco_vista': '', 'amazon_preco_parcelado': '', 'amazon_url': '',
            'americanas_modelo': '', 'americanas_preco_vista': '', 'americanas_preco_parcelado': '', 'americanas_url': '',
            'casas_bahia_modelo': '', 'casas_bahia_preco_vista': '', 'casas_bahia_preco_parcelado': '', 'casas_bahia_url': '',
            'fast_shop_modelo': '', 'fast_shop_preco_vista': '', 'fast_shop_preco_parcelado': '', 'fast_shop_url': ''
        }
        
        print(f"\n🔍 [{product_name}] - Processando em {len(self.sites)} sites...")
        
        with ThreadPoolExecutor(max_workers=len(self.sites)) as executor:
            # Submete tarefas
            future_to_site = {
                executor.submit(self.scrape_product_single_site, product_name, site_name, scraper_class): site_name
                for site_name, scraper_class in self.sites.items()
            }
            
            # Coleta resultados com timeout otimizado
            for future in as_completed(future_to_site, timeout=180):  # 3 min total
                try:
                    site_name, site_result = future.result(timeout=60)  # 1 min por site
                    
                    # Preenche resultados
                    results[f'{site_name}_modelo'] = site_result.get('modelo', 'ERRO')
                    results[f'{site_name}_preco_vista'] = site_result.get('preco_vista', '')
                    results[f'{site_name}_preco_parcelado'] = site_result.get('preco_parcelado', '')
                    results[f'{site_name}_url'] = site_result.get('url', '')
                    
                except Exception as e:
                    site_name = future_to_site[future]
                    print(f"❌ {site_name.upper()}: TIMEOUT/ERRO CRÍTICO")
                    results[f'{site_name}_modelo'] = 'TIMEOUT'
        
        return results
    
    def process_products_list(self, file_path, enable_sites=None, max_products=None):
        """Processa lista completa com otimizações"""
        try:
            products_list = self.read_products_list(file_path)
            
            if not products_list:
                print("❌ Nenhum produto para processar")
                return
            
            # Limita produtos se especificado
            if max_products:
                products_list = products_list[:max_products]
                print(f"⚠️ Limitado a {max_products} produtos para teste")
            
            # Filtrar sites se especificado
            if enable_sites:
                self.sites = {k: v for k, v in self.sites.items() if k in enable_sites}
            
            print(f"\n🚀 PROCESSAMENTO MULTI-SITES V2.0 INICIADO")
            print(f"📦 Produtos: {len(products_list)}")
            print(f"🌐 Sites ativos: {', '.join(self.sites.keys()).upper()}")
            print(f"⚡ Total de buscas: {len(products_list)} × {len(self.sites)} = {len(products_list) * len(self.sites)}")
            print("=" * 80)
            
            # Inicializa contador
            self.progress_counter = {'completed': 0, 'total': len(products_list) * len(self.sites)}
            
            start_time = time.time()
            
            for i, product in enumerate(products_list, 1):
                print(f"\n📦 [{i}/{len(products_list)}] {product}")
                print("-" * 60)
                
                # Processamento otimizado
                product_results = self.scrape_product_all_sites(product)
                self.all_results.append(product_results)
                
                # Salva backup incremental
                if i % 3 == 0:  # A cada 3 produtos
                    self.save_results(f"backup_v2_{i}produtos.xlsx")
                    
                    # Estatísticas de progresso
                    elapsed = time.time() - start_time
                    avg_time = elapsed / i
                    remaining = (len(products_list) - i) * avg_time
                    
                    # Taxa de sucesso por site
                    print(f"\n📊 PROGRESSO ({i}/{len(products_list)}):")
                    for site in self.sites.keys():
                        sucessos = len([r for r in self.all_results 
                                      if r[f'{site}_modelo'] not in ['ERRO ACESSO', 'NÃO ENCONTRADO', 'TIMEOUT', 'ERRO CRÍTICO', '']])
                        taxa = (sucessos/i*100) if i > 0 else 0
                        print(f"   {site.upper()}: {sucessos}/{i} ({taxa:.1f}%)")
                    
                    print(f"⏱️ Tempo restante: {remaining/60:.1f} min")
                
                # Pausa entre produtos (reduzida)
                time.sleep(1)
            
            # Resultado final
            self.save_results()
            
            total_time = time.time() - start_time
            print(f"\n🏁 PROCESSAMENTO V2.0 COMPLETO!")
            print(f"⏱️ Tempo total: {total_time/60:.1f} minutos")
            
        except Exception as e:
            print(f"❌ Erro geral: {e}")
            # Salva o que conseguiu processar
            try:
                self.save_results("erro_backup_v2.xlsx")
            except:
                pass
    
    def save_results(self, filename=None):
        """Salva resultados otimizados"""
        try:
            if not self.all_results:
                return
            
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M")
                filename = f"levantamento_multisites_v2_{timestamp}.xlsx"
            
            df = pd.DataFrame(self.all_results)
            
            # Organiza colunas
            column_order = ['produto_buscado']
            for site in ['magalu', 'amazon', 'americanas', 'casas_bahia', 'fast_shop']:
                if site in [s for s in self.sites.keys()]:
                    column_order.extend([f'{site}_modelo', f'{site}_preco_vista', f'{site}_preco_parcelado', f'{site}_url'])
            
            df = df.reindex(columns=column_order)
            df.to_excel(filename, index=False, engine='openpyxl')
            
            # Relatório final otimizado
            total = len(self.all_results)
            print(f"\n📊 RELATÓRIO FINAL V2.0:")
            print(f"✅ Produtos processados: {total}")
            print(f"💾 Arquivo: {filename}")
            
            if total > 0:
                print(f"\n🎯 Taxa de sucesso por site:")
                for site in self.sites.keys():
                    sucessos = len([r for r in self.all_results 
                                  if r[f'{site}_modelo'] not in ['ERRO ACESSO', 'NÃO ENCONTRADO', 'TIMEOUT', 'ERRO CRÍTICO', 'BLOQUEADO CAPTCHA', '']])
                    taxa = (sucessos/total*100)
                    print(f"   {site.upper()}: {sucessos}/{total} ({taxa:.1f}%)")
            
        except Exception as e:
            print(f"❌ Erro ao salvar: {e}")

def encontrar_arquivo_produtos():
    """Procura arquivo de produtos com detecção melhorada"""
    current_dir = os.getcwd()
    print(f"📁 Diretório atual: {current_dir}")
    
    # Lista arquivos possíveis (incluindo sem extensão)
    possible_files = [
        "lista_produtos.csv",
        "lista_produtos.xlsx", 
        "lista_produtos",  # Sem extensão
        "produtos.csv",
        "produtos.xlsx",
        "produtos"
    ]
    
    print("\n🔍 Procurando arquivo...")
    for file_path in possible_files:
        full_path = os.path.abspath(file_path)
        print(f"   📄 Testando: {full_path}")
        if os.path.exists(file_path):
            print(f"✅ Arquivo encontrado: {full_path}")
            return file_path
    
    print("\n❌ Arquivo padrão não encontrado")
    print("\n📂 Todos os arquivos no diretório:")
    try:
        all_files = [f for f in os.listdir('.') if os.path.isfile(f)]
        for f in all_files:
            size = os.path.getsize(f)
            print(f"   📄 {f} ({size} bytes)")
    except:
        pass
    
    return None

if __name__ == "__main__":
    print("🏢 MULTI-SITES SCRAPER V2.0 - VERSÃO CORRIGIDA")
    print("🎯 DETECÇÃO DE ARQUIVOS MELHORADA + TODAS AS CORREÇÕES")
    print("=" * 80)
    
    # Procura arquivo automaticamente
    arquivo_lista = encontrar_arquivo_produtos()
    
    if not arquivo_lista:
        caminho = input("\n📝 Digite o nome EXATO do arquivo (ex: lista_produtos): ").strip()
        if caminho and os.path.exists(caminho):
            arquivo_lista = caminho
        else:
            print("❌ Arquivo não encontrado")
            exit(1)
    
    print(f"\n⚙️ CONFIGURAÇÕES:")
    print(f"1. Todos os 5 sites (RECOMENDADO)")
    print(f"2. Sites específicos") 
    print(f"3. Teste com poucos produtos (5)")
    
    opcao = input("Escolha (1, 2 ou 3): ").strip()
    
    enable_sites = None
    max_products = None
    
    if opcao == '2':
        print("\nSites disponíveis: magalu, amazon, americanas, casas_bahia, fast_shop")
        sites_input = input("Sites (separados por vírgula): ").strip()
        enable_sites = [s.strip() for s in sites_input.split(',')]
    elif opcao == '3':
        max_products = 5
        print("🧪 Modo teste: apenas 5 produtos")
    
    try:
        scraper = MultiSiteScraperFixed(headless=True, max_workers=5)
        scraper.process_products_list(arquivo_lista, enable_sites=enable_sites, max_products=max_products)
        
    except KeyboardInterrupt:
        print("\n⚠️ Interrompido pelo usuário")
        try:
            scraper.save_results("interrompido_v2.xlsx")
        except:
            pass
    except Exception as e:
        print(f"❌ Erro crítico: {e}")
