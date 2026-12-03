from concurrent.futures import ThreadPoolExecutor

from flask import Flask, jsonify
import cloudscraper
from bs4 import BeautifulSoup

app = Flask(__name__)

# ---- CONFIGURACIÓN: para agregar otro mineral, añade una línea ----
MINERALES = [
    {"material": "Aluminio (Tonelada)", "url": "https://tradingeconomics.com/commodity/aluminum"},
    {"material": "Estaño (Tonelada)",   "url": "https://tradingeconomics.com/commodity/tin"},
    {"material": "Níquel (Tonelada)",   "url": "https://tradingeconomics.com/commodity/nickel"},
]
# ------------------------------------------------------------------


def a_numero(texto):
    try:
        return float(texto.strip().replace(',', ''))
    except (ValueError, AttributeError):
        return None


def consultar(cfg):
    """Devuelve {"material": ..., "valor": ...}. Si falla, valor es null."""
    try:
        scraper = cloudscraper.create_scraper(
            browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True}
        )
        res = scraper.get(cfg["url"], timeout=10)

        if res.status_code != 200:
            return {"material": cfg["material"], "valor": None}

        soup = BeautifulSoup(res.text, 'html.parser')
        span = soup.find('span', id='market_last')
        valor = a_numero(span.get_text()) if span else None

        return {"material": cfg["material"], "valor": valor}

    except Exception:
        return {"material": cfg["material"], "valor": None}


def respuesta(payload, status_code=200):
    r = jsonify(payload)
    r.status_code = status_code
    r.headers['Access-Control-Allow-Origin'] = '*'
    return r


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def precios(path):
    with ThreadPoolExecutor(max_workers=len(MINERALES)) as ex:
        resultados = list(ex.map(consultar, MINERALES))

    hay_exito = any(r["valor"] is not None for r in resultados)
    return respuesta(resultados, 200 if hay_exito else 502)
