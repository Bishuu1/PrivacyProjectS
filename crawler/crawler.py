import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from urllib.parse import urljoin, urlparse
import cloudscraper
from fake_useragent import UserAgent
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import tqdm
from datetime import datetime
import os

# Configuración de directorios y logging
log_dir = 'logs'
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

def setup_logging():
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    logger = logging.getLogger('privacy_policy_scraper')
    logger.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    handlers = [
        (logging.FileHandler(f'{log_dir}/access_errors_{timestamp}.log'), logging.WARNING),
        (logging.FileHandler(f'{log_dir}/search_results_{timestamp}.log'), logging.INFO),
        (logging.StreamHandler(), logging.INFO)
    ]

    for handler, level in handlers:
        handler.setLevel(level)
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger

logger = setup_logging()

# Configuraciones generales
MAX_DEPTH = 3
MAX_WORKERS = 5
TIMEOUT = 15
MAX_RETRIES = 3

# Inicialización del scraper
scraper = cloudscraper.create_scraper(
    browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False}
)
ua = UserAgent()

# Patrones de búsqueda mejorados
common_paths = [
    '/privacy', '/privacy.html', '/privacy_policy', '/privacy_policy.html',
    '/privacidad', '/privacidad.html', '/politica-de-privacidad', '/politica-de-privacidad.html',
    '/politicas-de-privacidad', '/politicas-de-privacidad.html', '/aviso-de-privacidad',
    '/aviso-de-privacidad.html', '/legal/privacy', '/legal/privacy.html',
    '/privacy-policy', '/privacy-policy.html', '/privacy-notice',
    '/legal/privacidad', '/legal/politica-privacidad', '/legal/privacy-policy',
    '/es/privacidad', '/es-cl/privacidad', '/es/privacy',
    '/about/privacy', '/info/privacy', '/privacy/policy',
    '/terms-and-privacy', '/terms-privacy', '/privacy-terms',
    '/legal', '/legal/terms-and-privacy', '/policies'
]

policy_keywords = [
    'privacidad', 'privacy', 'protección de datos', 'aviso de privacidad',
    'política de privacidad', 'políticas de privacidad', 'privacy policy',
    'datos personales', 'personal data', 'privacy notice', 'privacy statement',
    'términos y condiciones', 'terms and privacy', 'legal notice',
    'aviso legal', 'política de datos', 'data policy'
]

def get_headers():
    return {
        'User-Agent': ua.random,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
    }

def normalize_url(url):
    """Normaliza una URL para evitar duplicados y problemas de formato."""
    url = url.lower().strip()
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    return url.rstrip('/')

def get_domain_variations(url):
    """Genera variaciones de dominio para probar."""
    parsed = urlparse(url)
    domain = parsed.netloc
    variations = [domain]

    if not domain.startswith('www.'):
        variations.append('www.' + domain)
    if domain.startswith('www.'):
        variations.append(domain[4:])

    return variations

def make_request(url, headers, allow_redirects=True):
    """Realiza una petición HTTP con reintentos y manejo de errores."""
    for attempt in range(MAX_RETRIES):
        try:
            response = scraper.get(
                url,
                headers=headers,
                timeout=TIMEOUT,
                allow_redirects=allow_redirects
            )
            if response.status_code == 200:
                return response
            elif response.status_code in [403, 429]:
                time.sleep(random.uniform(2, 5))
            else:
                time.sleep(random.uniform(1, 3))
        except Exception as e:
            logger.warning(f"Intento {attempt + 1} fallido para {url}: {str(e)}")
            time.sleep(random.uniform(1, 3))
    return None

def validate_content(soup, url):
    """Valida si el contenido parece ser una política de privacidad."""
    if not soup:
        return False

    text = soup.get_text().lower()

    # Verificar título de la página
    title = soup.find('title')
    if title and any(keyword in title.text.lower() for keyword in policy_keywords):
        return True

    # Verificar encabezados
    headers = soup.find_all(['h1', 'h2', 'h3', 'h4'])
    if any(any(keyword in h.text.lower() for keyword in policy_keywords) for h in headers):
        return True

    # Verificar densidad de palabras clave
    keyword_count = sum(text.count(keyword) for keyword in policy_keywords)
    text_length = len(text.split())

    if text_length > 0:
        keyword_density = keyword_count / text_length
        if keyword_density > 0.01:  # Más del 1% son palabras clave
            return True

    return False

def find_privacy_link(soup, base_url):
    """Busca enlaces que puedan llevar a la política de privacidad."""
    privacy_links = []

    for link in soup.find_all('a', href=True):
        href = link['href']
        text = link.get_text().lower().strip()

        if not href or href.startswith(('#', 'javascript:', 'mailto:', 'tel:')):
            continue

        full_url = urljoin(base_url, href)

        # Verificar si el texto del enlace o la URL sugieren una política de privacidad
        if any(keyword in text for keyword in policy_keywords) or \
           any(keyword in full_url.lower() for keyword in policy_keywords):
            privacy_links.append(full_url)

    return privacy_links

def process_url(url):
    """Procesa una URL para encontrar su política de privacidad."""
    logger.info(f"Procesando: {url}")
    url = normalize_url(url)
    headers = get_headers()

    # Intentar acceder a la URL principal
    response = make_request(url, headers)
    if not response:
        return {"Website": url, "Privacy Policy": "Error: Cannot access site", "Method": "error"}

    # Buscar en rutas comunes
    for path in common_paths:
        policy_url = urljoin(url, path)
        policy_response = make_request(policy_url, headers)
        if policy_response and validate_content(BeautifulSoup(policy_response.content, 'lxml'), policy_url):
            return {"Website": url, "Privacy Policy": policy_url, "Method": "common_path"}

    # Buscar enlaces en la página principal
    soup = BeautifulSoup(response.content, 'lxml')
    privacy_links = find_privacy_link(soup, url)

    for link in privacy_links:
        link_response = make_request(link, headers)
        if link_response and validate_content(BeautifulSoup(link_response.content, 'lxml'), link):
            return {"Website": url, "Privacy Policy": link, "Method": "link_search"}

    return {"Website": url, "Privacy Policy": "No encontrado", "Method": "not_found"}

def main(urls_file):
    """Función principal que procesa el archivo de URLs."""
    logger.info(f"Iniciando procesamiento de {urls_file}")

    # Leer y normalizar URLs
    with open(urls_file, 'r') as file:
        urls = [normalize_url(line.strip()) for line in file if line.strip()]

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(process_url, url) for url in urls]
        for future in tqdm.tqdm(as_completed(futures), total=len(urls), desc="Procesando URLs"):
            try:
                results.append(future.result())
            except Exception as e:
                logger.error(f"Error en procesamiento: {str(e)}")

    # Guardar resultados
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_name = os.path.splitext(os.path.basename(urls_file))[0]

    # Guardar CSV
    output_file = f"politicas_privacidad_results_{base_name}_{timestamp}.csv"
    pd.DataFrame(results).to_csv(output_file, index=False)

    # Generar y guardar resumen
    total = len(results)
    found = len([r for r in results if r["Privacy Policy"] not in ["No encontrado", "Error: Cannot access site"]])
    errors = len([r for r in results if "Error" in r["Privacy Policy"]])
    not_found = total - found - errors

    summary = (
        f"Resumen de procesamiento para {urls_file}\n"
        f"Timestamp: {timestamp}\n"
        f"Total URLs procesadas: {total}\n"
        f"Políticas encontradas: {found}\n"
        f"Errores: {errors}\n"
        f"No encontradas: {not_found}\n"
        f"Tasa de éxito: {(found/total)*100:.2f}%\n"
    )

    summary_file = f"summary_{base_name}_{timestamp}.txt"
    with open(summary_file, "w", encoding="utf-8") as sf:
        sf.write(summary)

    logger.info(f"Procesamiento completado. Resultados en '{output_file}' y '{summary_file}'")

if __name__ == "__main__":
    urls_files = ['lista.txt', 'listaipsa.txt']
    for file in urls_files:
        if os.path.exists(file):
            main(file)
        else:
            logger.error(f"El archivo '{file}' no existe.")