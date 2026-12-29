"""Trae precios y noticias, guarda data.json y avisa por Telegram.

Corre en GitHub Actions cada 5 minutos. Solo usa la biblioteca estándar de Python.
No guarda ni conoce las cantidades de nadie: solo precios públicos.
"""
import base64
import email.utils
import hashlib
import hmac
import html
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import avisos
import elegir
import noticias as noticias_emp

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
STATE = ROOT / "state.json"
UA = {"User-Agent": "Mozilla/5.0 (tablero-inversiones; GitHub Actions)"}

ALERT_PCT = float(os.environ.get("ALERT_PCT") or 3)
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
FINNHUB_KEY = os.environ.get("FINNHUB_KEY", "").strip()
APP_NOTICIAS = os.environ.get("APP_NOTICIAS", "").strip()  # opcional: para que las 🔔 de la app pasen solas al bot (ver de_la_app)

FEEDS = [
    ("Ámbito", "https://www.ambito.com/rss/pages/finanzas.xml"),
    ("Ámbito", "https://www.ambito.com/rss/pages/economia.xml"),
    ("Infobae", "https://www.infobae.com/arc/outboundfeeds/rss/category/economia/"),
    ("Yahoo Finance", "https://feeds.finance.yahoo.com/rss/2.0/headline?s=GOOGL,NVDA,BTC-USD&region=US&lang=en-US"),
    ("Investing", "https://es.investing.com/rss/news_25.rss"),
    ("Google News", "https://news.google.com/rss/search?q=Nvidia+OR+Alphabet+OR+Bitcoin+OR+BCRA+OR+%22Reserva+Federal%22&hl=es-419&gl=AR&ceid=AR:es-419"),
    ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html"),
    ("CNBC Economía", "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories"),
    ("Investing (EE.UU.)", "https://www.investing.com/rss/news_14.rss"),
    ("Decrypt", "https://decrypt.co/feed"),
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss"),
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_bulletins"),
]
# Palabras que hacen "importante" una noticia (y que disparan aviso por Telegram).
HOT = re.compile(
    r"nvidia|google|alphabet|bitcoin|\bbtc\b|bcra|banco central|\bfed\b|reserva federal|powell|"
    r"\bd[oó]lar\b|\bcepo\b|brecha cambiaria|devalu|riesgo pa[ií]s|cedears?\b|bitget",
    re.I,
)

# Qué precios vigilar para los avisos: clave -> (nombre, moneda)
WATCH = {
    "GOOGL_US": ("Google", "US$"),  # la acción en Wall Street, igual que en la app
    "NVDA_US": ("Nvidia", "US$"),
    "rNVDA": ("Token rNVDA (Bitget)", "US$"),
    "BTC": ("Bitcoin", "US$"),
    "mep": ("Dólar MEP", "$"),
    "ccl": ("Dólar CCL", "$"),
}
# Los mismos, como se piden en el chat: si el dueño elige otro porcentaje ("BTC 5%"), manda el suyo.
FIJOS = {"GOOGL_US": ("GOOGL", "Google"), "NVDA_US": ("NVDA", "Nvidia"), "rNVDA": ("cripto:RNVDA", "rNVDA"), "BTC": ("BTC", "Bitcoin"), "mep": ("fx:mep", "dólar MEP"), "ccl": ("fx:ccl", "dólar CCL")}


def get(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def get_json(url):
    return json.loads(get(url).decode("utf-8"))


def safe(fn, errors, label):
    try:
        return fn()
    except Exception as e:  # una fuente caída no debe frenar todo
        errors.append(f"{label}: {e}")
        return None


def sano(v):
    """Un precio de verdad: número, mayor que cero y posible."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v < 1e12


def varia(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e5 else None


def limpio(x):
    """Lo que se publica tiene que poder leerlo el navegador: infinito o "no es un número" romperían el archivo entero."""
    if isinstance(x, dict):
        return {k: limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [limpio(v) for v in x]
    return None if isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))) else x


def filas(d):
    """De una respuesta deja solo los renglones bien formados: uno roto no puede frenar a los demás."""
    if not isinstance(d, list):
        raise ValueError("la respuesta vino con otra forma")
    return [x for x in d if isinstance(x, dict)]


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


USA = {}  # precio de las acciones en Wall Street de esta corrida (para los avisos de precio)


def dolar_roto(v):
    """Con poco movimiento (feriados) la fuente a veces trae puntas disparatadas: compra 1.597 y venta 1.929."""
    c, x = (v or {}).get("compra"), (v or {}).get("venta")
    if not sano(x) or (c is not None and not sano(c)):
        return True
    return bool(c and (x / c > 1.06 or x < c * 0.98))


def ultimo_dolar_sano(casa):
    for r in reversed(filas(get_json(f"https://api.argentinadatos.com/v1/cotizaciones/dolares/{casa}"))):
        if not dolar_roto(r):
            return {"compra": r.get("compra"), "venta": r["venta"], "fecha": r["fecha"] + "T20:00:00.000Z", "viejo": True}


def prices(prev, errors):
    p = {"fx": {}, "assets": {}}

    dol = safe(lambda: filas(get_json("https://dolarapi.com/v1/dolares")), errors, "dolarapi")
    if dol:
        names = {"oficial": "oficial", "blue": "blue", "bolsa": "mep", "contadoconliqui": "ccl", "cripto": "cripto", "tarjeta": "tarjeta"}
        for x in dol:
            k = names.get(str(x.get("casa")))
            if k and sano(x.get("venta")):
                p["fx"][k] = {"compra": x.get("compra"), "venta": x.get("venta"), "fecha": x.get("fechaActualizacion")}
        for k, casa in (("mep", "bolsa"), ("ccl", "contadoconliqui")):
            if k in p["fx"] and dolar_roto(p["fx"][k]):
                v = safe(lambda: ultimo_dolar_sano(casa), errors, f"último {k}")
                del p["fx"][k]
                if v:
                    p["fx"][k] = v  # "viejo": se muestra, pero no dispara avisos ni entra al historial

    ced = safe(lambda: filas(get_json("https://data912.com/live/arg_cedears")), errors, "data912 cedears")
    if ced:
        for sym in ("GOOGL", "NVDA"):
            row = next((x for x in ced if x.get("symbol") == sym), None)
            if row and sano(row.get("c")):
                p["assets"][sym] = {"precio": row["c"], "moneda": "ARS", "var_dia": varia(row.get("pct_change")),
                                    "compra": row.get("px_bid"), "venta": row.get("px_ask"), "fuente": "data912 (BYMA, puede tener demora)"}

    usa = safe(lambda: filas(get_json("https://data912.com/live/usa_stocks")), errors, "data912 usa")
    if usa:
        USA.update({x["symbol"]: x["c"] for x in usa if isinstance(x.get("symbol"), str) and sano(x.get("c"))})
        for sym in ("GOOGL", "NVDA"):
            row = next((x for x in usa if x.get("symbol") == sym), None)
            if row and sano(row.get("c")):
                p["assets"][sym + "_US"] = {"precio": row["c"], "moneda": "USD", "var_dia": varia(row.get("pct_change")), "fuente": "data912 (Nasdaq)"}

    def bitget(sym):
        d = get_json(f"https://api.bitget.com/api/v2/spot/market/tickers?symbol={sym}")["data"][0]
        px = float(d["lastPr"])
        if not sano(px):
            raise ValueError("sin precio")
        return {"precio": px, "moneda": "USD", "var_dia": varia(round(float(d.get("change24h") or 0) * 100, 2)), "fuente": "Bitget"}

    btc = safe(lambda: bitget("BTCUSDT"), errors, "bitget BTC")
    if not btc:
        def cg():
            d = get_json("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true")["bitcoin"]
            if not sano(d["usd"]):
                raise ValueError("sin precio")
            return {"precio": d["usd"], "moneda": "USD", "var_dia": round(d.get("usd_24h_change") or 0, 2), "fuente": "CoinGecko"}
        btc = safe(cg, errors, "coingecko BTC")
    if btc:
        p["assets"]["BTC"] = btc

    rn = safe(lambda: bitget("RNVDAUSDT"), errors, "bitget rNVDA")
    if rn:
        p["assets"]["rNVDA"] = rn

    # Si una fuente falla, conservar el último precio conocido (marcado como viejo).
    for group in ("fx", "assets"):
        for k, v in (prev.get(group) or {}).items():
            if k not in p[group]:
                v = dict(v)
                v["viejo"] = True
                p[group][k] = v
    return p


# Cotizaciones que se pueden seguir desde la app (Yahoo Finance; el navegador no puede pedirlas directo).
# RIO, VIG y SCCO: la acción en Wall Street, porque la fuente en vivo de la app no siempre las trae.
COTIZ = {"HG": "HG=F", "TIO": "TIO=F", "GC": "GC=F", "SI": "SI=F", "CL": "CL=F", "ZS": "ZS=F", "NDX": "^NDX", "VIX": "^VIX",
         "TNX": "^TNX", "EURUSD": "EURUSD=X", "BRL": "BRL=X", "US_SCCO": "SCCO", "US_RIO": "RIO", "US_VIG": "VIG"}


def leer_cotiz(r):
    """[precio, variación del día %, fecha]. A veces Yahoo da como "actual" un precio de hace años (pasa con el hierro):
    en ese caso vale el último cierre diario."""
    m = r["meta"]
    dias = [(t, c) for t, c in zip(r.get("timestamp") or [], r["indicators"]["quote"][0].get("close") or []) if c]
    px, var, t = m.get("regularMarketPrice"), m.get("regularMarketChangePercent"), m.get("regularMarketTime") or 0
    if dias and (not px or var is None or t < dias[-1][0] - 86400):
        t, px = dias[-1]
        var = (px / dias[-2][1] - 1) * 100 if len(dias) > 1 else None
    if not px or px <= 0:
        raise ValueError("sin precio")
    return [round(px, 4), None if var is None else round(var, 2), datetime.fromtimestamp(t, timezone.utc).date().isoformat()]


def cotizaciones(prev, errors):
    viejas = prev.get("cotiz") or {}

    def una(sym):
        r = get_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1mo&interval=1d")["chart"]["result"][0]
        return leer_cotiz(r)

    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {k: ex.submit(safe, lambda s=s: una(s), errors, f"cotización {k}") for k, s in COTIZ.items()}
        out = {k: f.result() or viejas.get(k) for k, f in futs.items()}
    return {k: v for k, v in out.items() if v}  # si una falla, queda la última con su fecha


def catalog(prev, errors):
    """Lista pública de precios para buscar y agregar inversiones en la página.

    Formato compacto: {tipo: {símbolo: [precio, variación del día %]}}.
    Bonos, letras y ON cotizan cada 100 de valor nominal.
    """
    out = {}
    panels = {"cedear": "arg_cedears", "accion": "arg_stocks", "bono": "arg_bonds", "letra": "arg_notes", "on": "arg_corp"}

    def panel(tipo):
        rows = [r for r in filas(get_json(f"https://data912.com/live/{panels[tipo]}")) if isinstance(r.get("symbol"), str) and r["symbol"] and sano(r.get("c"))]
        syms = {r["symbol"]: r["c"] for r in rows}
        res = {}
        for r in rows:
            s, c = r["symbol"], r["c"]
            # En CEDEARs y acciones, las versiones en dólares (terminan en D o C) se omiten.
            # Se mira también el precio: BBD (Bradesco, en pesos) no es la versión en dólares de BB (BlackBerry).
            if tipo in ("cedear", "accion") and s[-1] in "DC" and s[:-1] in syms and c < syms[s[:-1]] / 50:
                continue
            res[s] = [c, varia(r.get("pct_change"))]
        return res

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {t: ex.submit(safe, lambda t=t: panel(t), errors, f"lista {t}") for t in panels}

        fc = ex.submit(safe, lambda: filas(get_json("https://api.bitget.com/api/v2/spot/market/tickers")["data"]), errors, "lista cripto")
        for t, f in futs.items():
            out[t] = f.result() or (prev.get("lista") or {}).get(t) or {}
        rows = fc.result()

    def usdt(r):
        try:
            float(r.get("usdtVolume") or 0), float(r.get("change24h") or 0)
            return r["symbol"].endswith("USDT") and sano(float(r["lastPr"]))
        except Exception:
            return False

    rows = [r for r in rows or [] if usdt(r)]
    if rows:
        rows.sort(key=lambda r: -float(r.get("usdtVolume") or 0))
        # Los tokens de acciones (rNVDA, rSPY...) van aparte: Bitget les infla el volumen.
        es_tok = lambda r: r["symbol"].startswith("R") and r.get("openUtc") == "0"
        tok = [r for r in rows if es_tok(r)]
        coins = [r for r in rows if not es_tok(r)]
        pick = coins[:150] + tok[:80]
        out["cripto"] = {r["symbol"][:-4]: [float(r["lastPr"]), varia(round(float(r.get("change24h") or 0) * 100, 2))] for r in pick}
    else:
        out["cripto"] = (prev.get("lista") or {}).get("cripto") or {}
    return out


def parse_date(s):
    if not s:
        return None
    try:
        return email.utils.parsedate_to_datetime(s).astimezone(timezone.utc).isoformat()
    except Exception:
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc).isoformat()
        except Exception:
            return None


# ---------------------------------------------------------------- Clasificador de noticias
# Sin IA: reglas. Cada regla = (grupo, nivel, expresión, por qué importa). 3 = 🔴 crítica, 2 = 🟠 alta, 1 = 🟡 moderada.
# Todo pasa por clasificar(): si después se suma IA, se reemplaza solo esa función.
EMP = r"(nvidia|nvda|google|alphabet|googl|youtube|gemini|waymo)"
GRANDES = r"\b(apple|microsoft|amazon|meta|tesla|tsmc|broadcom|micron|amd|intel|oracle|netflix|asml|samsung|jpmorgan|walmart|nike|costco|mercado ?libre|berkshire|spacex|anthropic|openai|visa|mastercard|coca-cola|exxon\w*|chevron)\b"
CRIPTO = r"(bitcoin|btc|cripto|crypto|ethereum|stablecoin)"
HABLA_DE = r"(rates?\b|tasas?\b|inflation|inflaci|\bfed\b|d[oó]lar|dollar|impuest|tax(es)?\b|petr[oó]leo|oil\b|chips?\b|bitcoin|crypto|cripto|econom|aranc|tariff)"
CHIPS = r"(export (ban|curbs?|controls?|restrictions?)|chip (ban|curbs?|restrictions?|bill)|chip-export|(control\w*|restricci\w*).*(exportaci|chips)|\bchips?\b.*china|china.*\bchips?\b)"
REGLAS = [
    ("Tus inversiones", 3, EMP + r"\W+(?:[\w'’]+\W+){0,4}?(earnings|results|guidance|(?<!margin )beats|misses|resultados|trimestr|balance|(revenue|quarter)\b(?=.*(\d|billion|record|forecast|estimates|tops?)).*\b(reports?|posts?|tops?|forecast|estimates))|" + EMP + r".*\b(reports?|posts?)\b.*\b(quarter|revenue|sales)\b|(earnings|results|resultados) (de|of) " + EMP,
     "Los resultados de la empresa suelen mover fuerte su precio."),
    ("Tus inversiones", 3, r"^(?!.*million.*\bfine)(?!.*\bfine.*million).*(" + EMP + r".*\b(antitrust|lawsuit|ruling|judge|court|doj|ftc|fined?|regulat\w*|probes?|antimonopolio|demandan?( (a|al|contra|judicial|colectiva|por))\b|fallo|juez|multa|investigaci)|\b(antitrust|doj|ftc|eu|ue|juez|tribunal)\b.*" + EMP + ")",
     "Un fallo, una multa o una regulación puede cambiar el negocio de la empresa."),
    ("Tus inversiones", 3, r"(?=.*" + CHIPS + r")(?=.*\b(clear(s|ed)|become|entrar en vigor|ban(s|ned)?|approv\w+|pass(es|ed)?|sign(s|ed)?|halt\w*|suspend\w*|block(s|ed)?|lift(s|ed)?|resum\w+|tighten\w*|impos\w+|revok\w+|law|aprueb\w+|aprob\w+|proh[ií]b\w+|firm(a|ó|ar[aá])|promulg\w+|levant(a|ó|an)|bloque(a|ó|an)|pone fin|fren(a|ó)|ley)\b)",
     "Las restricciones para vender chips pegan directo en las ventas de Nvidia."),
    ("Tus inversiones", 3, r"(?=.*" + EMP + r").*(s&p|moody'?s|fitch).*(cut|downgrad|lower|rebaj|recort).*(rating|calificaci|nota)|(?=.*(s&p|moody'?s|fitch|credit|crediticia)).*" + EMP + r".*(rating|calificaci[oó]n).*(cut|downgrad|lowered|rebaj)",
     "Una calificadora le bajó la nota: le puede costar más caro pedir plata."),
    ("Tus inversiones", 2, CHIPS,
     "Las restricciones para vender chips pegan directo en las ventas de Nvidia."),
    ("Tus inversiones", 2, r"\b(fiscal|fiscal[ií]a|investigan?|imputad[oa]s?|acusad[oa]s?|charged|indict\w*|sues?)\b.*" + EMP + r"|" + EMP + r".*\b(fiscal|fiscal[ií]a|imputad[oa]s?|acusad[oa]s?|charged|indict\w*)\b",
     "Un fallo, una multa o una regulación puede cambiar el negocio de la empresa."),
    ("Tus inversiones", 2, EMP + r".*(ceo|cfo|resigns?|steps down|appoint|renuncia|nuevo director|jensen huang|pichai)",
     "Un cambio en quién conduce la empresa puede cambiar su rumbo."),
    ("Tus inversiones", 2, EMP + r".*(plunge|soar|surge|tumble|sink|slump|jump|rall(y|ies)|record|sell-?off|desplom|se dispara|r[eé]cord|cae fuerte|sube fuerte)|(desplom|se dispara|se hunde|cae fuerte|sube fuerte).*" + EMP,
     "El precio ya se está moviendo fuerte."),
    ("Tus inversiones", 2, EMP + r".*(contract|deal|partnership|acqui|order|launch|unveil|acuerdo|contrato|adquisi|lanza|presenta)",
     "Un contrato grande o un lanzamiento puede cambiar lo que se espera de la empresa."),
    ("Tus inversiones", 1, EMP, "Habla de una empresa que tenés."),

    ("Mundo", 3, r"(\bfed\b|fomc|federal reserve|reserva federal).*((raises|cuts|lowers|holds|keeps|leaves) (interest )?rates|rate decision|decisi[oó]n de tasas|(sube|baja|recorta|mantiene) (la )?tasa)",
     "Las tasas de la Fed mueven todo: acciones, Bitcoin y dólar."),
    ("Mundo", 3, r"^(?!.*" + CRIPTO + r")(?!.*\b(if|will|could|would|worr\w+|next|coming|20\d\d|history|since|hits? .* low)\b.*crash)(?!.*crash.*\b(if|will|could|would|is coming|20\d\d|history)\b)(?!.*\b(tem(e|en|or|ores)|fears?|riesgos? de|risk of|podr[ií]a|evit\w+|avoid\w*|alej\w+|probabilidad\w*|odds)\b.*default)(?!.*default.*\b20\d\d).*(bank (run|failure|collapse)|banking crisis|crisis bancaria|default|market crash|crash|colapso)",
     "Una crisis financiera hace caer a casi todo de golpe."),
    ("Mundo", 2, r"(central bank|banco central europeo|\becb\b|\bbce\b|\bboj\b|\bboe\b|bank of (england|japan)).*(hik(e|es|ed|ing)|cut|raise|lowers|holding rates|leave rates|sube|baja|recorta)",
     "Cuando los bancos centrales suben las tasas, el mercado se aleja de las acciones y del cripto."),
    ("Mundo", 2, r"^(?!.*(hack|cyber|ciberataque)).*(\bfed\b|fomc|federal reserve|powell|reserva federal)", "Lo que dice la Fed anticipa sus próximas decisiones sobre las tasas."),
    ("Mundo", 2, r"^(?!.*(brazil|india|japan|\buk\b|britain|euro|germany|china|mexico|canada|australia|turkey|brasil|m[eé]xico|jap[oó]n|alemania)).*(inflation|\bcpi\b|\bpce\b|jobs report|payrolls|unemployment|jobless|inflaci[oó]n (de|en) (ee\.? ?uu|estados unidos)|empleo (de|en) (ee\.? ?uu|estados unidos))",
     "La inflación y el empleo de EE.UU. definen qué va a hacer la Fed."),
    ("Mundo", 2, r"(tariffs?|aranceles?|trade war|guerra comercial|sanctions?|sanciones)", "Los aranceles y los conflictos comerciales golpean a las tecnológicas."),
    ("Mundo", 2, r"(?=.*\b" + HABLA_DE + r")\b(trump|bessent|lagarde|powell|warsh|goolsbee|hammack|waller)\b(\W*:|.{0,40}?\b(says?|said|calls?|threatens?|announces?|vows?|warns?|wants?|urges?|orders?|signals?|sees|dice|dijo|anunci|amenaz|advi[er]|pid|promet|quiere|orden|asegur|firm))",
     "Lo que dicen los que manejan la economía puede mover el mercado."),
    ("Mundo", 2, r"(recession|recesi[oó]n|\bwar\b|guerra|invasion|invasi[oó]n|missile|misil|attack on|ataque)", "Los conflictos y la recesión asustan al mercado y lo hacen bajar."),
    ("Mundo", 2, r"(?=.*\b(cuba|iran|ir[aá]n|irak|iraq|israel|gaza|russia|rusia|ukraine|ucrania|kyiv|taiwan|taiw[aá]n|venezuela|china|saudi|yemen|houthis?|hormuz|ormuz|kuwait|syria|siria|lebanon|l[ií]bano|korea|corea)\b).*\b(strikes?|airstrikes?|bombs|bombing|bombarde\w+|blockade|bloqueo|ceasefire|alto el fuego|hit by mines?|hit mines?)\b",
     "Los conflictos y la recesión asustan al mercado y lo hacen bajar."),
    ("Mundo", 2, r"(s&p 500|s&p|nasdaq|dow|wall street|stocks|acciones|bolsas?).*(plunge|tumble|sell-?off|record|rout|slump|soar|desplom|r[eé]cord|cae fuerte|se hunde)|(s&p 500|nasdaq|wall street).*(\bjumps?\b|\bsinks?\b|shockwaves|\bsalt(a|ó)\b|con fuerza|(falls?|drops?|loses?|gains?|climbs?|up|down|cae|cay[oó]|pierde|sube|gana)\b.{0,14}\b([2-9]|1\d)([.,]\d+)?\s?%)",
     "Cuando se mueve todo Wall Street, se mueven tus CEDEARs."),
    ("Mundo", 2, r"(?<!non-)\b(oil|crude|brent|petr[oó]leo)\b.*\b(jumps?|surges?|soars?|plunges?|tumbles?|spikes?|salta|se dispara|se desploma|se hunde)\b", "El petróleo mueve la inflación, y la inflación mueve las tasas."),
    ("Mundo", 2, GRANDES + r".*\b(beats?|miss(es)?|tops?|blow\w* past|falls? short|record quarter|r[eé]cord|supera|decepcion\w+)\b.*(earnings|revenue|results|estimates|forecast|sales|quarter|resultados|ganancias|ventas|ingresos|previsiones)|" + GRANDES + r".*(earnings|results|resultados).*\b(beat|miss|slid\w*|sinks?|drop\w*|falls?|jumps?|soars?|cae|sube)",
     "Los resultados de una empresa grande arrastran a todo su sector."),
    ("Mundo", 2, r"\b(to (buy|acquire)|acquires?|buys|merger|takeover|adquiere|comprar[aá]|fusi[oó]n)\b.*(\$|us\$|u\$s|€)\s?\d{2,}([.,]\d+)?\s?(billion|bn\b|b\b|mil millones)|(\$|us\$|u\$s|€)\s?\d{2,}([.,]\d+)?[\s-]?(billion|bn\b|mil millones).*\b(acquisition|merger|takeover|buyout|adquisici[oó]n|fusi[oó]n)\b",
     "Una compra tan grande mueve el precio de las dos empresas y a veces de todo su sector."),
    ("Mundo", 1, r"(china|bonos del tesoro|treasury yields?|bond yields?|liquidity|liquidez|petr[oó]leo|\boil\b|\bbce\b|\becb\b|bank of japan|bank of england|central banks?|bancos centrales|inflation|inflaci[oó]n)",
     "Afecta el clima de los mercados del mundo."),

    ("Argentina", 2, r"((bcra|banco central).*(tasa|reservas|compr|vend|medida|resoluci|norma|bandas?))|\bcepo\b|devalu|bandas? cambiari", "Afecta el valor del peso y el precio de tus CEDEARs en pesos."),
    ("Argentina", 2, r"(inflaci[oó]n.*(indec|mensual|anual|ipc|de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)))",
     "La inflación argentina mueve tasas, dólar y lo que rinden tus pesos."),
    ("Argentina", 1, r"\bindec\b|\bpbi\b|recesi[oó]n", "Dato oficial de cómo está la economía argentina."),
    ("Argentina", 2, r"(riesgo pa[ií]s|\bfmi\b|\bimf\b|argentina.*(debt|bonds?|default)|deuda argentina|bonos argentinos|vencimientos? de deuda)",
     "Mide la confianza en Argentina: mueve bonos, acciones locales y dólar."),
    ("Argentina", 2, r"(cedears?|\bcnv\b|impuesto.*(financ|d[oó]lar|cripto|inversi)|ganancias.*inversi|blanqueo|retenciones)",
     "Puede cambiar cómo operás o cuánto pagás de impuestos."),
    ("Argentina", 1, r"(d[oó]lar.*(salt|dispar|r[eé]cord|sube|cae|baja|presi[oó]n)|brecha cambiaria|\bmep\b|contado con liqui|\bccl\b)",
     "Mueve cuánto valen tus pesos en dólares."),

    ("Cripto", 3, r"^(?!.*(vuelve a habilitar|reanuda|rehabilita|resumes|restores|reopens|reabre|cu[aá]ntic|quantum|would|could)).*(" + CRIPTO[1:-1] + r"|exchange|bitget|binance|coinbase|kraken|okx|bybit|defi|tether).*(hack|exploit|insolv|bankrupt|quiebra|robo|stolen|drained|withdrawals? (halted|paused|frozen)|(suspende|congela|frena)\w* (los )?retiros|retiros (suspendidos|congelados))|(hack|exploit|insolv|bankrupt|quiebra).*(" + CRIPTO[1:-1] + r"|exchange|bitget|binance|coinbase)",
     "Un problema en un exchange puede tirar el precio y poner en riesgo los fondos."),
    ("Cripto", 2, CRIPTO + r".*(\bsec\b|regulat|\blaw\b|\bbill\b|\bban\b|ley|prohib|regulaci)|(\bsec\b|regulat|congress|congreso).*" + CRIPTO,
     "Una ley o una regulación puede cambiar el precio de todo el mercado cripto."),
    ("Cripto", 2, r"(bitcoin etf|etf de bitcoin|spot etf|etf (inflows?|outflows?)|blackrock.*bitcoin|strategy.*(buy|bought|bitcoin)|microstrategy|bitcoin (reserve|treasury)|reserva de bitcoin)",
     "La entrada o salida de grandes fondos mueve el precio del Bitcoin."),
    ("Cripto", 2, CRIPTO + r".*(plunge|soar|surge|crash|tumble|slump|rall(y|ies)|record|all-time high|desplom|se dispara|r[eé]cord|cae fuerte|sube fuerte|liquidat|liquidaci)",
     "El Bitcoin ya se está moviendo fuerte."),
    ("Cripto", 1, r"\b(bitcoin|btc)\b", "Habla del Bitcoin, que tenés."),
]
REGLAS = [(g, n, re.compile(rx, re.I), q) for g, n, rx, q in REGLAS]
# Lo que se descarta: opiniones, listas, recomendaciones, jugadas de famosos y notas que salen todos los días.
DESCARTAR = re.compile(
    r"(\b(should you|is it time|worth buying|buy now|best (stocks?|crypto)|top \d+|\d+ (stocks|cryptos|reasons|things)|price prediction|prediction|could (soar|double|triple)|"
    r"millionaire|motley fool|my (top|favorite)|i'?m buying|analyst says)\b|"
    r"\b(conviene|qu[eé] (acciones|criptos?) comprar|\d+ (acciones|criptos|razones)|predicci[oó]n|millonari[oa]s?)\b|"
    r"(cathie wood|buffett|burry|ackman|pelosi|dalio|druckenmiller|saylor).*(buy|sell|dump|stake|bought|sold|\bbets?\b|compr|vend|apuest)|"
    r"d[oó]lar (blue )?hoy|minuto a minuto|a cu[aá]nto (cotiza|opera|cerr)|cotizaci[oó]n del d[oó]lar|precio del d[oó]lar|"
    r"\bcagr\b|(market|business|strategic) report|market (size|to hit)|earnings call (summary|transcript)|market chatter|top midday stories|sector update|resumen semanal|datos clave:|"
    r"\bop-ed\b|^\W*(opinion|opini[oó]n|predictions?|forget)\b|\bpredict(s|ions)\b|\bwarren buffett|\bhistory (says|weighs|shows)|here'?s (why|where|how|what)|\buh-oh|the bad,? and the ugly|just got (bad|good|great) news|^warnings? (for|to)\b|\bjim cramer|\bstrategists?\b|recomienda|[’'”\"]\s*says (?!(president |donald )*trump|fed|powell|bessent|warsh|lutnick|jensen|nvidia)|here are \d|\bmy watchlist|just bought|battle-tested|under-the-radar|unstoppable|playbook|"
    r"[,”\"’'%]\s*per [A-Z]?\w+|\b(says?|dice) (michael burry|jim cramer|tom lee|cathie wood|arthur hayes)|(burry|cramer|hayes|tom lee|cathie wood) (says?|finds?|sees|predicts?|warns?)|"
    r"\b(stocks?|cryptocurrency|crypto|shares?|picks?) (to|that could|set to) (buy|own|soar|avoid)|\b(time|chance|reasons?) to buy|to buy (for|before|now|and hold|hand|in) |buy ratings?|\d+ analysts?|(an|un) (analyst|analista)|price target|precio objetivo|"
    r"where (will|i think)|\b(will|could|would|might|worth|podr[ií]a|valdr[aá]|valer)\b.{0,60}\b(in|en) \d+ (years|años)|underweight position|detracted|^buy \w+|qu[eé] (pasar[aá]|va a pasar) con|c[oó]mo comprarl[ao]|cu[aá]nto cuesta|"
    r"stock market today|live updates?|en vivo|hor[oó]scopo|bitcoin hoy|precio del bitcoin hoy|cotizaci[oó]n (del|de) (btc|bitcoin)|\basueto\b|^\W*\d+ ([\w.-]+ ){0,3}(stocks|acciones|etfs?)\b|\b(under|over)weight\b|upgrad\w+ .*\bto (buy|outperform)|\$\s?\d+ target|\breport 20\d\d|how to trade|trade it from here|\btraders? who\b|did something|lucrativ|qu[eé] hacer con|c[oó]mo (operar|invertir)|this map shows|most traded|movimientos en preapertura|\bvs\.?\s|comparing|compared|comparad)",
    re.I,
)
ANTICIPA = re.compile(
    r"\b(ahead of|expected to|set to|poised to|plans? to|will (decide|meet|report|announce|vote)|next week|this week|preview|what to (watch|expect)|"
    r"se espera|podr[ií]a|prev[eé]|anticipa|antes de|la semana que viene|esta semana|ma[ñn]ana|se reunir[aá]|decidir[aá]|presentar[aá])\b",
    re.I,
)


def descartada(t):
    t = re.sub(r"\s+[-|–]\s+[^-|–?]{2,40}$", "", t.replace("’", "'"))  # Google Noticias agrega " - Medio" al final
    return bool(DESCARTAR.search(t)) or t.rstrip().endswith("?") and not re.match(r"\s*(¿\s*)?(por qu[eé]|why)\b", t, re.I)


def clasificar(i):
    """Le pone nivel (0 a 3), grupo, por qué importa y si anticipa algo que va a pasar."""
    t = i["titulo"]
    i.update(nivel=0, grupo="", por_que="", anticipa=False, impacto="", aprende="")
    mejor = None
    for g, n, rx, q in REGLAS:
        if rx.search(t) and (not mejor or n > mejor[1]):
            mejor = (g, n, q)
    if not mejor:
        return i
    if descartada(t):
        return i
    g = mejor[0]
    # Medios argentinos hablando de recesión, PBI o crisis sin nombrar otro país: es la economía argentina.
    if g == "Mundo" and i.get("fuente") in ("Ámbito", "Infobae") and not re.search(r"ee\.? ?uu|estados unidos|\bfed\b|reserva federal|trump|bessent|lagarde|powell|warsh|wall street|china|europa|\bue\b|uni[oó]n europea|india|jap[oó]n|mundial|global|brasil|venezuela|paraguay|uruguay|chile|bolivia|per[uú]\b|colombia|m[eé]xico|\bcuba\b|ir[aá]n", t, re.I):
        g = "Argentina"
    i.update(nivel=mejor[1], grupo=g, por_que=mejor[2], anticipa=bool(ANTICIPA.search(t)))
    i["impacto"], i["por_que"] = analizar(i)
    i["aprende"] = concepto(t)
    return i


# ---------------------------------------------------------------- Análisis práctico
# Para cada tema, qué suele pasar con tus inversiones según la dirección de la noticia (sube/baja).
# Siempre "suele" o "puede": son tendencias conocidas, no promesas. Si no se sabe la dirección, se explica en condicional.
# Orden: lo más específico primero; gana la primera que coincide.
FED = r"(\bfed\b|fomc|federal reserve|reserva federal|powell|warsh)"
SUBE = r"\b(gain|gains|gained|rebot|rebound|recuper|rais|hik|increas|sube|suba|subi|aument|eleva|higher|hotter|accelerat|jump|surg|soar|climb|rise|rises|rising|rose|rall|dispar|r[eé]cord)"
BAJA = r"\b(cuts?\b|cutting|lower|reduc|baja|bajó|recort|cool|ease|eases|eased|easing|slow|fall|fell|drop|declin|desaceler|cae\b|cay|ca[ií]da|plung|tumbl|sink|sank|slump|desplom|hund|crash|perfor|retroced)"
MOV_UP = r"\b(soar|surg|jump|rall|climb|gain|dispar|sube fuerte|r[eé]cord|rebot|rebound|alza|trepa|biggest (gain|rise))"
MOV_DN = r"\b(plung|tumbl|sink|sank|slump|crash|desplom|hund|cae fuerte|sell-?off|drops?\b|falls?\b|fell\b)"
TECH = "Google, Nvidia (tus CEDEARs y el token rNVDA)"
ESPERA = " Ojo: el mercado reacciona contra lo que esperaba; si ya lo daba por hecho, puede moverse poco o al revés."
CHIPS = r"(chip|export|china|semiconductor)"
# (expresión, impacto para tus inversiones: "+" positivo, "-" negativo, "?" incierto o mixto, texto)
ANALISIS = [
    # Bancos centrales de otros países (antes que la Fed, porque a veces la nombran)
    (r"(central bank|banco central|banxico|\becb\b|\bbce\b|bank of (england|japan|canada|mexico)).*\b(holds?|keeps?|mantiene|sin cambios)\b", "?", "Bancos centrales del mundo manteniendo la tasa: no cambia nada por ahora, el mercado mira qué dicen del futuro."),
    (r"(central bank|banco central europeo|\becb\b|\bbce\b|bank of (england|japan)).*" + SUBE, "-", "Bancos centrales del mundo subiendo tasas suelen enfriar a las acciones y al cripto, incluidos " + TECH + "."),
    (r"(central bank|banco central europeo|\becb\b|\bbce\b|bank of (england|japan)).*" + BAJA, "+", "Bancos centrales del mundo bajando tasas suelen darle aire a las acciones y al cripto."),
    # Fed y tasas
    (FED + r".*\b(holds?|keeps?|leaves?|pauses?|mantiene|sin cambios)\b", "?", "La Fed deja la tasa igual: el mercado se va a mover por lo que diga del futuro. Si da señales de bajas, suele ser bueno para " + TECH + " y el Bitcoin; si sugiere subas, malo."),
    (FED + r"(?=.*\b(rates?|tasas?|cuts?|recorte|easing)\b).*" + BAJA, "+", "Si la Fed baja la tasa o se acerca a hacerlo, suelen subir las tecnológicas como " + TECH + " y el Bitcoin: la plata sale de bonos y busca más rendimiento." + ESPERA),
    (FED + r"(?=.*\b(rates?|tasas?|hikes?|suba de tasas|tightening)\b).*" + SUBE, "-", "Si la Fed sube la tasa o habla de más subas, suelen bajar las tecnológicas como " + TECH + " y el Bitcoin: los bonos pasan a pagar más y la plata se va para ahí." + ESPERA),
    # Inflación y empleo de EE.UU.
    (r"(inflation|\bcpi\b|\bpce\b|inflaci[oó]n (de|en) (ee|estados)).*" + BAJA, "+", "Inflación más baja en EE.UU. acerca una baja de tasas de la Fed: suele ser bueno para " + TECH + " y el Bitcoin." + ESPERA),
    (r"(hot|hotter|inflation|\bcpi\b|\bpce\b|inflaci[oó]n (de|en) (ee|estados)).*" + SUBE + r"|\bhot(ter)?\b.*(\bcpi\b|inflation)", "-", "Inflación más alta en EE.UU. aleja las bajas de tasas de la Fed: suele ser malo para " + TECH + " y el Bitcoin." + ESPERA),
    (r"(inflation|\bcpi\b|\bpce\b)", "?", "Si la inflación de EE.UU. sale más alta de lo esperado, suelen bajar " + TECH + " y el Bitcoin; si sale más baja, suelen subir."),
    (r"(jobs|payrolls|employment|empleo|jobless|unemployment|desempleo)", "?", "Si el empleo de EE.UU. sale fuerte, la Fed tarda más en bajar tasas (malo a corto plazo para " + TECH + " y el Bitcoin). Si sale muy débil, ayuda a que baje tasas, pero también da miedo a una recesión."),
    # Chips y China
    (r"^(?!.*\b(halt|halts|halted|ban|bans|tighten|curb|curbs|frena|prohib)).*(?=.*" + CHIPS + r")(?=.*\b(eas(e|es|ed|ing)|lift(s|ed)?|loosen|resum(e|es|ed)|approv(e|es|ed)|levanta|flexibiliz|autoriz)).*", "+", "Si se flexibilizan las restricciones, Nvidia puede volver a vender más chips a China: suele ser bueno para su precio y para tu CEDEAR NVDA y el token rNVDA."),
    (r"(?=.*(chip|china)).*\b(disip|alivi|relief|eases? (fears?|concerns?)|despej|calms?)", "+", "Se despeja un temor sobre las ventas de chips de Nvidia a China: eso suele ser bueno para su precio y para tu CEDEAR NVDA y el token rNVDA."),
    (r"(export (ban|curbs?|controls?|restrictions?)|chip (ban|curbs?|restrictions?|bill)|chip-export|control\w*.*exportaci|halts? shipments|restricci[oó]n|chips.*china|china.*chips)", "-", "Menos ventas de chips a China son menos ingresos para Nvidia: suele presionar su precio a la baja, y con él tu CEDEAR NVDA y el token rNVDA."),
    # Calificadoras, compras grandes entre empresas y petróleo
    (r"(s&p|moody'?s|fitch|credit|crediticia).*(rating|calificaci[oó]n|nota).*(cut|downgrad|lower|rebaj|recort)|(s&p|moody'?s|fitch).*(cut|downgrad|lower|rebaj|recort).*(rating|calificaci|nota)", "-", "Una calificadora le bajó la nota: ve más riesgo. Le puede costar más caro pedir plata y suele pesar en el precio."),
    (r"(?=.*(\$|€)\s?\d).*\b(to (buy|acquire)|acquires?|merger|takeover|buyout|adquiere|comprar[aá]|adquisici[oó]n|fusi[oó]n)\b", "?", "Una compra tan grande entre empresas mueve el precio de las dos, y a veces el de todo su sector."),
    (r"\b(oil|crude|brent|petr[oó]leo)\b.*\b(jump|surge|soar|spike|salta|se dispara)", "-", "El petróleo caro empuja la inflación y aleja las bajas de tasas: suele pesar sobre las tecnológicas y ayudar a las petroleras."),
    (r"\b(oil|crude|brent|petr[oó]leo)\b.*\b(plunge|tumble|se desploma|se hunde)", "+", "El petróleo más barato afloja la inflación y acerca bajas de tasas: suele ayudar a las tecnológicas y pesar sobre las petroleras."),
    # Resultados de las empresas
    (r"^(?!.*(nvidia|nvda|google|alphabet|googl)).*(earnings|results|quarter|resultados|trimestr)", "?", "Son resultados de otra empresa, no de las tuyas. A veces mueven a todo su sector: si es una tecnológica o de chips, puede arrastrar un poco a Google o Nvidia."),
    (r"(earnings|results|quarter|resultados|trimestr|revenue|ingresos).*\b(beat|beats|tops?|record|surpass|exceed|supera|r[eé]cord)|\b(beats?|tops?|supera)\b.*(estimates|expectativas)|(nvidia|google|alphabet)\b.*\bbeats?\b", "+", "Resultados mejores a lo esperado suelen hacer subir el precio de la acción y de tu CEDEAR. Ojo: si el mercado esperaba todavía más, igual puede bajar."),
    (r"(earnings|results|quarter|resultados|trimestr|revenue|ingresos).*\b(miss|misses|falls? short|disappoint|weak|no alcanz|decepcion|por debajo)|(nvidia|google|alphabet)\b.*\bmiss(es)?\b", "-", "Resultados peores a lo esperado suelen hacer bajar el precio de la acción y de tu CEDEAR."),
    (EMP + r"\W+(?:[\w'’]+\W+){0,4}?(earnings|results|resultados|guidance)|(earnings|results|resultados) (de|of) " + EMP, "?", "El día que una empresa presenta resultados, su precio puede moverse fuerte para cualquier lado. Si pensás comprar o vender, puede convenir esperar a ver los números."),
    # Movimientos fuertes de tus empresas (antes que juicios o escándalos: si el título dice que el precio ya se movió, eso manda)
    (r"(nvidia|nvda|google|alphabet|googl)\b.*" + MOV_DN + r"|" + MOV_DN + r".*(nvidia|nvda|google|alphabet|googl)\b", "-", "El precio ya se está moviendo para abajo: tu CEDEAR se mueve igual en dólares."),
    (r"(nvidia|nvda|google|alphabet|googl)\b.*" + MOV_UP + r"|" + MOV_UP + r".*(nvidia|nvda|google|alphabet|googl)\b", "+", "El precio ya se está moviendo para arriba: tu CEDEAR se mueve igual en dólares."),
    # Juicios y regulación de las empresas
    (r"(google|alphabet).*\b(wins?|dismiss|favorable|gana|desestima)\b", "+", "Un fallo a favor de Google le saca un riesgo de encima: suele ser bueno para su precio y para tu CEDEAR."),
    (r"(\bceo\b|\bcfo\b|resigns?|steps down|renuncia|jensen huang|pichai|affair|scandal|esc[aá]ndalo)", "-", "Los problemas o cambios en la conducción de una empresa generan dudas: a corto plazo suelen pesar sobre su precio hasta que se aclara qué pasa."),
    (r"(antitrust|lawsuit|ruling|judge|court|doj|ftc|fined?|multa|demanda|fallo|antimonopol|probe|investigaci|testimony|testimonio|senate|senado)", "?", "Si el fallo, la multa o la investigación termina en contra de la empresa, su precio puede bajar; si termina a favor, puede subir. Mientras no se resuelve, pesa como un riesgo."),
    # Comercio y miedo
    (r"(tariffs?|aranceles?).*\b(lower|cut|cuts|lift|lifts|remov|eliminat|reduc|bajar|baja|elimin|quita|levanta)|\b(lower|cut|lift|remov|bajar|elimin|reduc)\w*\b.*(tariffs?|aranceles?)", "?", "Menos aranceles suelen ayudar al comercio y a las tecnológicas. Si es un acuerdo entre otros países, a tus inversiones las afecta poco."),
    (r"(tariffs?|aranceles?|trade war|guerra comercial)", "-", "Más aranceles suelen hacer bajar a las tecnológicas como " + TECH + ": encarecen chips y equipos y complican las ventas afuera. Si se levantan, suele pasar lo contrario."),
    (r"(\bwar\b|guerra|invasion|invasi[oó]n|missile|misil|attack|ataque|\b(air)?strikes?\b(?!.*\bdeal\b)|bombarde|blockade|hit mines?|crisis|bank (run|failure)|default)", "-", "En momentos de miedo, las acciones y el Bitcoin suelen bajar y la plata se refugia en dólares y bonos del Tesoro de EE.UU."),
    (r"(recession|recesi[oó]n)", "?", "El miedo a una recesión suele hacer bajar las acciones; a veces también empuja a la Fed a bajar tasas, lo que después ayuda."),
    (r"(s&p|nasdaq|\bdow\b|wall street|stocks|bolsas?).*" + BAJA, "-", "Cuando cae todo Wall Street, " + TECH + " suelen caer con él."),
    (r"(s&p|nasdaq|\bdow\b|wall street|stocks|bolsas?).*" + SUBE, "+", "Cuando sube todo Wall Street, " + TECH + " suelen subir con él."),
    # Argentina
    (r"(bcra|banco central).*(compr|reservas.*(sub|aument|r[eé]cord))", "+", "Que el BCRA compre dólares suma reservas: suele dar más calma al dólar y ayudar a que baje el riesgo país."),
    (r"(bcra|banco central).*(vend|reservas.*(caen|bajan|pierd))", "-", "Que el BCRA venda dólares o pierda reservas suele generar presión sobre el dólar y hacer subir el riesgo país."),
    (r"\bcepo\b.*(elimin|levant|flexibiliz|afloj|sale)|(elimin|levant|flexibiliz).*\bcepo\b", "+", "Menos cepo suele achicar la diferencia entre los distintos dólares y facilita comprar y vender dólares."),
    (r"riesgo pa[ií]s.*" + BAJA, "+", "Riesgo país más bajo suele hacer subir los bonos y las acciones argentinas y bajar la presión sobre el dólar."),
    (r"riesgo pa[ií]s.*" + SUBE, "-", "Riesgo país más alto suele hacer bajar los bonos y las acciones argentinas y presionar al dólar."),
    (r"riesgo pa[ií]s", "?", "El riesgo país mide la confianza en Argentina: si baja suelen subir bonos y acciones locales y se calma el dólar; si sube, lo contrario."),
    (r"(devalu|d[oó]lar.*(sube|subi|salt|dispar|r[eé]cord|presi[oó]n)|bandas?)", "?", "Si el dólar sube, tus pesos valen menos en dólares. Tus CEDEARs suben en pesos, pero en dólares quedan igual: te protegen."),
    (r"d[oó]lar.*(baja|baj[oó]|cae|retrocede|afloja)", "?", "Si el dólar baja, tus pesos valen más en dólares; tus CEDEARs bajan en pesos, pero en dólares quedan igual."),
    (r"(inflaci[oó]n|\bipc\b|\bindec\b).*" + BAJA, "+", "Inflación más baja: tus pesos pierden menos valor, y suelen bajar las tasas de plazos fijos y cauciones."),
    (r"(inflaci[oó]n|\bipc\b).*" + SUBE, "-", "Inflación más alta: tus pesos pierden valor más rápido; suele subir la presión sobre el dólar."),
    (r"(\bfmi\b|\bimf\b|georgieva)", "?", "Una buena relación con el FMI suele bajar el riesgo país y calmar al dólar; un problema con el FMI, lo contrario."),
    (r"^(?!.*\btrump\b).*(cedears?|\bcnv\b|impuesto|ganancias|retenciones|blanqueo|fideicomiso)", "?", "Puede cambiar cómo operás o cuánto pagás al comprar o vender. Conviene leer el detalle."),
    # Cripto
    (r"\betfs?\b.*(inflows?|entradas)|(inflows?|entradas).*\betfs?\b", "+", "Plata entrando a los fondos de Bitcoin suele empujar su precio para arriba."),
    (r"\betfs?\b.*(outflows?|salidas)|(outflows?|salidas).*\betfs?\b", "-", "Plata saliendo de los fondos de Bitcoin suele presionar su precio a la baja."),
    (r"(?=.*(exchange|crypto|cripto|bitcoin|bitget|binance|coinbase|defi|token)).*(hack|exploit|insolv|bankrupt|quiebra|stolen|drained|withdrawals? (halted|paused|frozen)|retiros)", "-", "Un hackeo o una quiebra en un exchange suele hacer caer al cripto por miedo. Si pasa en el exchange donde tenés tu plata (Bitget), revisá tu cuenta."),
    (r"(crypto|bitcoin|cripto).*(approv|passes|clear|aprueb|legaliz)|(approv|aprueb).*(crypto|bitcoin|cripto)", "+", "Reglas claras o aprobaciones para el cripto suelen ser buenas para el precio del Bitcoin."),
    (r"(crypto|bitcoin|cripto).*\b(ban|crackdown|prohib|restrict)|\b(ban|crackdown|prohib).*(crypto|bitcoin|cripto)", "-", "Prohibiciones o controles duros sobre el cripto suelen hacer bajar el precio del Bitcoin."),
    (r"(strategy|microstrategy|saylor|treasury|reserve|reserva).*\b(buy|buys|bought|compr)", "+", "Compras grandes de empresas o gobiernos suelen darle impulso al precio del Bitcoin."),
    (r"(bitcoin|btc|crypto|cripto).*" + BAJA, "-", "Las caídas fuertes del Bitcoin suelen arrastrar a todo el mercado cripto."),
    (r"(bitcoin|btc|crypto|cripto).*" + SUBE, "+", "Las subas fuertes del Bitcoin suelen arrastrar a todo el mercado cripto para arriba."),
]
ANALISIS = [(re.compile(rx, re.I), imp, txt) for rx, imp, txt in ANALISIS]
IMPACTO = {"+": "🟢 Suele ayudar", "-": "🔻 Suele pegar", "?": "⚖️ No está claro"}


ANALISIS_AR = [(re.compile(rx, re.I), imp, txt) for rx, imp, txt in [
    (r"(recesi[oó]n|\bpbi\b|actividad|industria|capacidad instalada|consumo|desempleo).*" + BAJA + r"|" + BAJA + r".*(\bpbi\b|actividad|industria|consumo)|recesi[oó]n|menos del",
     "?", "Una economía argentina más débil suele pesar sobre las acciones y los bonos argentinos. A tus CEDEARs y al Bitcoin los afecta poco: siguen a EE.UU."),
    (r"(\bpbi\b|actividad|industria|consumo|crec).*" + SUBE + r"|crecer[aá]|crecimiento",
     "?", "Una economía argentina más fuerte suele ayudar a las acciones y los bonos argentinos. A tus CEDEARs y al Bitcoin los afecta poco: siguen a EE.UU."),
]]


# ---------------------------------------------------------------- Para aprender
# Una explicación corta del concepto del que habla la noticia, para ir aprendiendo. Gana la primera que coincide.
CONCEPTO = {
    "fed": "La tasa de la Fed es el interés base del dólar en EE.UU.: lo que se gana teniendo dólares en algo casi sin riesgo (bonos del Tesoro). Cuando esa ganancia segura sube, a muchos inversores les conviene menos arriesgar en acciones o cripto, y venden. Cuando baja, pasa lo contrario.",
    "bancos": "Cada país tiene un banco central que fija la tasa de interés de su moneda, para controlar la inflación. Si los grandes (Europa, Inglaterra, Japón) suben tasas, en el mundo hay menos plata barata para invertir.",
    "inflacion_us": "La inflación es cuánto suben los precios. Si en EE.UU. sube más de lo esperado, la Fed tiende a subir (o no bajar) la tasa para frenarla, y eso suele pesar sobre acciones y cripto.",
    "ppi": "Los precios mayoristas son lo que pagan las empresas por lo que compran para producir. Suelen anticipar la inflación que después paga la gente, por eso la Fed los mira.",
    "consumo_us": "Las ventas minoristas y la confianza del consumidor muestran si la gente en EE.UU. está gastando. Mucho gasto = economía fuerte, pero también más presión de inflación.",
    "actividad_us": "El PBI y los índices de actividad (PMI) muestran si la economía de EE.UU. crece o se frena. Si se frena mucho, aparece el miedo a una recesión; si crece fuerte, la Fed tarda más en bajar tasas.",
    "empleo": "El informe de empleo dice cuántos trabajos se crearon en EE.UU. Mucho empleo = economía fuerte = la Fed no tiene apuro en bajar tasas. Poco empleo = puede bajar tasas, pero da miedo a una recesión.",
    "chips": "Nvidia vende los chips que se usan para la inteligencia artificial, y China es uno de sus grandes mercados. EE.UU. limita esas ventas por seguridad: cada restricción es venta que Nvidia pierde.",
    "resultados": "Cada 3 meses las empresas publican cuánto vendieron y ganaron (resultados trimestrales). El precio no reacciona a si ganaron, sino a si ganaron más o menos de lo que el mercado esperaba.",
    "juicios": "Los gobiernos pueden investigar, multar u obligar a cambiar su negocio a las empresas muy grandes (leyes antimonopolio). Mientras no se resuelve, es un riesgo que pesa en el precio.",
    "conduccion": "El mercado le da mucha importancia a quién conduce una empresa. Un escándalo o un cambio de director genera dudas sobre el rumbo, y las dudas suelen bajar el precio.",
    "aranceles": "Un arancel es un impuesto a lo que se importa. Encarece productos y complica vender afuera: a las empresas que fabrican o venden en muchos países, como las tecnológicas, les pega.",
    "miedo": "Cuando hay miedo (guerras, crisis), los inversores venden lo que tiene más riesgo (acciones, cripto) y compran lo que consideran seguro: dólares, bonos del Tesoro de EE.UU., oro. A eso se le dice 'buscar refugio'.",
    "recesion": "Recesión es cuando la economía se achica varios meses seguidos: las empresas venden menos y ganan menos, y por eso sus acciones suelen bajar.",
    "wallstreet": "El S&P 500 y el Nasdaq son índices: muestran cómo se mueven juntas las acciones grandes de EE.UU. Google y Nvidia están entre las más grandes, así que suelen moverse con ellos.",
    "reservas": "Las reservas son los dólares que tiene el Banco Central. Con más reservas puede sostener el valor del peso si hay presión sobre el dólar; por eso dan tranquilidad.",
    "cepo": "El cepo son las restricciones para comprar dólares. Con cepo aparecen varios precios del dólar (oficial, MEP, blue) con diferencias entre ellos.",
    "riesgo_pais": "El riesgo país mide cuánto más interés tiene que pagar Argentina que EE.UU. para pedir prestado. Más alto = menos confianza en que Argentina pague. Cuando baja, suben los bonos y las acciones argentinas.",
    "dolar_ar": "Tus CEDEARs están en pesos, pero siguen a la acción en dólares: si el dólar sube, el CEDEAR sube en pesos y en dólares queda igual. Por eso protegen del dólar; tus pesos en efectivo, no.",
    "inflacion_ar": "La inflación argentina mide cuánto suben los precios en pesos por mes. Si tus pesos rinden menos que la inflación, cada mes compran menos cosas.",
    "fmi": "El FMI es un organismo internacional que presta plata a países con problemas. Argentina le debe mucho: cada revisión o desembolso afecta la confianza, el riesgo país y el dólar.",
    "reglas": "La CNV es el organismo que controla la bolsa en Argentina. Sus reglas, y los impuestos, definen cómo y a qué costo podés invertir.",
    "etf": "Un ETF de Bitcoin es un fondo que se compra en la bolsa de EE.UU. y compra Bitcoin de verdad. Si entra plata a esos fondos, compran Bitcoin y empujan el precio; si sale, venden.",
    "exchange": "Un exchange es la empresa donde comprás y guardás cripto, como Bitget. Si la hackean o quiebra, los clientes pueden perder sus fondos, y el miedo hace caer a todo el mercado.",
    "regla_cripto": "Las reglas de cada país definen quién puede comprar cripto y cómo. Reglas claras traen inversores grandes; prohibiciones los alejan.",
    "cripto": "El Bitcoin no tiene una empresa detrás: su precio depende solo de cuánta gente quiere comprarlo o venderlo. Por eso se mueve mucho más que las acciones, y suele arrastrar al resto de las criptos.",
    "cedear": "Un CEDEAR es un certificado que se compra en la bolsa argentina y representa una acción de EE.UU. Si la acción sube en dólares, tu CEDEAR sube igual en dólares.",
    "economia_ar": "El PBI mide todo lo que produce el país. Si cae, las empresas argentinas venden menos. A tus CEDEARs y al Bitcoin los afecta poco, porque dependen de lo que pasa afuera.",
}
CONCEPTOS = [(re.compile(rx, re.I), k) for rx, k in [
    (r"(central bank|banco central europeo|\becb\b|\bbce\b|bank of (england|japan)|bancos centrales)", "bancos"),
    (r"(\bfed\b|fomc|federal reserve|reserva federal|powell|warsh|goolsbee|hammack|tasas? de la fed)", "fed"),
    (r"(\bcpi\b|\bpce\b|inflation|inflaci[oó]n (de|en) (ee|estados))", "inflacion_us"),
    (r"(payrolls|jobs report|unemployment|jobless|empleo)", "empleo"),
    (r"(\bppi\b|producer price|mayoristas)", "ppi"),
    (r"(retail sales|consumer (sentiment|confidence)|minoristas|confianza del consumidor)", "consumo_us"),
    (r"(\bgdp\b|\bpmi\b|\bism\b|jolts|pbi de ee|actividad de ee)", "actividad_us"),
    (r"(export|chips?\b.*china|china.*chips?\b|semiconductor)", "chips"),
    (r"(earnings|results|quarter|resultados|trimestr|guidance)", "resultados"),
    (r"(antitrust|lawsuit|ruling|judge|court|\bdoj\b|\bftc\b|fine|multa|demanda|fallo|antimonopol|senate|senado|testimon)", "juicios"),
    (r"(\bceo\b|resign|renuncia|jensen huang|pichai|affair|amante|esc[aá]ndalo|scandal)", "conduccion"),
    (r"(tariff|arancel|trade war|guerra comercial)", "aranceles"),
    (r"(\bwar\b|guerra|missile|misil|attack|ataque|iran|ir[aá]n)", "miedo"),
    (r"(recession|recesi[oó]n)", "recesion"),
    (r"(s&p|nasdaq|\bdow\b|wall street)", "wallstreet"),
    (r"(bcra|banco central|reservas)", "reservas"),
    (r"\bcepo\b", "cepo"),
    (r"riesgo pa[ií]s", "riesgo_pais"),
    (r"(\bfmi\b|\bimf\b|georgieva)", "fmi"),
    (r"(inflaci[oó]n|\bipc\b|\bindec\b)", "inflacion_ar"),
    (r"(d[oó]lar|devalu|banda cambiaria|\bmep\b|\bccl\b)", "dolar_ar"),
    (r"(\bcnv\b|impuesto|ganancias|retenciones|fideicomiso|cedears?)", "reglas"),
    (r"\betfs?\b", "etf"),
    (r"(hack|exploit|exchange|bitget|binance|retiros|withdrawal)", "exchange"),
    (r"(crypto|cripto|bitcoin).*(regulat|\blaw\b|\bbill\b|ley|\bsec\b|\bban\b|prohib)", "regla_cripto"),
    (r"(\bpbi\b|actividad|industria|consumo|capacidad instalada)", "economia_ar"),
    (r"(bitcoin|btc|crypto|cripto|ethereum)", "cripto"),
    (r"(nvidia|nvda|google|alphabet|googl)", "cedear"),
]]


def concepto(texto):
    for rx, k in CONCEPTOS:
        if rx.search(texto):
            return CONCEPTO[k]
    return ""


BANCOS = [(r"\becb\b|\bbce\b|european central bank|banco central europeo", "El Banco Central Europeo"),
          (r"bank of england|\bboe\b|banco de inglaterra", "El Banco de Inglaterra"),
          (r"bank of japan|\bboj\b|banco de jap[oó]n", "El Banco de Japón"),
          (r"banxico|bank of mexico|banco (central )?de m[eé]xico", "El Banco de México"),
          (r"bank of canada|banco de canad[aá]", "El Banco de Canadá")]
FED_NOMBRES = r"\b(powell|warsh|hammack|goolsbee|waller|bowman|williams|logan|daly|kashkari|bostic|barkin|musalem|schmid|jefferson|cook)\b"


def dirigir(txt, t):
    """Ajusta el texto general a ESTA noticia: nombra la empresa, el banco o la persona, y la cifra si el título la trae."""
    nv = bool(re.search(r"nvidia|\bnvda\b|jensen|huang", t, re.I))
    go = bool(re.search(r"google|alphabet|\bgoogl\b|youtube|gemini|waymo|pichai", t, re.I))
    if nv and not go:
        emp, mio = "Nvidia", "tu CEDEAR NVDA y el token rNVDA"
    elif go and not nv:
        emp, mio = "Google", "tu CEDEAR GOOGL"
    else:
        emp, mio = None, None
    txt = txt.replace(TECH, f"{emp} ({mio})" if emp else "Google y Nvidia (tus CEDEARs y el token rNVDA)")
    if emp:
        txt = re.sub(r"tu CEDEAR(?! (NVDA|GOOGL))", mio, txt)
        txt = txt.replace("de la empresa", f"de {emp}").replace("una empresa", emp).replace("la empresa", emp)
        txt = txt.replace("de la acción", f"de la acción de {emp}")
    cifra = re.search(r"(\d+(?:[.,]\d+)?)\s?%", t)
    cifra = cifra.group(1).replace(".", ",") + "%" if cifra else None
    if txt.startswith("El precio ya se está moviendo"):
        quien = emp or "La acción"
        hacia = "para arriba" if "arriba" in txt else "para abajo"
        txt = f"{quien} ya se está moviendo {hacia}" + (f" ({cifra} según la noticia)" if cifra else "") + (f": {mio} se mueven igual en dólares." if emp == "Nvidia" else f": {mio or 'tu CEDEAR'} se mueve igual en dólares.")
    elif txt.startswith(("Las caídas fuertes del Bitcoin", "Las subas fuertes del Bitcoin")) and cifra:
        txt = f"El Bitcoin se movió {cifra} según la noticia. " + txt
    pts = re.search(r"(\d{3,4})\s?(puntos|points|pb|bps)", t, re.I)
    if "riesgo país" in txt.lower() and pts and re.search(r"riesgo pa[ií]s|country risk", t, re.I):
        txt = f"El riesgo país quedó en {pts.group(1)} puntos según la noticia. " + txt
    if txt.startswith("Bancos centrales del mundo"):
        for rx, nom in BANCOS:
            if re.search(rx, t, re.I):
                if "manteniendo" in txt:
                    txt = f"{nom} mantiene su tasa. A tus inversiones casi no las afecta: importa más si anticipa subas o bajas, porque eso cambia cuánta plata hay para invertir en el mundo."
                    break
                sube = "subiendo" in txt
                txt = (f"{nom} {'sube' if sube else 'baja'} su tasa. No toca directo tus inversiones, pero "
                       + ("cuando los bancos centrales grandes suben tasas, en el mundo hay menos plata barata para invertir y eso suele enfriar a las acciones y al cripto."
                          if sube else "cuando los bancos centrales bajan tasas, hay más plata buscando dónde invertir y eso suele ayudar a las acciones y al cripto."))
                break
    m = re.search(FED_NOMBRES, t, re.I)
    if m and re.search(r"\bfed\b|reserva federal|federal reserve", txt + " " + t, re.I):
        txt = f"{m.group(1).capitalize()} es uno de los que deciden la tasa en la Fed: lo que dice anticipa lo que pueden votar. " + txt
    return txt


def analizar(i):
    """Devuelve (impacto, texto). Si ninguna regla sabe la dirección, impacto incierto y el texto general del tema."""
    if i.get("grupo") == "Argentina" and not re.search(r"\bfmi\b|riesgo pa[ií]s|bcra|d[oó]lar|inflaci", i["titulo"], re.I):
        for rx, imp, txt in ANALISIS_AR:
            if rx.search(i["titulo"]):
                return imp, dirigir(txt, i["titulo"])
    for rx, imp, txt in ANALISIS:
        if rx.search(i["titulo"]):
            return imp, dirigir(txt, i["titulo"])
    return "?", dirigir(i.get("por_que") or "", i["titulo"])


VACIAS = {"the", "and", "for", "with", "from", "that", "this", "after", "amid", "says", "los", "las", "del", "con", "por", "para", "que", "una", "tras", "como", "sus", "más", "new"}


def palabras(t):
    return {w for w in re.findall(r"\w{3,}", t.lower())} - VACIAS


def misma_noticia(a, b):
    """Mismo tema contado por dos fuentes: muchas palabras en común, o el mismo análisis y al menos 2 palabras clave en común."""
    wa, wb = palabras(a["titulo"]), palabras(b["titulo"])
    if not (wa and wb):
        return False
    if len(wa & wb) / len(wa | wb) >= 0.5:
        return True
    return bool(a.get("por_que")) and a.get("por_que") == b.get("por_que") and len(wa & wb) >= 2

NIVEL_EMOJI = {3: "🔴", 2: "🟠", 1: "🟡"}


def news(errors):
    items = []

    def one(feed):
        name, url = feed

        def read():
            raw = get(url)
            fin_rss = raw.rfind(b"</rss>")  # algunos feeds mandan basura después del cierre
            if fin_rss > 0:
                raw = raw[:fin_rss + 6]
            raw = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw)
            root = ET.fromstring(raw)
            out = []
            for it in root.iter("item"):
                title = (it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                if not title or not link:
                    continue
                desc = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", it.findtext("description") or ""))).strip()
                out.append({"fuente": name, "titulo": title, "link": link,
                            "fecha": parse_date(it.findtext("pubDate")), "resumen": desc[:400]})
                if len(out) >= 25:
                    break
            return out
        return safe(read, [] if name == "CoinDesk" else errors, f"rss {name}") or []  # CoinDesk a veces pide esperar (429): esa vuelta va sin él

    # Todas las fuentes a la vez, para no esperar a la más lenta varias veces.
    with ThreadPoolExecutor(max_workers=len(FEEDS)) as ex:
        for got in ex.map(one, FEEDS):
            items.extend(got)
    # Cuántos medios hablan de cada cosa se cuenta con todo lo que trajeron las fuentes, antes de sacar las repetidas (ver elegir.py).
    elegir.ventana((load(DATA, {}).get("noticias") or []) + items)
    for i in items:
        clasificar(i)
        if not descartada(i["titulo"]):
            elegir.puntuar(i)
    elegir.una_roja_por_tema(items)
    for i in items:
        i["importante"] = i["nivel"] > 0
    # La misma noticia en varias fuentes: queda una sola (la de más puntos, y si empatan la más nueva).
    items.sort(key=lambda i: (-i.get("pt", 0), -(datetime.fromisoformat(i["fecha"]).timestamp() if i["fecha"] else 0)))
    uniq = []
    for i in items:
        if any(misma_noticia(i, u) for u in uniq):
            continue
        uniq.append(i)
    uniq.sort(key=lambda i: i["fecha"] or "", reverse=True)
    imp = [i for i in uniq if i["nivel"]][:60]
    resto = [i for i in uniq if not i["nivel"]][:max(0, 80 - len(imp))]
    return sorted(imp + resto, key=lambda i: i["fecha"] or "", reverse=True)


PUNTAJE = ("n0", "cob", "pt", "ev")  # lo que le pone elegir.py a cada noticia
YO = {}  # lo que eligió el dueño, desde que se lee en esta corrida


def panel(per, duenio):
    """(botón para Telegram, marca). El botón abre bot.html con lo que la persona ya eligió, escrito en la parte de la dirección que no viaja a ningún servidor (#)."""
    fijos = [k for k, _ in FIJOS.values() if not any(a["k"] == k for a in per["p"])] if duenio else []
    S = {"t": [TEMA_ORDEN[g] for g in per["t"] if g != "Tus inversiones"], "k": sorted(van_fijas(per)) + per["k"], "w": horario(per.get("w")), "a": [[a["k"], a["v"], a["s"]] for a in per["a"]], "p": [[a["k"], a["p"], a["s"] or ""] for a in per["p"] if a["p"]], "o": [x for x in OPCIONES if opcion(per, x)],
         "e": [k[2:] for k, v in per["o"].items() if k.startswith("e:") and v], "n": [k[2:] for k, v in per["o"].items() if k.startswith("e:") and not v],
         **({"f": fijos, "u": ALERT_PCT} if duenio else {})}
    sello = lambda x: hmac.new(TG_TOKEN.encode(), json.dumps(x).encode(), hashlib.sha256).hexdigest()[:12]
    marca = sello([PANEL, S])
    datos = json.dumps({"h": int(datetime.now(timezone.utc).timestamp()), "i": sello(per.get("id") or 0)[:6], **S}, separators=(",", ":")).encode()
    url = PANEL + "#" + base64.urlsafe_b64encode(datos).decode().rstrip("=")
    return {"keyboard": [[{"text": avisos.BOTON, "web_app": {"url": url}}]], "resize_keyboard": True, "is_persistent": True}, marca


def telegram(text, errors, con_formato=False, chat=None, per=None, callado=False):
    """Al dueño, salvo que se diga otro chat. Si cambió lo que eligió la persona (`per`), el mensaje lleva el botón actualizado."""
    if not (TG_TOKEN and TG_CHAT):
        return False
    per = per or (YO if YO and not chat else None)
    boton, marca = (per and "p" in per and safe(lambda: panel(per, per is YO), [], "")) or (None, None)
    boton = boton if per and per.get("m") != marca else {"remove_keyboard": True} if per and per.get("fuera") else None
    datos = {"chat_id": chat or TG_CHAT, "text": text, "disable_web_page_preview": "true", **({"parse_mode": "HTML"} if con_formato else {}), **({"disable_notification": "true"} if callado else {})}
    if boton:
        n = []
        if _mandar({**datos, "reply_markup": json.dumps(boton, ensure_ascii=False)}, n):
            per["m"] = marca
            return True
        if not any(e.startswith("telegram: 400") for e in n):
            errors += n
            return False
        errors.append("telegram: no aceptó el botón")  # el mensaje importa más: va sin botón
    return _mandar(datos, errors)


def _mandar(datos, errors):
    body = urllib.parse.urlencode(datos).encode()
    try:
        req = urllib.request.Request(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data=body)
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        try:
            why = json.loads(e.read().decode("utf-8")).get("description", "")
        except Exception:
            why = ""
        errors.append(f"telegram: {e.code} {why}".strip())
        return False
    except Exception as e:
        errors.append(f"telegram: {type(e).__name__}")
        return False


def value_of(p, key):
    if key in ("mep", "ccl"):
        v = p["fx"].get(key)
        return v and not v.get("viejo") and v.get("venta")
    v = p["assets"].get(key)
    return v and not v.get("viejo") and v.get("precio")  # en su moneda original: el historial lo necesita así


def num(n, d=0):
    """Número corto a la argentina: 45.605 · 6,19."""
    if abs(n) < 1000:
        d = max(d, 2)
    return f"{n:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def signo(x, d=1):
    return f"{x:+.{d}f}".replace(".", ",")


def fmt(n):
    return f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


HIST = ROOT / "history.json"
HIST_DAYS = 400


def history(p, errors):
    """Precio de cierre diario de cada cosa, para los gráficos.

    Se reconstruye completo cada 6 horas; en cada corrida se actualiza el día de hoy.
    """
    h = load(HIST, {})
    stale = True
    if h.get("generado"):
        try:
            age = datetime.now(timezone.utc) - datetime.fromisoformat(h["generado"])
            stale = age.total_seconds() > 6 * 3600
        except Exception:
            pass
    if stale or "SPY" not in (h.get("series") or {}):
        series = {}

        def ced(sym):
            rows = get_json(f"https://data912.com/historical/cedears/{sym}")
            return {r["date"]: r["c"] for r in rows[-HIST_DAYS:] if r.get("c")}

        def sp500():
            """CEDEAR del S&P 500 desde 2023, corregido: saca los días con un precio roto y ajusta los cambios de proporción."""
            r = [(x["date"], x["c"]) for x in get_json("https://data912.com/historical/cedears/SPY") if x.get("c")]
            normal = lambda a, b: 0.6 < b / a < 1.6
            r = [x for i, x in enumerate(r) if not (0 < i < len(r) - 1 and not normal(r[i - 1][1], x[1]) and normal(r[i - 1][1], r[i + 1][1]))]
            out, f = {}, 1.0
            for i in range(len(r) - 1, -1, -1):
                if i < len(r) - 1 and not normal(r[i][1], r[i + 1][1]):
                    q = r[i][1] / r[i + 1][1]
                    f *= 1 / round(q) if q > 1 else round(1 / q)
                out[r[i][0]] = round(r[i][1] * f, 1)
            return dict(sorted(out.items()))

        def letras():
            """Interés anual de la letra del Tesoro de EE.UU. a 3 meses, por mes (FRED)."""
            t = get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=TB3MS&cosd=2023-01-01").decode("utf-8")
            return {f[:7]: float(v) for f, v in (x.split(",") for x in t.strip().splitlines()[1:]) if re.fullmatch(r"-?[\d.]+", v)}

        def bitget_days(sym):
            rows = get_json(f"https://api.bitget.com/api/v2/spot/market/candles?symbol={sym}&granularity=1day&limit={HIST_DAYS}")["data"]
            return {datetime.fromtimestamp(int(r[0]) / 1000, timezone.utc).strftime("%Y-%m-%d"): float(r[4]) for r in rows}

        def mep_days():
            rows = get_json("https://api.argentinadatos.com/v1/cotizaciones/dolares/bolsa")
            return {r["fecha"]: r["venta"] for r in rows[-HIST_DAYS:] if not dolar_roto(r)}

        for key, fn in (("GOOGL", lambda: ced("GOOGL")), ("NVDA", lambda: ced("NVDA")),
                        ("BTC", lambda: bitget_days("BTCUSDT")), ("rNVDA", lambda: bitget_days("RNVDAUSDT")),
                        ("SPY", sp500), ("TB", letras), ("mep", mep_days)):
            got = safe(fn, errors, f"historial {key}")
            if got:
                series[key] = got
            elif key in (h.get("series") or {}):
                series[key] = h["series"][key]
        if series:
            h = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "series": series}
    # Hoy, con el último precio.
    if h.get("series"):
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        for key in ("GOOGL", "NVDA", "BTC", "rNVDA", "mep"):
            v = value_of(p, key)
            if v and key in h["series"]:
                h["series"][key][today] = v
        HIST.write_text(json.dumps(limpio(h), separators=(",", ":")), encoding="utf-8")


# ---------------------------------------------------------------- Agenda
# Datos importantes de EE.UU. que mueven acciones, Bitcoin y dólar: nombre en castellano y por qué importan.
EVENTOS_ES = [
    (r"^Federal Funds Rate", "La Fed decide la tasa de interés", "Si la sube o la baja se mueven fuerte las acciones, el Bitcoin y el dólar."),
    (r"FOMC Press Conference", "Conferencia de prensa de la Fed", "Lo que diga el presidente de la Fed puede mover todo el mercado."),
    (r"FOMC Statement", "Comunicado de la Fed", "Explica qué piensa hacer con las tasas. Puede mover todo el mercado."),
    (r"FOMC Meeting Minutes", "Minutas de la Fed", "El detalle de la última reunión: da pistas sobre las próximas tasas."),
    (r"Fed Chair|Powell", "Habla el presidente de la Fed", "Sus palabras pueden mover acciones, Bitcoin y dólar."),
    (r"^Core CPI", "Inflación núcleo de EE.UU.", "Si sale más alta de lo esperado, suelen bajar la bolsa y el Bitcoin."),
    (r"^CPI", "Inflación de EE.UU.", "Si sale más alta de lo esperado, suelen bajar la bolsa y el Bitcoin."),
    (r"Core PCE", "Inflación PCE de EE.UU. (la que mira la Fed)", "Si sale alta, la Fed tarda más en bajar tasas: malo para acciones y Bitcoin."),
    (r"PPI", "Precios mayoristas de EE.UU.", "Adelanta lo que puede pasar con la inflación."),
    (r"Non-Farm Employment Change", "Empleo de EE.UU. (nóminas no agrícolas)", "Muestra cómo está la economía. Mueve tasas, acciones y dólar."),
    (r"Unemployment Rate", "Desempleo de EE.UU.", "Muestra cómo está la economía. Mueve tasas, acciones y dólar."),
    (r"Unemployment Claims", "Pedidos semanales de desempleo en EE.UU.", "Un termómetro rápido del empleo."),
    (r"GDP", "Crecimiento de la economía de EE.UU. (PBI)", "Si la economía crece menos de lo esperado, el mercado se pone nervioso."),
    (r"Retail Sales", "Ventas minoristas de EE.UU.", "Muestra si la gente está gastando."),
    (r"ISM .*PMI|PMI", "Actividad de las empresas de EE.UU.", "Muestra si las empresas están produciendo más o menos."),
    (r"JOLTS", "Puestos de trabajo disponibles en EE.UU.", "Otro termómetro del empleo."),
    (r"Consumer (Sentiment|Confidence)", "Confianza del consumidor de EE.UU.", "Muestra si la gente se siente optimista para gastar."),
]

def nombre_evento(t):
    for rx, n, q in EVENTOS_ES:
        if re.search(rx, t, re.I):
            return n, q
    return t, "Dato importante de la economía de EE.UU."


# Discursos: (título del calendario, moneda, cómo se dice, si es de los que más pesan, qué botoncito de la agenda lo prende)
HABLAN = [
    (r"^President (?:Elect )?(.+?) (?:Speaks|Testifies)$", "USD", "{}", True, "trump"),
    (r"^Fed Chair(?:man|woman)? (.+?) (?:Speaks|Testifies)$", "USD", "{}, al frente de la Fed", True, "fed"),
    (r"^(?:FOMC Member|Fed Vice Chair|Fed Gov(?:ernor)?) (.+?) (?:Speaks|Testifies)$", "USD", "{}, de la Fed", False, "fed"),
    (r"^Treasury Sec(?:retary)? (.+?) (?:Speaks|Testifies)$", "USD", "{}, del Tesoro de EE.UU.", True, "tesoro"),
    (r"^ECB President (.+?) (?:Speaks|Testifies)$", "EUR", "{}, del Banco Central Europeo", True, "europa"),
    (r"^BOJ Gov(?:ernor)? (.+?) (?:Speaks|Testifies)$", "JPY", "{}, del Banco de Japón", True, "japon"),
    (r"^BOE Gov(?:ernor)? (.+?) (?:Speaks|Testifies)$", "GBP", "{}, del Banco de Inglaterra", True, "inglaterra"),
]
# Reuniones y decisiones de organismos: (título, cómo se dice, si lleva hora, botoncito). Sin hora: las que duran días o no tienen una fija.
ORGANISMOS = [
    (r"^OPEC", "se reúne la OPEP (petróleo)", False, "opep"),
    (r"^IMF Meetings", "se reúne el FMI", False, "fmi"),
    (r"^G(7|8|20) (?:Meetings|Summit)", "se reúne el G{}", False, "g20"),
    (r"^WEF ", "foro de Davos", False, "davos"),
    (r"^BRICS", "se reúnen los BRICS", False, "brics"),
    (r"^Jackson Hole", "se reúnen los bancos centrales en Jackson Hole", False, "fed"),
    (r"^(?:EU Economic|Euro) Summit", "se reúne la Unión Europea", False, "ue"),
    (r"^Main Refinancing Rate", "Europa decide su tasa y habla su banco central", True, "europa"),
    (r"^Official Bank Rate", "Inglaterra decide su tasa", True, "inglaterra"),
    (r"^BOJ Policy Rate", "Japón decide su tasa, de madrugada", False, "japon"),
    (r"^1-y Loan Prime Rate", "China decide su tasa", True, "china"),
]
# Adónde lleva cada cosa de la agenda: donde lo pasan en vivo o donde lo publica el organismo. Comprobados el 28/12/2026.
# Los del G7, el G20 y los BRICS cambian de página cada año: van a las noticias en castellano.
ENLACE_DATO = [
    (r"Press Conference", "https://www.federalreserve.gov/live-broadcast.htm"), (r"FOMC|Fed", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"),
    (r"PCE", "https://www.bea.gov/data/personal-consumption-expenditures-price-index-excluding-food-and-energy"), (r"GDP", "https://www.bea.gov/data/gdp/gross-domestic-product"),
    (r"CPI", "https://www.bls.gov/news.release/cpi.nr0.htm"), (r"PPI", "https://www.bls.gov/news.release/ppi.nr0.htm"), (r"Unemployment Claims", "https://www.dol.gov/ui/data.pdf"),
    (r"Non-Farm|Unemployment Rate|Hourly", "https://www.bls.gov/news.release/empsit.nr0.htm"), (r"JOLTS", "https://www.bls.gov/news.release/jolts.nr0.htm"),
    (r"Retail", "https://www.census.gov/retail/sales.html"), (r"Consumer Sentiment", "https://www.sca.isr.umich.edu/"), (r"Consumer Confidence", "https://www.conference-board.org/topics/consumer-confidence"),
]
ENLACE_HABLA = {"trump": "https://www.whitehouse.gov/live/", "fed": "https://www.federalreserve.gov/newsevents/calendar.htm", "tesoro": "https://home.treasury.gov/news/webcasts",
                "europa": "https://www.ecb.europa.eu/press/tvservices/webcast/html/index.en.html", "japon": "https://www.boj.or.jp/en/about/press/index.htm", "inglaterra": "https://www.bankofengland.co.uk/news/speeches"}
ENLACE_REUNE = {"opep": "https://www.opec.org/", "fmi": "https://www.imf.org/es/News", "davos": "https://es.weforum.org/", "ue": "https://www.consilium.europa.eu/es/", "fed": "https://www.kansascityfed.org/research/jackson-hole-economic-symposium/",
                "europa": "https://www.ecb.europa.eu/press/press_conference/html/index.en.html", "inglaterra": "https://www.bankofengland.co.uk/monetary-policy", "japon": "https://www.boj.or.jp/en/mopo/mpmdeci/index.htm",
                "china": "https://www.chinamoney.com.cn/english/bmklpr/"}
# Página para inversores de cada empresa: ahí pasan la presentación en vivo y publican los números. Las demás van a TradingView, en castellano.
ENLACE_EMP = {"GOOGL": "https://abc.xyz/investor/", "NVDA": "https://investor.nvidia.com/", "AAPL": "https://investor.apple.com/", "AMZN": "https://ir.aboutamazon.com/", "MELI": "https://investor.mercadolibre.com/", "TSLA": "https://ir.tesla.com/",
              "MSFT": "https://www.microsoft.com/en-us/investor", "META": "https://investor.atmeta.com/", "NFLX": "https://ir.netflix.net/", "KO": "https://investors.coca-colacompany.com/", "JPM": "https://www.jpmorganchase.com/ir",
              "AMD": "https://ir.amd.com/", "INTC": "https://www.intc.com/", "MU": "https://investors.micron.com/", "TSM": "https://investor.tsmc.com/english", "BABA": "https://www.alibabagroup.com/en-US/investor-relations",
              "DIS": "https://thewaltdisneycompany.com/investor-relations/", "V": "https://investor.visa.com/", "MA": "https://investor.mastercard.com/", "WMT": "https://stock.walmart.com/", "PFE": "https://investors.pfizer.com/",
              "XOM": "https://investor.exxonmobil.com/", "BAC": "https://investor.bankofamerica.com/", "C": "https://www.citigroup.com/global/investors", "GS": "https://www.goldmansachs.com/investor-relations",
              "PLTR": "https://investors.palantir.com/", "COIN": "https://investor.coinbase.com/", "JNJ": "https://www.investor.jnj.com/", "PG": "https://www.pginvestor.com/", "NKE": "https://investors.nike.com/",
              "SBUX": "https://investor.starbucks.com/", "ORCL": "https://investor.oracle.com/", "UBER": "https://investor.uber.com/", "PYPL": "https://investor.pypl.com/"}


def enlace(e):
    """La página de un dato, un discurso o una reunión."""
    if e.get("quien"):
        l = (ENLACE_REUNE if e.get("reu") else ENLACE_HABLA).get(e.get("c"))
        return l or "https://news.google.com/search?" + urllib.parse.urlencode({"q": e["quien"].replace("se reúne ", "").replace("se reúnen ", ""), "hl": "es-419", "gl": "AR", "ceid": "AR:es-419"})
    if e.get("pais") == "AR":
        return "https://www.indec.gob.ar/indec/web/Nivel4-Tema-3-5-31"
    return next((l for rx, l in ENLACE_DATO if re.search(rx, e.get("original") or "")), "https://es.investing.com/economic-calendar/")


def enlace_emp(t, bolsa):
    """`bolsa`: la sigla de TradingView, NASDAQ-MU."""
    return ENLACE_EMP.get(t) or (f"https://es.tradingview.com/symbols/{bolsa}/financials-earnings/" if bolsa else "https://es.investing.com/earnings-calendar/")


def poner_enlaces(a):
    B = {d["t"]: d.get("e") for d in empresas_lista()}
    for e in [x for k in ("eventos", "indec", "fed", "fijos", "habla") for x in a.get(k) or []]:
        e["l"] = enlace(e)
    for r in a.get("resultados") or []:
        r["l"] = enlace_emp(FINNHUB_SYM[r["empresa"]], None)
    d = (a.get("res_emp") or {}).get("d") or {}
    for t in d:
        d[t] = d[t][:2] + [enlace_emp(t, B.get(t))]


def con_enlace(txt, l):
    """Texto para Telegram (HTML), con link si hay."""
    return f'<a href="{html.escape(l)}">{html.escape(txt, quote=False)}</a>' if l else html.escape(txt, quote=False)


# Temas que se repiten en el calendario oficial de la Fed. El resto lo traduce el traductor automático.
TEMAS_FED = {"economic outlook": "cómo ve la economía", "the economic outlook": "cómo ve la economía", "monetary policy": "las tasas", "economic outlook and monetary policy": "la economía y las tasas",
             "the economic outlook and monetary policy": "la economía y las tasas", "supervision and regulation": "reglas para los bancos", "bank supervision and regulation": "reglas para los bancos",
             "monetary policy and supervision and regulation": "las tasas y las reglas para los bancos", "payments": "los medios de pago", "financial stability": "la estabilidad financiera",
             "community banking": "los bancos chicos", "artificial intelligence": "la inteligencia artificial", "semiannual monetary policy report to the congress": "las tasas, ante el Congreso"}


def discurso(x, now):
    """Un discurso o una reunión del calendario, o None. De los demás miembros de la Fed, solo los que el calendario marca con peso medio o alto."""
    t = (x.get("title") or "").strip()
    try:
        f = datetime.fromisoformat(x["date"]).astimezone(timezone.utc)
    except Exception:
        return None
    for rx, pais, dicho, top, c in HABLAN:
        m = re.search(rx, t)
        if m and x.get("country") == pais and (top or x.get("impact") in ("High", "Medium")):
            return {"fecha": f.isoformat(timespec="minutes"), "quien": dicho.format(m.group(1)), "top": top, "alto": top and x.get("impact") == "High", "ap": m.group(1).split()[-1], "fed": "Fed" in dicho, "c": c}
    for rx, dicho, hora, c in ORGANISMOS:
        m = re.search(rx, t)
        if m:
            fecha = f"{x['date'][:10]}T15:00+00:00" if x.get("country") == "All" else f.isoformat(timespec="minutes")
            return {"fecha": fecha, "quien": dicho.format(*m.groups()), "top": True, "alto": False, "fed": False, "reu": True, "hora": hora, "c": c}
    return None


def botoncito(e):
    """Qué botoncito de la agenda prende un dato: la Fed, inflación y empleo, inflación argentina u otros datos de EE.UU."""
    o = e.get("original") or ""
    return ("indec" if e.get("pais") == "AR" else "fed" if re.search(r"FOMC|Fed\b|Federal Funds", o) else
            "ipc" if re.search(r"CPI|PCE|PPI|Non-Farm|Unemployment|Earnings|JOLTS|Employment", o) else "eeuu")


def discursos(ev, now):
    """Todos los de la semana. Una reunión que dura varios días va solo el primero."""
    L, vistas = [], set()
    for h in sorted((h for h in (discurso(x, now) for x in ev) if h), key=lambda h: h["fecha"]):
        k = h["quien"] if h.get("reu") else (h["quien"], h["fecha"])
        if k not in vistas:
            vistas.add(k)
            L.append(h)
    return L


def temas_fed(a, now, errors):
    """De qué habla cada uno de la Fed, según su calendario oficial. Sin tema claro, no se pone nada."""
    P = [h for h in a.get("habla") or [] if h["fed"] and not h.get("tema") and h["fecha"] > now.isoformat()]
    if not P or not _viejo(a, "habla_t", 12, now):
        return
    j = safe(lambda: json.loads(get("https://www.federalreserve.gov/json/calendar.json").decode("utf-8-sig")), errors, "calendario de la Fed")
    if j is None:
        return
    a["habla_t"] = now.isoformat(timespec="seconds")
    NY = lambda f: f - timedelta(hours=4 if horario_verano_eeuu(f.date()) else 5)
    for h in P:
        f = NY(datetime.fromisoformat(h["fecha"]))
        for e in j.get("events") or []:
            if e.get("type") not in ("Speeches", "Testimony") or e.get("month") != f"{f:%Y-%m}" or str(e.get("days")).lstrip("0") != str(f.day) or not re.search(rf"\b{re.escape(h['ap'])}\b", e.get("title") or ""):
                continue
            t = re.sub(r"\s*\(.*?\)", "", html.unescape(e.get("description") or "")).strip(" .")
            if not t or re.search(r"\b(remarks|conversation|discussion|q&a|panel)\b", t, re.I) or len(t) > 110:
                continue
            tema = TEMAS_FED.get(t.lower()) or safe(lambda: al_castellano(t), [], "")
            if tema:
                h["tema"] = tema[0].lower() + tema[1:] if tema[1:2].islower() else tema
            break


def al_castellano(t):
    r = get_json(f"https://api.mymemory.translated.net/get?q={urllib.parse.quote(t)}&langpair=en%7Ces-AR")
    es = html.unescape((r.get("responseData") or {}).get("translatedText") or "").strip()
    return es if r.get("responseStatus") == 200 and es and es.upper() != es and "MYMEMORY" not in es.upper() else None


def _viejo(a, k, horas, now):
    try:
        return now - datetime.fromisoformat(a[k]) > timedelta(hours=horas)
    except Exception:
        return True


def agenda(prev, errors):
    """Calendario económico de la semana: los datos de EE.UU. que más mueven el mercado."""
    a = dict(prev.get("agenda") or {})
    now = datetime.now(timezone.utc)

    if "habla" not in a or _viejo(a, "eventos_t", 4, now):
        ev = safe(lambda: filas(get_json("https://nfs.faireconomy.media/ff_calendar_thisweek.json")), errors, "calendario económico")
        if ev is not None:
            out = []
            for x in ev:
                if x.get("impact") != "High" or x.get("country") != "USD" or discurso(x, now):
                    continue
                try:
                    f = datetime.fromisoformat(x["date"]).astimezone(timezone.utc).isoformat(timespec="minutes")
                except Exception:
                    continue
                n, q = nombre_evento(x.get("title", ""))
                out.append({"fecha": f, "nombre": n, "que": q, "original": x.get("title"), "aprende": concepto(x.get("title", "") + " " + n),
                            "esperado": x.get("forecast") or "", "anterior": x.get("previous") or ""})
            a["eventos"] = out
            con_tema = {(h["fecha"], h["quien"]): h["tema"] for h in a.get("habla") or [] if h.get("tema")}
            a["habla"] = [{**h, **({"tema": con_tema[h["fecha"], h["quien"]]} if (h["fecha"], h["quien"]) in con_tema else {})} for h in discursos(ev, now)]
            a["eventos_t"] = now.isoformat(timespec="seconds")
            a["_ff"] = [x for x in ev if x.get("country") == "USD"]

    safe(lambda: temas_fed(a, now, errors), errors, "temas de la Fed")

    # Inflación argentina: fecha oficial del calendario del INDEC (mes actual y el que viene).
    espera_ar = any(not e.get("real") and timedelta(0) <= now - datetime.fromisoformat(e["fecha"]) < timedelta(days=3) for e in a.get("indec") or [])
    if _viejo(a, "indec_t", 0.4 if espera_ar else 12, now):
        ar_now = now.astimezone(timezone(timedelta(hours=-3)))
        out, ok = [], False
        for k in (0, 1):
            m, y = (ar_now.month - 1 + k) % 12 + 1, ar_now.year + (ar_now.month - 1 + k) // 12
            url = f"https://www.indec.gob.ar/Calendario/FiltrosCalendario/mes/{MESES[m - 1].capitalize()}-{y}/0"
            html_ = safe(lambda: get(url).decode("utf-8", "replace"), errors, "calendario INDEC")
            if html_ is None:
                continue
            ok = True
            for txt, fecha in re.findall(r"text=([^&\"']+)&dates=(\d{8}T\d{4})", html.unescape(html_)):
                txt = urllib.parse.unquote_plus(txt)
                if "precios al consumidor" not in txt.lower():
                    continue
                f = datetime.strptime(fecha, "%Y%m%dT%H%M").replace(tzinfo=timezone(timedelta(hours=-3)))
                mes = re.search(r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)", txt, re.I)
                out.append({"fecha": f.astimezone(timezone.utc).isoformat(timespec="minutes"),
                            "nombre": "Inflación de Argentina" + (f" ({mes.group(1).lower()})" if mes else ""),
                            "que": "La publica el INDEC. Mueve tasas, dólar y lo que rinden tus pesos.",
                            "original": txt, "aprende": CONCEPTO["inflacion_ar"], "esperado": "", "anterior": "", "pais": "AR", "confirmado": True})
        if ok:
            infl = safe(lambda: get_json("https://api.argentinadatos.com/v1/finanzas/indices/inflacion"), errors, "inflación anterior")
            if infl:
                for e in out:
                    mes = re.search(r"\((\w+)\)", e["nombre"])
                    f = datetime.fromisoformat(e["fecha"])
                    n = MESES.index(mes.group(1)) + 1 if mes and mes.group(1) in MESES else 0
                    ref = f"{f.year - (n > f.month)}-{n:02d}"
                    ya = infl[-1]["fecha"][:7] == ref and f <= now
                    if ya:
                        e["real"] = f"{infl[-1]['valor']}%".replace(".", ",")
                    e["anterior"] = f"{infl[-2 if ya else -1]['valor']}%".replace(".", ",")
            a["indec"] = sorted({e["fecha"]: e for e in out}.values(), key=lambda e: e["fecha"])
            a["indec_t"] = now.isoformat(timespec="seconds")

    # Decisiones de tasas de la Fed: calendario oficial (se anuncian el último día de la reunión, 14 h de Nueva York).
    if _viejo(a, "fed_t", 24, now):
        pag = safe(lambda: get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm").decode("utf-8", "replace"), errors, "calendario de la Fed")
        if pag:
            out = []
            for bloque in re.split(r"(?=\b20\d\d FOMC Meetings)", pag)[1:]:
                anio = int(bloque[:4])
                for mes, dias in re.findall(r"fomc-meeting__month[^>]*><strong>([A-Za-z/]+)</strong>.*?fomc-meeting__date[^>]*>([\d\-–]+)", bloque, re.S):
                    try:
                        m = MESES_EN.index(mes.split("/")[-1][:3].lower()) + 1
                        d = int(re.split(r"[-–]", dias)[-1])
                        if "/" in mes and int(re.split(r"[-–]", dias)[-1]) < int(re.split(r"[-–]", dias)[0]):
                            pass
                        dia = date(anio, m, d)
                    except Exception:
                        continue
                    hora_ar = 15 if horario_verano_eeuu(dia) else 16
                    f = datetime(anio, m, d, hora_ar, 0, tzinfo=timezone(timedelta(hours=-3)))
                    if now - timedelta(days=3) <= f.astimezone(timezone.utc) <= now + timedelta(days=75):
                        out.append({"fecha": f.astimezone(timezone.utc).isoformat(timespec="minutes"),
                                    "nombre": "Decisión de tasas de la Fed",
                                    "que": "La Reserva Federal de EE.UU. anuncia si sube, baja o mantiene la tasa. Es lo que más mueve a las acciones, al Bitcoin y al dólar.",
                                    "original": "FOMC", "aprende": CONCEPTO["fed"], "esperado": "", "anterior": "", "pais": "US", "confirmado": True})
            a["fed"] = out
            a["fed_t"] = now.isoformat(timespec="seconds")

    # Resultados de Google y Nvidia: período estimado por cómo presentaron otros años (la fecha exacta se anuncia semanas antes).
    hoy = now.date()
    res = []
    for emp, vent in RESULTADOS_EST.items():
        for anio in (hoy.year, hoy.year + 1):
            elegido = None
            for mes, txt, d1, d2 in vent:
                desde, hasta = date(anio, mes, d1), date(anio, mes, min(d2, 28 if mes == 2 else d2))
                if hasta >= hoy:
                    elegido = {"empresa": emp, "cuando": f"{txt} de {anio}", "desde": desde.isoformat(), "hasta": hasta.isoformat()}
                    break
            if elegido:
                res.append(elegido)
                break
    a["resultados"] = resultados_empresas(a, res, now, errors)
    safe(lambda: resultados_todas(a, now, errors), errors, "resultados de todas")
    safe(lambda: ganaron(a, now, errors), errors, "lo que ganó cada empresa")
    a.pop("resultados_t", None)
    safe(lambda: decision_fed(a, now, errors), errors, "decisión de la Fed")
    seguimiento(a, now, errors)
    resultados_reales(a, now, errors)
    a["fijos"] = safe(lambda: proximos_bls(a, now), errors, "próximos datos") or []
    for e in (a.get("eventos") or []) + (a.get("indec") or []) + (a.get("fed") or []) + a["fijos"]:
        e["c"] = botoncito(e)
    safe(lambda: poner_dio(a, now), errors, "lo que dio cada dato")
    safe(lambda: poner_enlaces(a), errors, "links de la agenda")
    return a


def proximos_bls(a, now):
    """La próxima inflación y el próximo empleo de EE.UU., que tienen fecha oficial todo el año. El calendario trae solo la semana en curso: sin esto, el aviso de 2 días antes faltaría los domingos y lunes."""
    L = []
    for k, tit in (("cpi", "CPI m/m"), ("nfp", "Non-Farm Employment Change")):
        f = next((f for f, _ in BLS_2027[k] if f >= now.date().isoformat()), None)
        if f and date.fromisoformat(f) <= now.date() + timedelta(days=45) and not any(e["fecha"][:10] == f and re.search(FF_TITULO[k], e.get("original") or "") for e in a.get("eventos") or []):
            n, q = nombre_evento(tit)
            L.append({"fecha": f"{f}T{12 if horario_verano_eeuu(date.fromisoformat(f)) else 13}:30+00:00", "nombre": n, "que": q, "original": tit, "aprende": "", "esperado": "", "anterior": ""})
    return L


# Google y Nvidia: fecha, esperado y lo que dio (Finnhub, con la clave gratis del secret FINNHUB_KEY).
FINNHUB_SYM = {"Google": "GOOGL", "Nvidia": "NVDA"}


def finnhub(ruta):
    """La clave va en un encabezado, nunca en la dirección: los errores se publican en data.json y no deben mostrarla."""
    req = urllib.request.Request("https://finnhub.io/api/v1/" + ruta, headers={**UA, "X-Finnhub-Token": FINNHUB_KEY})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def resultados_todas(a, now, errors):
    """Qué día presenta resultados cada empresa de Análisis, en las próximas 4 semanas: {sigla: [fecha, "bmo" (antes de la apertura) | "amc" (después del cierre) | ""]}.
    Se baja el calendario entero, así nadie puede saber cuáles le interesan a cada persona."""
    r = dict(a.get("res_emp") or {})
    if not FINNHUB_KEY or not _viejo(r, "t", 12, now):
        return
    de = {d["t"].replace("-", "."): d["t"] for d in empresas_lista()}
    hoy, dias, bien = now.date(), {}, 0
    for i in range(0, 28, 4):  # de a 4 días: cada pedido trae como mucho 1.500 filas
        j = safe(lambda: finnhub(f"calendar/earnings?from={hoy + timedelta(days=i)}&to={hoy + timedelta(days=i + 3)}"), errors, "Finnhub calendario")
        filas_ = (j or {}).get("earningsCalendar")
        bien += filas_ is not None
        for x in filas_ or []:
            t = de.get(x.get("symbol") or "")
            if t and re.fullmatch(r"\d{4}-\d\d-\d\d", x.get("date") or "") and x.get("epsActual") is None and x["date"] < dias.get(t, ["9999"])[0]:
                dias[t] = [x["date"], x["hour"] if x.get("hour") in ("bmo", "amc") else ""]
    if bien == 7:  # con un pedido caído quedan las fechas anteriores
        a["res_emp"] = {**(a.get("res_emp") or {}), "t": now.isoformat(timespec="seconds"), "d": dict(sorted(dias.items(), key=lambda x: (x[1][0], x[0])))}


def ganaron(a, now, errors):
    """Cuánto ganó por acción cada empresa que presentó ayer u hoy: res_emp["s"] = {sigla: [fecha, esperado, lo que dio, cuándo se supo]}. También son todas, sin decir cuáles sigue cada uno."""
    r = dict(a.get("res_emp") or {})
    if not FINNHUB_KEY or not _viejo(r, "st", 0.4, now):
        return
    de, ayer = {d["t"].replace("-", "."): d["t"] for d in empresas_lista()}, now.date() - timedelta(days=1)
    j = safe(lambda: finnhub(f"calendar/earnings?from={ayer}&to={now.date()}"), errors, "Finnhub resultados")
    if not j or j.get("earningsCalendar") is None:
        return
    antes = r.get("s") or {}
    s = {t: x for t, x in antes.items() if x[0] >= (ayer - timedelta(days=2)).isoformat()}
    ts = lambda t, f: antes[t][3] if t in antes and antes[t][0] == f else now.isoformat(timespec="seconds")
    for x in j["earningsCalendar"]:
        t = de.get(x.get("symbol") or "")
        if t and isinstance(x.get("epsActual"), (int, float)) and re.fullmatch(r"\d{4}-\d\d-\d\d", x.get("date") or ""):
            s[t] = [x["date"], x["epsEstimate"] if isinstance(x.get("epsEstimate"), (int, float)) else None, x["epsActual"], ts(t, x["date"])]
    for x in a.get("resultados") or []:  # Google y Nvidia tienen su propio pedido
        if x.get("real") is not None and (x.get("fecha") or "") >= ayer.isoformat():
            t = FINNHUB_SYM[x["empresa"]]
            s.setdefault(t, [x["fecha"], x.get("esp"), x["real"], ts(t, x["fecha"])])
    r["d"] = {t: x for t, x in (r.get("d") or {}).items() if not (t in s and s[t][0] >= x[0])}  # ya presentó: sale de lo que viene
    a["res_emp"] = {**r, "s": dict(sorted(s.items())), "st": now.isoformat(timespec="seconds")}


def resultados_empresas(a, estimados, now, errors):
    """Mejora los períodos estimados con los datos de Finnhub. Sin clave o si falla, quedan los estimados."""
    if not FINNHUB_KEY:
        return estimados
    fh = dict(a.get("fh") or {})
    hoy = now.date()
    # Cada 6 h; cerca del día de la presentación, cada 25 min hasta que esté el resultado.
    cerca = any(x["fecha"] and abs((date.fromisoformat(x["fecha"]) - hoy).days) <= 1 and x["real"] is None for v in (fh.get("cal") or {}).values() for x in v)
    if _viejo(fh, "t", 0.4 if cerca or not any((fh.get("cal") or {}).values()) else 6, now):
        cal, ant = dict(fh.get("cal") or {}), dict(fh.get("ant") or {})
        for emp, sym in FINNHUB_SYM.items():
            j = safe(lambda: finnhub(f"calendar/earnings?symbol={sym}&from={hoy - timedelta(days=12)}&to={hoy + timedelta(days=120)}"), errors, f"Finnhub {emp}")
            if j is not None:
                cal[emp] = sorted(({"fecha": x["date"], "hora": x.get("hour") or "", "esp": x.get("epsEstimate"), "real": x.get("epsActual"),
                                    "v_esp": x.get("revenueEstimate"), "v_real": x.get("revenueActual")}
                                   for x in j.get("earningsCalendar") or [] if x.get("date") and x.get("symbol") == sym), key=lambda x: x["fecha"])
            h = safe(lambda: finnhub(f"stock/earnings?symbol={sym}"), errors, f"Finnhub {emp} (anterior)")
            h = sorted((x for x in h or [] if x.get("actual") is not None and x.get("period")), key=lambda x: x["period"])
            if h:
                ant[emp] = {"real": h[-1]["actual"], "esp": h[-1].get("estimate"), "periodo": h[-1]["period"]}
        fh = {"cal": cal, "ant": ant, "t": now.isoformat(timespec="seconds")}
    a["fh"] = fh
    out = []
    for r in estimados:
        emp = r["empresa"]
        xs = (fh.get("cal") or {}).get(emp) or []
        salio = [x for x in xs if x["real"] is not None and (hoy - date.fromisoformat(x["fecha"])).days <= 10][-1:]
        prox = [x for x in xs if x["real"] is None and date.fromisoformat(x["fecha"]) >= hoy - timedelta(days=2)][:1]
        for x in salio + prox:
            f = date.fromisoformat(x["fecha"])
            out.append({"empresa": emp, "cuando": f"{f.day} de {MESES[f.month - 1]}", "desde": x["fecha"], "hasta": x["fecha"], **x,
                        **({"ant": fh["ant"][emp]} if x["real"] is None and (fh.get("ant") or {}).get(emp) else {})})
        if not prox and not (salio and r["desde"] <= hoy.isoformat()):  # sin fecha en Finnhub: queda la estimada
            out.append({**r, **({"ant": fh["ant"][emp]} if (fh.get("ant") or {}).get(emp) else {})})
    return sorted(out, key=lambda r: r["desde"])


# Cuánto dio cada dato: FRED (Reserva Federal de St. Louis). Serie y cómo leerla:
# var = cambio % contra el período anterior; anual = contra 12 meses antes; nivel = tal cual; dif = diferencia.
FRED_SERIES = [
    (r"^Core PCE Price Index m/m", "PCEPILFE", "var", "%"),
    (r"^PCE Price Index m/m", "PCEPI", "var", "%"),
    (r"GDP q/q", "A191RL1Q225SBEA", "nivel", "%"),
    (r"^Core PPI m/m", "PPIFES", "var", "%"),
    (r"^PPI m/m", "PPIFIS", "var", "%"),
    (r"^Core Retail Sales m/m", "RSFSXMV", "var", "%"),
    (r"^Retail Sales m/m", "RSAFS", "var", "%"),
    (r"^Core CPI m/m", "CPILFESL", "var", "%"),
    (r"^CPI m/m", "CPIAUCSL", "var", "%"),
    (r"^Core CPI y/y", "CPILFENS", "anual", "%"),
    (r"^CPI y/y", "CPIAUCNS", "anual", "%"),
    (r"^Unemployment Rate", "UNRATE", "nivel", "%"),
    (r"^Average Hourly Earnings m/m", "CES0500000003", "var", "%"),
    (r"^Non-Farm Employment Change", "PAYEMS", "dif", "K"),
    (r"^Unemployment Claims", "ICSA", "miles", "K"),
    (r"^JOLTS Job Openings", "JTSJOL", "millones", "M"),
]


def fred_dato(serie, modo, desde, errors):
    """Último valor de la serie, solo si FRED la actualizó después de `desde` (si no, todavía es el dato viejo)."""
    pag = safe(lambda: get(f"https://fred.stlouisfed.org/series/{serie}").decode("utf-8", "replace"), errors, f"FRED {serie}")
    m = re.search(r'title="([A-Z][a-z]{2} \d{1,2}, \d{4} \d{1,2}:\d{2} [AP]M) (C[SD]T)"', pag or "")
    if not m:
        return None
    act = datetime.strptime(m.group(1), "%b %d, %Y %I:%M %p").replace(tzinfo=timezone(timedelta(hours=-6 if m.group(2) == "CST" else -5)))
    if act < desde:
        return None
    ini = (desde - timedelta(days=500)).date().isoformat()
    csv = safe(lambda: get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}&cosd={ini}").decode("utf-8"), errors, f"FRED {serie}")
    try:
        filas = [x.split(",") for x in (csv or "").strip().splitlines()[1:]]
        d = {f: float(v) for f, v in filas if re.fullmatch(r"-?[\d.]+", v)}
        fs = sorted(d)
        u = fs[-1]
        if modo == "var":
            x = round((d[u] / d[fs[-2]] - 1) * 100, 1)
        elif modo == "anual":
            x = round((d[u] / d[f"{int(u[:4]) - 1}{u[4:]}"] - 1) * 100, 1)
        elif modo == "dif":
            x = round(d[u] - d[fs[-2]])
        else:
            x = {"nivel": round(d[u], 1), "miles": round(d[u] / 1000), "millones": round(d[u] / 1000, 2)}[modo]
        return x + 0  # evita -0.0
    except Exception as e:
        errors.append(f"FRED {serie}: {e}")
        return None


def resultados_reales(a, now, errors):
    """Para cada dato que ya salió (últimos 4 días), busca cuánto dio. Lo guarda una sola vez."""
    rs = {k: v for k, v in (a.get("reales") or {}).items() if k[:10] >= (now - timedelta(days=10)).date().isoformat()}
    pend = []
    for e in a.get("eventos") or []:
        f = datetime.fromisoformat(e["fecha"])
        s = next((x for x in FRED_SERIES if re.search(x[0], e.get("original") or "")), None)
        if s and f"{e['fecha']}|{e['original']}" not in rs and now - timedelta(days=4) < f <= now:
            pend.append((e, f, s))
    if pend and _viejo(a, "reales_t", 0.15, now):
        for e, f, (_, serie, modo, unidad) in pend:
            x = fred_dato(serie, modo, f, errors)
            if x is not None:
                rs[f"{e['fecha']}|{e['original']}"] = f"{0.0 if x == 0 else x}{unidad}" if unidad == "%" else f"{x}{unidad}"
        a["reales_t"] = now.isoformat(timespec="seconds")
    a["reales"] = rs


DE_PESO = re.compile(r"^(CPI m/m|Non-Farm Employment Change|Federal Funds Rate|FOMC)$")


def fraccion(t):
    """'4-1/4' → 4.25. Así escribe la Fed la tasa."""
    m = re.fullmatch(r"(?:(\d+)\D)?(\d)/(\d)|(\d+)", t.strip())
    return int(m[4]) if m[4] else int(m[1] or 0) + int(m[2]) / int(m[3])


def decision_fed(a, now, errors):
    """Qué decidió la Fed, según su comunicado oficial, que sale a la hora exacta. Se busca hasta encontrarlo, una vez por reunión."""
    for e in a.get("fed") or []:
        f = datetime.fromisoformat(e["fecha"])
        dia = f.date().isoformat()
        if not f <= now < f + timedelta(days=3) or (a.get("fed_dijo") or {}).get("fecha") == dia:
            continue
        pag = safe(lambda: get(f"https://www.federalreserve.gov/newsevents/pressreleases/monetary{dia.replace('-', '')}a.htm").decode("utf-8", "replace"), [] if now - f < timedelta(hours=2) else errors, "comunicado de la Fed")
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", pag or "")))
        m = re.search(r"decided to (\w+) the target range for the federal funds rate (?:by [^ ]+ (?:of a )?percentage points?,? )?(?:at|to) ([^ ]+) to ([^ ]+) percent", t)
        if m:
            v = "subió" if m[1] in ("raise", "increase") else "bajó" if m[1] in ("lower", "reduce", "decrease", "cut") else "dejó igual"
            a["fed_dijo"] = {"fecha": dia, "v": v, "desde": fraccion(m[2]), "hasta": fraccion(m[3])}
            for x in a.get("eventos") or []:
                if x["fecha"][:10] == dia and x.get("original") == "Federal Funds Rate":
                    a.setdefault("reales", {})[f"{x['fecha']}|{x['original']}"] = f"{a['fed_dijo']['hasta']:.2f}%"


def cifra(t):
    """'0.3%' → '0,3%' · '226K' → '226 mil' · '7.71M' → '7,71 millones'."""
    t = str(t or "").strip().replace(".", ",")
    return re.sub(r"(?<=\d)[KMB]$", lambda m: {"K": " mil", "M": " millones", "B": " mil millones"}[m[0]], t)


def numero(t):
    m = re.search(r"-?\d+(\.\d+)?", str(t or "").replace(",", "."))
    return float(m[0]) if m else None


def poner_dio(a, now):
    """A cada dato que ya salió le anota cuánto dio (y lo esperado, si se sabía). Lo usan los avisos, el resumen y la pantallita del bot."""
    s, dijo, T = a.get("seg") or {}, a.get("fed_dijo") or {}, a.get("dio_t") or {}
    a["dio_t"] = T = {k: v for k, v in T.items() if v > (now - timedelta(days=10)).isoformat()}  # cuándo se supo: así va en un solo resumen
    for e in (a.get("eventos") or []) + (a.get("indec") or []) + (a.get("fed") or []) + (a.get("fijos") or []):
        o, dia = e.get("original") or "", e["fecha"][:10]
        k = next((k for k, rx in FF_TITULO.items() if re.search(rx, o)), None)
        v = (s.get(k) or {}).get(next((m for f, m in (s.get("fechas") or {}).get(k) or [] if f == dia), None)) if k else None
        real = f"{v}{'%' if k == 'cpi' else 'K'}" if v is not None else e.get("real") or (a.get("reales") or {}).get(f"{e['fecha']}|{o}")
        e.pop("dio", None), e.pop("paso", None), e.pop("dio_t", None)
        if o in ("Federal Funds Rate", "FOMC"):
            real = f"{dijo['hasta']:.2f}%" if dijo.get("fecha") == dia else None
            if real:
                e["paso"] = "La Fed " + ("dejó igual la tasa" if dijo["v"] == "dejó igual" else dijo["v"] + " la tasa")
        if real and datetime.fromisoformat(e["fecha"]) <= now:
            e["dio"] = cifra(real)
            e["dio_t"] = T.setdefault(f"{e['fecha']} {e['nombre']}", now.isoformat(timespec="seconds"))
        if k and not e.get("esperado"):
            e["esperado"] = (s.get("esperados") or {}).get(f"{k}:{dia}") or ""


def dice_dato(e):
    """'Inflación de EE.UU.: dio 0,3% · se esperaba 0,2%', o '… · antes 0,2%' si nadie publica lo esperado. Es HTML."""
    esp, ant = cifra(e.get("esperado")), cifra(e.get("anterior"))
    return con_enlace(e.get("paso") or e["nombre"], e.get("l")) + (": " if e.get("paso") else ": dio ") + f"<b>{html.escape(e['dio'])}</b>" + html.escape(f" · se esperaba {esp}" if esp else f" · antes {ant}" if ant else "")


def sorpresa(e):
    """Si salió más o menos de lo esperado, y qué suele pasar cuando es inflación o la tasa."""
    r, x = numero(e["dio"]), numero(e.get("esperado"))
    if r is None or x is None:
        return ""
    if r == x:
        return "Igual a lo esperado"
    if re.search(r"CPI|PCE|PPI|Federal Funds", e.get("original") or ""):
        return "🔻 Más de lo esperado: suele pesar en acciones y Bitcoin" if r > x else "🟢 Menos de lo esperado: suele ayudar a acciones y Bitcoin"
    return "Más de lo esperado" if r > x else "Menos de lo esperado"


# Noticias que solo cuentan el número de un dato: ese número va en la agenda, así que no se repite en Noticias.
CUENTA = ((r"CPI|PCE", r"\bcpi\b|\bpce\b|consumer prices?|inflation|inflaci[oó]n"), (r"PPI", r"\bppi\b|producer prices?|wholesale|precios mayoristas|precios al productor"),
          (r"Non-Farm|Unemployment Rate|Earnings", r"payrolls?|jobs report|unemployment|n[oó]minas|empleos?\b|desempleo"), (r"Claims", r"jobless|unemployment claims|(pedidos|solicitudes|subsidios).*desempleo"),
          (r"GDP", r"\bgdp\b|\bpbi\b|\bpib\b|economy (grew|grows|expand)"), (r"Retail Sales", r"retail sales|ventas minoristas"), (r"JOLTS", r"jolts|job openings|vacantes"),
          (r"Federal Funds|^FOMC$", r"(\bfed\b|federal reserve|reserva federal).*\b(raises?|cuts?|lowers?|holds?|keeps?|leaves|hikes?|sube|subi[oó]|baja|baj[oó]|recort|mantiene|mantuvo|dej[oó])"))
SIN_NUMERO = re.compile(r"stocks?|shares|acciones|bolsas?\b|wall street|nasdaq|s&p|bitcoin|crypto|cripto|bonds?\b|bonos|yields?|d[oó]lar|dollar|oro\b|gold|trump|\bwhy\b|por qu[eé]|qu[eé] (significa|esperar)|what", re.I)


def marcar_datos(L, a):
    """Le anota a cada noticia qué botoncito de la agenda ya dio ese número. Las que cuentan cómo reaccionó el mercado quedan."""
    ya = [(datetime.fromisoformat(e["fecha"]), e) for e in todos_eventos(a) if e.get("dio")]
    for i in L:
        t = f"{i.get('titulo') or ''} | {i.get('titulo_en') or ''}"
        if i.get("grupo") not in ("Mundo", "Argentina") or SIN_NUMERO.search(t):
            continue
        try:
            f = datetime.fromisoformat(i["fecha"])
        except (KeyError, TypeError, ValueError):
            continue
        for cuando, e in ya:
            ar = e.get("pais") == "AR"
            rx = r"inflaci[oó]n|\bipc\b" if ar else next((y for x, y in CUENTA if re.search(x, e.get("original") or "")), None)
            if rx and ar == (i["grupo"] == "Argentina") and timedelta(0) <= f - cuando <= timedelta(hours=36) and re.search(rx, t, re.I) and (re.search(r"\d", t) or "Fed" in (e.get("paso") or "")):
                i["dato"] = e.get("c") or botoncito(e)
                break


# ---------- Los 4 datos que sigo: fecha, expectativa del mercado y resultado real ----------
# Fechas oficiales de la BLS para 2027 (bls.gov/schedule/2027, actualizado el 9/11/2026). Hora: 8:30 de Nueva York.
BLS_2027 = {
    "cpi": [("2027-01-13", "2026-12"), ("2027-02-11", "2027-01"), ("2027-03-10", "2027-02"), ("2027-04-13", "2027-03"),
            ("2027-05-12", "2027-04"), ("2027-06-10", "2027-05"), ("2027-07-14", "2027-06"), ("2027-08-11", "2027-07"),
            ("2027-09-14", "2027-08"), ("2027-10-14", "2027-09"), ("2027-11-10", "2027-10"), ("2027-12-10", "2027-11")],
    "nfp": [("2027-01-08", "2026-12"), ("2027-02-05", "2027-01"), ("2027-03-05", "2027-02"), ("2027-04-02", "2027-03"),
            ("2027-05-07", "2027-04"), ("2027-06-04", "2027-05"), ("2027-07-02", "2027-06"), ("2027-08-06", "2027-07"),
            ("2027-09-03", "2027-08"), ("2027-10-08", "2027-09"), ("2027-11-05", "2027-10"), ("2027-12-03", "2027-11")],
}
FF_TITULO = {"cpi": r"^CPI m/m$", "nfp": r"^Non-Farm Employment Change$"}


def _bls_serie(sid, errors):
    j = safe(lambda: get_json(f"https://api.bls.gov/publicAPI/v2/timeseries/data/{sid}"), errors, "datos de la BLS")
    try:
        d = j["Results"]["series"][0]["data"]
        return {f"{x['year']}-{x['period'][1:]}": float(x["value"]) for x in d
                if x["period"].startswith("M") and x["period"] != "M13" and re.fullmatch(r"-?[\d.]+", x.get("value", ""))}  # meses sin dato vienen con "-"
    except Exception:
        return None


def seguimiento(a, now, errors):
    s = dict(a.get("seg") or {})
    esp = dict(s.get("esperados") or {})
    # 1) Expectativas: ForexFactory las publica la semana del dato. Las guardo para compararlas después con el real.
    for x in a.get("_ff") or []:
        for k, rx in FF_TITULO.items():
            if re.search(rx, x.get("title", "")) and x.get("forecast"):
                esp[f"{k}:{x['date'][:10]}"] = x["forecast"]
    s["esperados"] = esp
    # 2) Resultados reales (API oficial de la BLS). Cada 6 h; el día del dato, cada 30 min.
    hoy = now.date().isoformat()
    dia_dato = any(f == hoy for v in BLS_2027.values() for f, _ in v)
    if _viejo(s, "bls_t", 0.5 if dia_dato else 6, now):
        cpi = _bls_serie("CUSR0000SA0", errors)
        nfp = _bls_serie("CES0000000001", errors)
        if cpi:
            s["cpi"] = {m: round((v / cpi[_mes_ant(m)] - 1) * 100, 1) for m, v in cpi.items() if _mes_ant(m) in cpi}
        if nfp:
            s["nfp"] = {m: int(round(v - nfp[_mes_ant(m)])) for m, v in nfp.items() if _mes_ant(m) in nfp}
        s["bls_t"] = now.isoformat(timespec="seconds")
    # 3) Tasa de la Fed (Reserva Federal de Nueva York)
    if _viejo(s, "fed_t", 6, now):
        r = safe(lambda: get_json("https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json"), errors, "tasa de la Fed")
        try:
            x = r["refRates"][0]
            s["tasa"] = {"desde": x["targetRateFrom"], "hasta": x["targetRateTo"], "fecha": x["effectiveDate"]}
        except Exception:
            pass
        s["fed_t"] = now.isoformat(timespec="seconds")
    dijo = a.get("fed_dijo") or {}
    if dijo and (s.get("tasa") or {}).get("fecha", "") <= dijo["fecha"]:  # la tasa nueva rige desde el día siguiente: hasta que figure, vale la del comunicado
        s["tasa"] = {"desde": dijo["desde"], "hasta": dijo["hasta"], "fecha": (date.fromisoformat(dijo["fecha"]) + timedelta(days=1)).isoformat()}
    s["fechas"] = BLS_2027
    a["seg"] = s
    a.pop("_ff", None)


def _mes_ant(m):
    y, mm = int(m[:4]), int(m[5:])
    return f"{y - 1}-12" if mm == 1 else f"{y}-{mm - 1:02d}"


MESES_EN = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def horario_verano_eeuu(d):
    """EE.UU. usa horario de verano del 2.º domingo de marzo al 1.er domingo de noviembre."""
    def domingo(anio, mes, n):
        x = date(anio, mes, 1)
        x += timedelta(days=(6 - x.weekday()) % 7)
        return x + timedelta(weeks=n - 1)
    return domingo(d.year, 3, 2) <= d < domingo(d.year, 11, 1)


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
RESULTADOS_EST = {
    "Google": [(2, "principios de febrero", 1, 10), (4, "fines de abril", 20, 30), (7, "fines de julio", 20, 31), (10, "fines de octubre", 20, 31)],
    "Nvidia": [(2, "fines de febrero", 18, 28), (5, "fines de mayo", 18, 31), (8, "fines de agosto", 18, 31), (11, "mediados o fines de noviembre", 12, 26)],
}


def todos_eventos(a):
    ev = (a.get("eventos") or []) + (a.get("indec") or []) + (a.get("fijos") or [])
    for f in a.get("fed") or []:  # si el calendario de la semana ya trae la decisión de la Fed, no repetirla
        if not any(e["fecha"][:10] == f["fecha"][:10] and re.search(r"tasa|fed", e["nombre"], re.I) for e in ev):
            ev.append(f)
    vistos, out = set(), []
    for e in sorted(ev, key=lambda e: e["fecha"]):
        if (e["fecha"], e["nombre"]) not in vistos:
            vistos.add((e["fecha"], e["nombre"]))
            out.append(e)
    return out


INGLES = re.compile(r"\b(the|and|to|of|in|on|for|with|as|after|says|is|are|its|it's|from|over|could|will|amid|ahead|stocks?|raises|cuts|hits|rates|again|shares|by|at)\b", re.I)
ESPANOL = re.compile(r"\b(de|la|el|los|las|en|y|que|por|con|del|una|un|se|para|al)\b", re.I)


def es_ingles(t):
    return bool(INGLES.search(t)) and not re.search(r"[áéíóúñ¿¡]", t, re.I) and len(ESPANOL.findall(t)) < 2


def traducir(items, state, errors):
    """Pasa al castellano los títulos en inglés de las noticias importantes (traductor automático MyMemory).
    Guarda el original en titulo_en. Lo ya traducido queda guardado para no pedirlo de nuevo."""
    cache = state.setdefault("trad", {})
    pend = []
    for i in items:
        if i.get("titulo_en") or not i.get("nivel"):
            continue
        t = i["titulo"]
        if not es_ingles(t):
            continue
        k = hashlib.md5(t.encode()).hexdigest()[:12]
        es = elegir.fiel(t, cache[k]) if k in cache else None
        if es:
            i["titulo_en"], i["titulo"] = t, es
        else:
            pend.append((i, t, k))

    def uno(x):
        i, t, k = x
        q = urllib.parse.quote(t[:450])
        r = get_json(f"https://api.mymemory.translated.net/get?q={q}&langpair=en%7Ces-AR")
        es = html.unescape((r.get("responseData") or {}).get("translatedText") or "")
        if r.get("responseStatus") != 200 or not es or es.upper() == es or "MYMEMORY" in es.upper():
            return None
        es = elegir.fiel(t, es)
        return es and (i, t, k, es)

    fallas = 0
    with ThreadPoolExecutor(4) as ex:
        for res in ex.map(lambda x: safe(lambda: uno(x), [], ""), pend[:40]):
            if not res:
                fallas += 1
                continue
            i, t, k, es = res
            cache[k] = es
            i["titulo_en"], i["titulo"] = t, es
    if fallas and fallas == len(pend[:40]):
        errors.append("traductor: no respondió (las noticias quedan en inglés)")
    state["trad"] = dict(list(cache.items())[-500:])


# ---------------------------------------------------------------- Análisis con IA (opcional)
# Si hay clave de Anthropic (secret ANTHROPIC_API_KEY), Claude Haiku escribe un análisis dirigido de cada noticia
# importante nueva. Topes: IA_TOPE_USD por mes (default 2) y IA_MAX_DIA análisis por día. Si no hay clave, se
# acaba el saldo, falla o se llega al tope, quedan los análisis por reglas.
IA_MODELO = "claude-haiku-5-5"
IA_PRECIO_IN, IA_PRECIO_OUT = 0.10 / 1e6, 0.50 / 1e6  # US$ por token (precios de la API para Haiku 5.5)
IA_SISTEMA = """Sos un analista financiero que le explica a un inversor argentino que está aprendiendo cómo una noticia puede afectar SUS inversiones.
Sus inversiones: CEDEARs de Google (GOOGL) y de Nvidia (NVDA) en IOL; el token rNVDA en Bitget, que sigue el precio de Nvidia; Bitcoin; y efectivo en pesos y en dólares.

Para cada noticia escribí un análisis de 2 o 3 oraciones, en castellano rioplatense simple:
- Específico de ESTA noticia: qué pasó, a quién afecta y por qué camino (por ejemplo: Nvidia deja de vender chips a China, China es una parte grande de sus ventas, menos ingresos, presión sobre el precio de la acción y de su CEDEAR).
- Nombrá qué inversión suya se ve afectada y en qué dirección probable. Si no afecta a ninguna en forma directa, decilo y explicá el efecto indirecto si lo hay (dólar, tasas, humor del mercado).
- Usá "puede" o "suele": no prometas nada. No recomiendes comprar ni vender.
- No inventes datos que no estén en el título o el resumen.
- Explicá en palabras simples cualquier término técnico.

impacto: "+" si es probablemente positiva para sus inversiones, "-" si es probablemente negativa, "?" si es incierta, mixta o casi no las afecta."""
IA_ESQUEMA = {
    "type": "object",
    "properties": {"analisis": {"type": "array", "items": {
        "type": "object",
        "properties": {"id": {"type": "integer"}, "analisis": {"type": "string"}, "impacto": {"type": "string", "enum": ["+", "-", "?"]}},
        "required": ["id", "analisis", "impacto"], "additionalProperties": False}}},
    "required": ["analisis"], "additionalProperties": False,
}


def ia_analizar(items, state, errors):
    ia = state.setdefault("ia", {})
    cache = state.setdefault("ia_cache", {})
    ar = datetime.now(timezone(timedelta(hours=-3)))
    mes, hoy = ar.strftime("%Y-%m"), ar.date().isoformat()
    if ia.get("mes") != mes:
        ia.update(mes=mes, usd=0.0)
    if ia.get("dia") != hoy:
        ia.update(dia=hoy, n_dia=0)
    clave = lambda i: hashlib.md5(i["link"].encode()).hexdigest()[:12]

    # Lo ya analizado se reusa (cada noticia se analiza una sola vez).
    for i in items:
        c = cache.get(clave(i))
        if c and i.get("nivel"):
            i["por_que"], i["impacto"], i["ia"] = c["a"], c["i"], True

    tope = float(os.environ.get("IA_TOPE_USD") or 2)
    max_dia = int(os.environ.get("IA_MAX_DIA") or 40)
    ia["tope"] = tope
    if not os.environ.get("ANTHROPIC_API_KEY"):
        ia["estado"] = "sin clave"
        return
    if ia["usd"] >= tope:
        ia["estado"] = "tope del mes alcanzado"
        return
    pend = [i for i in sorted(items, key=lambda i: -(i.get("nivel") or 0)) if i.get("nivel", 0) >= 2 and not i.get("ia")]
    pend = pend[:max(0, min(15, max_dia - ia["n_dia"]))]
    if not pend:
        ia["estado"] = "al día" if ia["n_dia"] < max_dia else "tope del día alcanzado"
        return
    try:
        import anthropic
    except ImportError:
        ia["estado"] = "falta instalar la librería"
        return

    texto = "\n\n".join(
        f"id {k}\nTítulo: {i.get('titulo_en') or i['titulo']}\nResumen: {i.get('resumen') or '(sin resumen)'}\nFuente: {i['fuente']}"
        for k, i in enumerate(pend))
    try:
        client = anthropic.Anthropic(timeout=60.0, max_retries=1)
        r = client.messages.create(
            model=IA_MODELO,
            max_tokens=4000,
            thinking={"type": "disabled"},
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": IA_ESQUEMA}},
            system=IA_SISTEMA,
            messages=[{"role": "user", "content": "Noticias:\n\n" + texto}],
        )
    except anthropic.AuthenticationError:
        errors.append("IA: la clave de Anthropic no es válida")
        ia["estado"] = "clave inválida"
        return
    except anthropic.APIStatusError as e:
        msg = str(getattr(e, "message", e))
        ia["estado"] = "sin saldo" if "credit" in msg.lower() else f"error {e.status_code}"
        errors.append(f"IA: {ia['estado']} ({msg[:120]})")
        return
    except anthropic.APIConnectionError:
        errors.append("IA: no se pudo conectar")
        ia["estado"] = "sin conexión"
        return

    u = r.usage
    ia["usd"] = round(ia["usd"] + u.input_tokens * IA_PRECIO_IN + u.output_tokens * IA_PRECIO_OUT, 5)
    if r.stop_reason != "end_turn":
        errors.append(f"IA: respuesta incompleta ({r.stop_reason})")
        ia["estado"] = "respuesta incompleta"
        return
    try:
        res = json.loads(next(b.text for b in r.content if b.type == "text"))["analisis"]
    except Exception:
        errors.append("IA: respuesta ilegible")
        return
    hechos = 0
    for x in res:
        k = x.get("id")
        if not isinstance(k, int) or not 0 <= k < len(pend) or not (x.get("analisis") or "").strip():
            continue
        i = pend[k]
        i["por_que"], i["impacto"], i["ia"] = x["analisis"].strip(), x["impacto"], True
        cache[clave(i)] = {"a": i["por_que"], "i": i["impacto"]}
        hechos += 1
    ia["n_dia"] += hechos
    ia["estado"] = "funcionando"
    state["ia_cache"] = dict(list(cache.items())[-400:])


# ---------------------------------------------------------------- Noticias en Telegram: mismo orden y datos que en la app
TEMAS = (("Tus inversiones", "💼 Lo tuyo"), ("Cripto", "₿ Cripto"), ("Argentina", "🇦🇷 Argentina"), ("Mundo", "🌎 Mundo"))
TRADUCE = {"www.cnbc.com", "finance.yahoo.com", "www.fool.com", "decrypt.co", "247wallst.com"}  # igual que en la app


def link_castellano(link):
    u = urllib.parse.urlsplit(link)
    if u.hostname not in TRADUCE:
        return link
    q = (u.query + "&" if u.query else "") + "_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es"
    return f"https://{u.hostname.replace('-', '--').replace('.', '-')}.translate.goog{u.path}?{q}"


def hace(iso):
    try:
        m = int((datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() / 60)
    except Exception:
        return ""
    return "recién" if m < 5 else f"hace {m} min" if m < 60 else f"hace {round(m / 60)} h" if m < 1440 else "ayer" if m < 2880 else f"hace {m // 1440} días"


# Explicaciones que no explican nada: en Telegram no van. La cantidad de medios ya sale al lado de la hora.
SIN_DECIR = re.compile(r"^(Habla de\b|Habla del Bitcoin|Afecta el clima de los mercados|" + re.escape(elegir.TODOS_HABLAN) + ")")


def linea_noticia(i, otro=False):
    """Título con link, y abajo quién lo dice, cuándo, si te ayuda o no, y por qué importa. `otro`: para quien no tiene las inversiones del dueño."""
    e = html.escape
    tit, fuente = i["titulo"], i.get("fuente") or ""
    if fuente == "Google News" and " - " in tit:  # Google News pega el diario al final del título
        tit, fuente = tit.rsplit(" - ", 1)
    datos = [fuente, hace(i.get("fecha")), ({"+": "🟢 Suele ser bueno", "-": "🔻 Suele ser malo"} if otro else {"+": "🟢 Suele ayudarte", "-": "🔻 Suele pegarte"}).get(i.get("impacto"), ""),
             "⏭ Todavía no pasó" if i.get("anticipa") else "", f"lo cuentan {i['cob']} medios" if (i.get("cob") or 0) >= 3 else ""]
    L = [f'{NIVEL_EMOJI.get(i.get("nivel") or 1, "🟡")} <b><a href="{e(link_castellano(i["link"]))}">{e(tit.strip())}</a></b>',
         f"<i>{e(' · '.join(x for x in datos if x))}</i>"]
    if i.get("por_que") and not SIN_DECIR.search(i["por_que"]):
        L.append(e(i["por_que"]))
    return "\n".join(L)


def claves_noticia(i):
    """Para reconocer una noticia ya vista aunque después se traduzca el título."""
    return [hashlib.sha1(x.encode("utf-8")).hexdigest()[:12] for x in dict.fromkeys((i.get("titulo_en") or i["titulo"], i["titulo"], i["link"]))]


def recordar_enviada(state, i):
    state["news_env"] = ((state.get("news_env") or []) + [{"titulo": i["titulo"], "por_que": i.get("por_que")}])[-60:]


def ya_salio(a, desde):
    """Lo que dio cada dato y lo que ganó cada empresa, si se supo después de `desde`, que es cuando salió el resumen anterior: cada cosa va en uno solo."""
    L = [dice_dato(e) + (" " + sorpresa(e)[0] if sorpresa(e)[:1] in ("🔻", "🟢") else "") for e in todos_eventos(a) if e.get("dio") and e.get("dio_t", "") > desde]
    for nom, (_, esp, real, t) in (a.get("gano") or [])[:12]:
        if t > desde:
            r, x = round(real, 2), None if esp is None else round(esp, 2)
            L.append(html.escape(f"{nom}: {'perdió' if r < 0 else 'ganó'} US$ {num(abs(r))} por acción" + ("" if x is None else f" · se esperaba {'una pérdida de ' if x < 0 else ''}US$ {num(abs(x))}" + (" 🟢" if r > x else " 🔻" if r < x else "")), quote=False))
    return L


def del_dia(a, dia, desde=None, corto=False, quita=lambda h: False, resultados=True):
    """Lo de ese día (hora argentina), por hora: ['10:30 Inflación de EE.UU. · se espera 0,2%', '15:00 habla Trump', 'Resultados de Netflix']. Es HTML: cada cosa lleva su link."""
    ar, L = timezone(timedelta(hours=-3)), []
    for e in todos_eventos(a):
        f = datetime.fromisoformat(e["fecha"]).astimezone(ar)
        if f.date() == dia and (not desde or f >= desde) and not e.get("dio"):  # lo que ya salió va aparte, con su número
            L.append((f"{f:%H:%M}", con_enlace(e["nombre"], e.get("l")) + (html.escape(f" · se espera {cifra(e['esperado'])}") if e.get("esperado") and not corto else "")))
    for h in a.get("habla") or []:
        f = datetime.fromisoformat(h["fecha"]).astimezone(ar)
        if f.date() == dia and (not desde or f >= desde) and not quita(h):
            hora, q = f"{f:%H:%M}" if h.get("hora", True) else "", h["quien"].replace(", del Banco Central Europeo", "") if corto else h["quien"]
            q = q if hora or corto or not h.get("reu") else q[0].upper() + q[1:]
            L.append((hora, ("" if h.get("reu") else "habla ") + con_enlace(q, h.get("l")) + (html.escape(f": {h['tema']}", quote=False) if h.get("tema") and not corto else "")))
    N = [con_enlace(n, l) for f, n, l in presentan(a) if f == dia.isoformat()] if resultados else []
    return [f"{hora} {t}".strip() for hora, t in sorted(L, key=lambda x: x[0] or "99")] + ([("resultados de " if corto else "Resultados de ") + ", ".join(N)] if N else [])


def la_semana(a, hoy):
    """Un renglón por día, de mañana a 6 días más: el lunes, hasta el domingo."""
    D = [(d, del_dia(a, d, corto=True, quita=lambda h: not h["top"])) for d in (hoy + timedelta(days=n) for n in range(1, 7))]
    return [f"• <b>{DIAS[d.weekday()]} {d.day}</b>: {', '.join(x)}" for d, x in D if x] or ["Nada importante en los próximos días."]


def presentan(a):
    """[(fecha, empresa, link)] de las que siguen sin presentar y tienen fecha."""
    return [(r["fecha"], r["empresa"], r.get("l")) for r in a.get("resultados") or [] if r.get("fecha") and r.get("real") is None] + [(*x, None)[:3] for x in a.get("mias") or []]


# Días y horas del resumen: cada persona elige los suyos. Los días van de 0 (lunes) a 6; las horas, en minutos desde las 0 h de Argentina.
DIAS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")
HORARIO = {"d": [0, 1, 2, 3, 4, 5, 6], "s": [540, 780, 960], "f": [510]}  # s: lunes a viernes · f: sábado y domingo
MAX_HORAS = 4


def horario(x):
    """El horario revisado, o el de siempre si no hay o no se entiende."""
    try:
        h = lambda L: sorted({int(m) for m in L if 0 <= int(m) < 1440})[:MAX_HORAS]
        return {"d": sorted({int(d) for d in x["d"] if 0 <= int(d) <= 6}), "s": h(x["s"]) or HORARIO["s"], "f": h(x["f"]) or HORARIO["f"]}
    except (TypeError, KeyError, ValueError, OverflowError):
        return HORARIO


def dicho(m):
    return f"{m // 60}:{m % 60:02d}" if m % 60 else str(m // 60)


def dice_horario(w):
    """'Lun a vie 9, 13 y 16 h · sáb y dom 8:30 h'. Igual que diceH(), en bot.html."""
    y = lambda L: ", ".join(L[:-1]) + " y " + L[-1] if len(L) > 1 else L[0]
    P = []
    for dias, horas in (([d for d in w["d"] if d < 5], w["s"]), ([d for d in w["d"] if d > 4], w["f"])):
        if dias:
            n = [DIAS[d].lower() for d in dias]
            P.append((f"{n[0]} a {n[-1]}" if len(n) > 2 and dias[-1] - dias[0] == len(n) - 1 else y(n)) + " " + y([dicho(m) for m in horas]) + " h")
    t = " · ".join(P)
    return t[:1].upper() + t[1:] or "Sin resumen"


def turno_de(per, ahora_ar):
    """El resumen que le toca ahora a esa persona, o None: el último de su horario, si no pasaron 2 horas."""
    w = horario(per.get("w"))
    horas = lambda d: (w["s"] if d.weekday() < 5 else w["f"]) if d.weekday() in w["d"] else []
    hoy, ya = ahora_ar.date(), ahora_ar.hour * 60 + ahora_ar.minute
    L = [(d, m) for d, falta in ((hoy - timedelta(days=1), 1440), (hoy, 0)) for m in horas(d) if 0 <= ya + falta - m < 120]
    if not L:
        return None
    d, m = max(L)
    return {"clave": f"{d.isoformat()} {dicho(m)}", "hora": dicho(m), "primero": m == horas(d)[0], "ultimo": m == horas(d)[-1], "semana": m == horas(d)[0] and d.weekday() == w["d"][0],
            "falta": next(n for n in range(1, 8) if horas(d + timedelta(days=n)))}  # falta: en cuántos días es el próximo


def armar_resumen(p, a, noticias, ahora_ar, turno, pedidas=(), temas_no=(), otro=None, desde="9"):
    """Se lee de un vistazo: precios en una línea, datos de hoy, y hasta 6 noticias. `turno`: lo que da turno_de(). `otro`: los precios que eligió, si es para otra persona. `desde`: cuándo salió su resumen anterior.
    El último resumen del día adelanta lo de mañana y lo importante de pasado mañana: así cada cosa se avisa desde 48 h antes, una vez por día. Si después hay días sin resumen, llega hasta el próximo."""
    ar = timezone(timedelta(hours=-3))
    noticias = [i if otro is None else para_otro(i) for i in noticias if i.get("grupo") not in temas_no]
    pr = list(otro or [])
    for k, nom in (("BTC", "BTC"), ("NVDA_US", "NVDA"), ("GOOGL_US", "GOOGL")) if otro is None else ():
        v, x = value_of(p, k), (p["assets"].get(k) or {}).get("var_dia")
        if v:
            pr.append(f"{nom} US$ {num(v)}" + (f" ({signo(x)}%)" if isinstance(x, (int, float)) else ""))
    mep = (p["fx"].get("mep") or {}).get("venta")
    if mep and not any(x.startswith("Dólar MEP") for x in pr):
        pr.append(f"MEP $ {num(mep)}")
    L = [f"<b>Resumen de las {turno['hora']} h</b>", html.escape(" · ".join(pr)), ""]
    hoy_ar, semana = ahora_ar.date(), bool(a.get("semana") and turno["semana"])
    lejos = (1 if semana else max(2, turno["falta"])) if turno["ultimo"] else 0  # con el adelanto de la semana, lo de más lejos ya está ahí
    cuando = lambda n: ("Hoy", "Mañana")[n] if n < 2 else f"En {n} días ({DIAS[(hoy_ar + timedelta(days=n)).weekday()].lower()} {(hoy_ar + timedelta(days=n)).day})"

    ev = []
    S = ya_salio(a, desde)
    if S:
        ev += [f"📊 <b>Ya salió</b> · {S[0]}"] if len(S) == 1 else ["📊 <b>Ya salió</b>"] + [f"• {x}" for x in S]
    for n in range(lejos + 1):  # de mañana en adelante, solo en el último del día; lo de más lejos, solo si pesa
        X = del_dia(a, hoy_ar + timedelta(days=n), None if n else ahora_ar - timedelta(minutes=30), quita=lambda h: n > 1 and not h.get("alto") and not h.get("reu"), resultados=n > 0 or turno["primero"])
        if not n and turno["primero"]:
            X += [f"{r['empresa']} presenta resultados por estos días (estimado)" for r in a.get("resultados") or [] if not r.get("fecha") and r["desde"] <= hoy_ar.isoformat() <= r["hasta"] and r.get("real") is None]
        if X:
            ev += [f"📅 <b>{cuando(n)}</b> · {X[0]}"] if len(X) == 1 else [f"📅 <b>{cuando(n)}</b>"] + [f"• {x}" for x in X]
    if ev:
        L += ev + [""]
    if semana:
        L += ["<b>📅 Adelanto de la semana</b>"] + la_semana(a, hoy_ar) + [""]

    if noticias:
        # Todavía sin traducir: queda para leer en la app, salvo las 🔴.
        elegidas = elegir.elegir([i for i in noticias if not es_ingles(i["titulo"]) or i.get("titulo_en") or i.get("nivel") == 3], misma_noticia, ahora_ar, None if desde == "9" else desde)
        for grupo, titulo in TEMAS + ((None, "🗞 Otras"),):
            de = [i for i in elegidas if i.get("grupo") == grupo or (grupo is None and i.get("grupo") not in dict(TEMAS))]
            if de:
                L += [f"<b>{titulo if otro is None or grupo != 'Tus inversiones' else '💼 Google y Nvidia'}</b>", ""] + [linea_noticia(i, otro is not None) + "\n" for i in de]
    else:
        elegidas = []
    if elegidas:
        if len(noticias) > len(elegidas):
            L.append(f"+{len(noticias) - len(elegidas)} en la app")
    elif not ev and not pedidas and len(temas_no) < len(TEMAS):
        L.append("Sin noticias importantes.")
    if pedidas:
        L += ["", "<b>De las que elegiste</b>", ""] + [linea_pedida(n, x) + "\n" for n, x in pedidas]
    L.append("👉 https://narigon-debug.github.io/tablero-inversiones/")
    return "\n".join(L)


# ---------------------------------------------------------------- Noticias de las empresas que el usuario pidió por Telegram
# noticias.json trae las de todas las empresas. Cuáles pidió es privado: va cifrado en state.json (un texto de largo fijo) y nunca se imprime.
MAX_NOTS = 15


def leer_nots(state):
    x = avisos.descifrar(state.get("nots"), TG_TOKEN)
    if not isinstance(x, dict) or not isinstance(x.get("k"), list) or not isinstance(x.get("v"), list):
        return {"k": [], "v": [], "t": [], "ya": [], "o": {}, "w": None}
    n = {"k": [t for t in x["k"] if isinstance(t, str)][:MAX_NOTS], "v": [h for h in x["v"] if isinstance(h, str)][-120:], "t": [t for t in x.get("t") or [] if t in dict(TEMAS)],
            "ya": [h for h in x.get("ya") or [] if isinstance(h, str)][-40:], "o": {k: bool(v) for k, v in (x.get("o") or {}).items() if k in OPCIONES or k.startswith(("e:", "g:"))}, "w": x.get("w")}
    if isinstance(x.get("ap"), list):
        n["ap"] = [t for t in x["ap"] if isinstance(t, str)][:MAX_NOTS]
    ordena_agenda(n)
    return n


def guardar_nots(state, n):
    state["nots"] = avisos.cifrar({"k": n["k"], "v": n["v"][-120:], "t": n["t"], "ya": n["ya"][-40:], "o": n["o"], "w": n.get("w"), **({"ap": n["ap"]} if "ap" in n else {})}, TG_TOKEN, 4096)


APP = {}  # cómo salió la lectura de la lista de la app, para avisarle a la app si falta algo


def de_la_app(per):
    """Empresas a las que el dueño les puso o les sacó la 🔔 en la app. Solo si cargó el secreto APP_NOTICIAS.
    La app deja esa lista, y nada más que esa lista, cifrada en el repositorio privado; este código abre ese archivo y no la copia de sus datos.
    Se aplica lo que cambió desde la última vez ("ap"), no la lista entera: lo que se elige o se saca por Telegram queda como está."""
    m = re.fullmatch(r"n1\.([A-Za-z0-9_]{20,})\.([A-Za-z0-9_-]{43})", APP_NOTICIAS)
    if not APP_NOTICIAS:
        return
    APP["e"] = "falla"
    if not m:
        return
    req = urllib.request.Request("https://api.github.com/repos/Narigon-debug/tablero-datos/contents/noticias.json",
                                 headers={"Authorization": "Bearer github_pat_" + m.group(1), "Accept": "application/vnd.github.raw+json", "User-Agent": "tablero-inversiones"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            x = avisos.descifrar(r.read().decode(), m.group(2))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            APP["e"] = "vacio"  # la app todavía no la guardó
        return
    if not isinstance(x, dict) or not isinstance(x.get("k"), list):
        return
    APP["e"] = "ok"
    de = {"cedear:" + d["b"]: d["t"] for d in empresas_lista()}
    ahora, antes = list(dict.fromkeys(de[k] for k in x["k"] if isinstance(k, str) and k in de))[:MAX_NOTS], per.get("ap") or []
    no = set()
    for t in [t for t in antes if t not in ahora] + [t for t in ahora if t not in antes]:
        si = t in ahora
        if t in FIJAS:
            pone_fija(per, t, si)
        elif not si:
            per["k"] = [q for q in per["k"] if q != t]
        elif t not in per["k"]:
            if len(per["k"]) < MAX_NOTS:
                per["k"].append(t)
            else:
                no.add(t)  # no entró: se prueba de nuevo cuando haya lugar
    per["ap"] = [t for t in ahora if t not in no]
    ordena_agenda(per)


def empresas_lista():
    """Las de Análisis → Acciones, leídas de la misma página."""
    return json.loads(re.search(r"^const D=(.*);\r?$", (ROOT / "empresas.html").read_text(encoding="utf-8"), re.M).group(1))


def empresa_en(texto, E):
    """La empresa que nombra el mensaje: por clave (cedear:KO), por nombre o por sigla."""
    llano = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()
    m = re.search(r"\bcedear:([A-Za-z0-9.]{1,15})", texto, re.I)
    if m:
        return next((d for d in E if m.group(1).upper() in (d["b"], d["t"])), None)
    todo, N = llano(texto), sorted(((llano(n), d) for d in E for n in noticias_emp.nombres(d)), key=lambda x: -len(x[0]))
    for n, d in N:
        if re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", todo):
            return d
    for x in re.findall(r"\b[A-Z0-9.]{1,6}\b", texto):  # una sigla en mayúsculas
        for d in E:
            if x in (d["t"], d["b"]):
                return d
    t = " ".join(re.sub(r"\b(quiero|recibir|mas|las|los|de|no|sin|noticias?|borrar?|sacar?)\b", " ", todo).split())
    if len(t) > 3:  # la primera parte del nombre ("gilead") o con otro espacio ("mercado libre")
        junto = t.replace(" ", "")
        for n, d in N:
            if n.startswith(t + " ") or n.replace(" ", "") == junto:
                return d
    return next((d for d in E if t.upper() in (d["t"], d["b"])), None)


OTRO_NOMBRE = {"ripple": "XRP", "bnb chain": "BNB", "ether": "ETH", "btc usd": "BTC"}


def buscar_nota(texto, E):
    """La empresa o la cripto que nombra un pedido de noticias."""
    junto = lambda s: re.sub(r"[\W_]", "", sin_acentos(s))
    t = re.sub(r"\s+y\s+", " ", nombrado(texto))
    if "cedear:" not in texto.lower():
        c = next((m for m in noticias_emp.MONEDAS if t in (m["s"].lower(), m["n"].lower()) or OTRO_NOMBRE.get(t) == m["s"]), None)
        if c:
            return c
    return empresa_en(texto, E) or (t and next((d for d in E if any(junto(n) == junto(t) for n in noticias_emp.nombres(d))), None)) or None


def noticias_de(t):
    L = (load(ROOT / "noticias.json", {}).get("n") or {}).get(t)
    return [x for x in L if isinstance(x, dict) and all(isinstance(x.get(k), str) for k in "tclfs") and x["l"].startswith("https://")] if isinstance(L, list) else []


huella = lambda x: hashlib.sha1(x["l"].encode()).hexdigest()[:10]


def linea_pedida(nombre, x):
    e = html.escape
    return f"🔔 <b>{e(nombre)}</b> · {e(x['c'])}\n<a href=\"{e(link_castellano(x['l']))}\">{e(x['t'])}</a>\n<i>{e(x['s'])} · {hace(x['f'])}</i>"


TEMA_NOM = {"Tus inversiones": "Google y Nvidia", "Cripto": "cripto", "Argentina": "Argentina", "Mundo": "mundo"}
TEMA_ORDEN = {"Tus inversiones": "empresas", "Cripto": "cripto", "Argentina": "argentina", "Mundo": "mundo"}
TEMA_DICHO = {"cripto": "Cripto", "criptos": "Cripto", "crypto": "Cripto", "criptomonedas": "Cripto", "argentina": "Argentina", "mundo": "Mundo", "internacionales": "Mundo",
              "empresas": "Tus inversiones", "acciones": "Tus inversiones", "google y nvidia": "Tus inversiones", "nvidia y google": "Tus inversiones"}


def sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def nombrado(txt):
    """Lo que nombra un pedido de noticias, sin el resto: "no más noticias de Coca-Cola" -> "coca cola"."""
    low = sin_acentos(txt)
    return " ".join(re.sub(r"\b(quiero|quitar?|recibir|recibo|mas|las|los|la|el|de|del|sobre|no|sin|menos|basta|dejar?|dejes|mandar|mandame|mandes|me|noticias?|borrar?|sacar?|solo|solamente|si|todas?|temas?|generales|general)\b|[^\w ]", " ", low.replace(",", " y ")).split())


def temas_dichos(txt):
    """(temas, solo) si el pedido nombra temas y nada más: "no más noticias cripto", "solo noticias de argentina". [] es todos; None, que habla de otra cosa."""
    solo, t = bool(re.search(r"\b(solo|solamente)\b", sin_acentos(txt))), nombrado(txt)
    if not t or t in TEMA_DICHO:
        return ([TEMA_DICHO[t]] if t else []), solo
    P = [x for x in re.split(r"(?:^|\s+)y(?:\s+|$)", t) if x]
    return ([TEMA_DICHO[x] for x in P], solo) if P and all(x in TEMA_DICHO for x in P) else (None, solo)


def temas_de(per):
    """Los temas que puede prender esa persona. "Tus inversiones" (Google y Nvidia) es del dueño: los demás eligen sus empresas una por una."""
    return [g for g, _ in TEMAS if g != "Tus inversiones" or "id" not in per]


FIJAS = ("GOOGL", "NVDA")


def van_fijas(per):
    """Cuáles de Google y Nvidia recibe el dueño. Salen del tema "Tus inversiones", que trae el análisis para lo suyo, y cada una se apaga por separado ("g:NVDA": False)."""
    return {t for t in FIJAS if "id" not in per and "Tus inversiones" not in per["t"] and per["o"].get("g:" + t) is not False}


def pone_fija(per, t, si):
    van = van_fijas(per) | {t} if si else van_fijas(per) - {t}
    per["t"] = [g for g in per["t"] if g != "Tus inversiones"] + ([] if van else ["Tus inversiones"])
    for x in FIJAS:
        per["o"].pop("g:" + x, None)
        if van and x not in van:
            per["o"]["g:" + x] = False


def quiere(per, i):
    """Si esa persona quiere esta noticia: por el tema y, en las de "Tus inversiones", por la empresa que nombra."""
    if i.get("grupo") in per["t"] or (i.get("dato") and opcion(per, i["dato"])):  # ese número ya le llega por la agenda
        return False
    if i.get("grupo") != "Tus inversiones" or "id" in per:
        return True
    t = f"{i.get('titulo') or ''} {i.get('titulo_en') or ''}"
    de = {e for e, rx in (("GOOGL", r"google|alphabet|googl|youtube|gemini|waymo"), ("NVDA", r"nvidia|nvda|\bchips?\b")) if re.search(rx, t, re.I)}
    return bool((de or set(FIJAS)) & van_fijas(per))


def nombres_temas(per):
    """Los temas prendidos, por su nombre. Google y Nvidia, cada una por su lado."""
    return [TEMA_NOM[g] for g in temas_de(per) if g not in per["t"] and g != "Tus inversiones"] + [{"GOOGL": "Google", "NVDA": "Nvidia"}[t] for t in FIJAS if t in van_fijas(per)]


def sin_lo_del_duenio(g):
    g["t"] = list(dict.fromkeys(["Tus inversiones"] + g["t"]))


def contestar_temas(si, T, solo, nots, nom):
    todos = temas_de(nots)
    if solo and T:
        nots["t"] = [g for g in todos if g not in T]
    elif si:
        nots["t"] = [g for g in nots["t"] if T and g not in T]
    else:
        nots["t"] = [g for g in todos if g in nots["t"] or not T or g in T]
    if "id" in nots:
        sin_lo_del_duenio(nots)
    if "Tus inversiones" in nots["t"] or (si and (not T or "Tus inversiones" in T)):
        nots["o"] = {k: v for k, v in nots["o"].items() if not k.startswith("g:")}  # el tema entero: las dos
    van = nombres_temas(nots)
    r = "✅ Listo. Te mando noticias de: " + ", ".join(van) + "." if van else "🔕 Listo, no te mando más noticias por tema. El resumen te sigue llegando con los precios y las fechas. Para volver: \"quiero noticias\"."
    if nots["k"] and not van:
        r += "\nSiguen las de las empresas que elegiste: " + ", ".join(nom.get(t, t) for t in nots["k"]) + "."
    return r


# Agenda: se prende y se apaga en la pantallita. Lo que no se tocó: los de DE_ENTRADA, prendidos para todos.
OPCIONES = {"fed": "la Fed", "trump": "Trump", "opep": "la OPEP", "europa": "Europa (Lagarde)", "indec": "inflación argentina", "ipc": "inflación y empleo de EE.UU.", "eeuu": "otros datos de EE.UU.",
            "tesoro": "Tesoro de EE.UU.", "fmi": "FMI", "g20": "G7 y G20", "davos": "Davos", "brics": "BRICS", "ue": "Unión Europea", "inglaterra": "Inglaterra", "japon": "Japón", "china": "China",
            "semana": "lo que viene en la semana"}


DE_ENTRADA = ("fed", "trump", "opep", "europa", "indec", "ipc", "eeuu", "semana")


def opcion(per, x):
    v = (per.get("o") or {}).get(x)
    return v if v is not None else x in DE_ENTRADA


MAX_AGENDA = 45


def de_noticias(per):
    """Empresas que esa persona tiene en Noticias."""
    return {t for t in per["k"] if ":" not in t} | van_fijas(per)


def ordena_agenda(per):
    """Resultados de empresas: van las de Noticias, salvo las apagadas en Agenda ("e:KO": False), más las que tienen las noticias apagadas ("e:KO": True).
    Acá se borra lo que quedó sin sentido. La pantallita manda aparte cada llave; escribiendo "no más noticias KO", sale de los dos lados."""
    if "id" not in per:  # Google y Nvidia del dueño van siempre por su tema, nunca también por separado
        for t in [t for t in FIJAS if t in per["k"]]:
            per["k"].remove(t)
            pone_fija(per, t, True)
        if "Tus inversiones" in per["t"]:
            per["o"] = {k: v for k, v in per["o"].items() if not k.startswith("g:")}
    B = de_noticias(per)
    per["o"] = {k: v for k, v in per["o"].items() if not k.startswith("e:") or (k[2:] in B) != v}


def sigue(per):
    """Siglas de las empresas de las que quiere saber cuándo presentan resultados."""
    B = de_noticias(per)
    return {t for t in B if per["o"].get("e:" + t) is not False} | {k[2:] for k, v in per["o"].items() if v and k.startswith("e:")}


def agenda_para(per, ag):
    """La agenda con lo que esa persona tiene prendido. Es una copia: `ag` se publica y no puede llevar lo que eligió nadie."""
    d, s = dict(ag), sigue(per)
    for k in ("eventos", "indec", "fed", "fijos", "habla"):
        d[k] = [e for e in ag.get(k) or [] if opcion(per, e.get("c") or botoncito(e))]
    nom = nombres_nots()
    d["resultados"] = [r for r in ag.get("resultados") or [] if per is YO and FINNHUB_SYM[r["empresa"]] in s]  # Google y Nvidia, con más detalle; para los demás son como cualquier otra
    d["mias"] = [(x[0], nom[t], x[2] if len(x) > 2 else None) for t, x in ((ag.get("res_emp") or {}).get("d") or {}).items() if t in s and t in nom and not (per is YO and t in ("GOOGL", "NVDA"))]
    d["gano"] = [(nom[t], x) for t, x in ((ag.get("res_emp") or {}).get("s") or {}).items() if t in s and t in nom]
    d["semana"] = opcion(per, "semana")
    return d


def con_noticia(per, clave, msg):
    """(mensaje, con formato, huella). Al aviso de precio le suma lo último importante que salió de eso, si es de los últimos 2 días y no fue ya en otro aviso.
    No dice que sea la causa: eso no se sabe."""
    t = "cripto:BTC" if clave == "BTC" else "NVDA" if clave == "cripto:RNVDA" else clave
    if clave.startswith(("cedear:", "ced:")):
        t = next((d["t"] for d in empresas_lista() if d["b"] == clave.split(":")[1]), None)
    x = max(noticias_de(t), key=lambda x: x["f"], default=None) if t else None
    if not x or x["f"] < (datetime.now(timezone.utc) - timedelta(days=2)).isoformat() or huella(x) in per["ya"]:
        return msg, False, None
    return html.escape(msg, quote=False) + f'\n📰 Lo último que salió: <a href="{html.escape(link_castellano(x["l"]))}">{html.escape(x["t"], quote=False)}</a>', True, huella(x)


def manda_aviso(per, clave, msg, manda):
    """Manda un aviso de precio con su noticia. Si con la noticia falla, va solo."""
    m, f, h = safe(lambda: con_noticia(per, clave, msg), [], "") or (msg, False, None)
    if not h:
        return manda(msg)
    if manda(m, f):
        per["ya"].append(h)
        per["v"].append(h)  # tampoco se repite en el resumen
        return True
    return manda(msg)


def nombres_nots():
    return {d["t"]: re.sub(r"\s*\(.*", "", d["n"]) for d in empresas_lista() + noticias_emp.MONEDAS}


def lista_noticias(nots):
    """La respuesta a "ver noticias"."""
    nom = nombres_nots()
    L = [f"{'▫️' if g in nots['t'] else '✅'} {TEMA_NOM[g][0].upper() + TEMA_NOM[g][1:]}" for g in temas_de(nots) if g != "Tus inversiones"]
    return ("📰 Tus noticias\n" + "\n".join(L) + "\n\nDe una en particular: " + (", ".join(nom.get(t, t) for t in sorted(van_fijas(nots)) + nots["k"]) or "ninguna")
            + ".\n\nPara cambiar, tocá \"" + avisos.BOTON + "\", abajo.")


def contestar_noticias(si, txt, nots):
    """Alta, baja o lista, por tema, por empresa o por cripto. Devuelve (respuesta, con formato)."""
    if si is None:
        return lista_noticias(nots), False
    E, nom = empresas_lista(), nombres_nots()
    T, solo = temas_dichos(txt)
    if T and "id" in nots and "Tus inversiones" in T:  # para los demás, "empresas" no es un tema: son las que cada uno eligió
        if re.search(r"google|nvidia", sin_acentos(txt)):
            T = None
        else:
            T = [g for g in T if g != "Tus inversiones"]
            if not si:
                nots["k"] = [t for t in nots["k"] if ":" in t]
            if not T:
                return ("Decime de cuáles: \"noticias tesla\" o \"noticias google y nvidia\"." if si else "✅ Listo, saqué las noticias de empresas."), False
    if T is not None:
        return contestar_temas(si, T, solo, nots, nom), False
    P = [x for x in re.split(r"\s*,\s*|\s+y\s+", txt) if nombrado(x)]
    de = [(TEMA_DICHO.get(nombrado(x)) or (buscar_nota(x, E) or {}).get("t"), x) for x in P]
    if len({c for c, _ in de if c}) > 1:  # "noticias google, tesla y SOL"
        R = [contestar_noticias(si, ("noticias " if si else "no más noticias ") + nombrado(x), nots) if c else (f"🤔 No encontré: {nombrado(x)[:40]}", False) for c, x in de]
        f = any(con for _, con in R)
        return "\n\n".join(r if con or not f else html.escape(r, quote=False) for r, con in R)[:4000 if not f else None], f
    if solo and buscar_nota(txt, E):
        nots["t"] = [g for g, _ in TEMAS]
        r, f = contestar_noticias(si, "noticias " + nombrado(txt), nots)
        return r + "\n\nSaqué los temas generales. Para volver: \"quiero noticias\".", f
    d = buscar_nota(txt, E)
    if not d:
        return ("No tengo noticias de eso por separado. Sí de las empresas que están en Análisis → Acciones (\"noticias tesla\") y de estas criptos: " + ", ".join(m["s"] for m in noticias_emp.MONEDAS)
                + ".\nTemas: \"noticias mundo\" (Fed, Wall Street), \"noticias argentina\" (dólar, inflación), \"noticias cripto\"" + (" y \"noticias empresas\"." if "id" not in nots else ".")), False
    n, t = nom[d["t"]], d["t"]
    if t in FIJAS and "id" not in nots:
        estaba = t in van_fijas(nots)
        pone_fija(nots, t, si)
        if not si:
            return (f"🗑 Listo, no te mando más noticias de {n}." if estaba else f"No te estaba mandando noticias de {n}."), False
    elif not si:
        estaba = t in nots["k"]
        nots["k"] = [x for x in nots["k"] if x != t]
        g = "Cripto" if t.startswith("cripto:") else None
        r = f"🗑 Listo, no te mando más noticias de {n}." if estaba else f"No te estaba mandando noticias de {n} por separado."
        return r + (f"\nPuede aparecer en las de {TEMA_NOM[g]}. Para sacarlas también: \"no más noticias {TEMA_ORDEN[g]}\"." if g and g not in nots["t"] else ""), False
    elif t not in nots["k"]:
        if len(nots["k"]) >= MAX_NOTS:
            return f"Ya recibís noticias de {MAX_NOTS}. Sacá alguna: no más noticias KO", False
        nots["k"].append(t)
    L = noticias_de(t)
    nots["v"] += [huella(x) for x in L]  # las que ya salieron no se mandan de nuevo
    r = f"✅ Listo. Las noticias importantes de {html.escape(n)} te llegan con los resúmenes. Si no hay nada importante, no llega nada."
    return r + ("\n\nLa última que tengo:\n" + linea_pedida(n, L[0]) if L else ""), True


def noticias_pedidas(nots, otras=()):
    """Lo nuevo de las que pidió: hasta 2 por empresa o cripto y 3 en total, de los últimos 2 días. `otras`: las del resumen, para no contar lo mismo dos veces."""
    E = nombres_nots() if nots["k"] else {}
    lim = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    otras = [i for i in otras if quiere(nots, i)]
    ya = lambda x: any(i.get("link") == x["l"] or misma_noticia({"titulo": x.get("o") or x["t"]}, {"titulo": i.get("titulo_en") or i["titulo"]}) for i in otras)
    L, dichas = [], set()
    nots["v"] += [huella(x) for t in nots["k"] for x in noticias_de(t) if x["f"] >= lim and huella(x) not in nots["v"] and ya(x)]  # tampoco en el próximo
    for t in nots["k"]:
        for x in [x for x in noticias_de(t) if huella(x) not in nots["v"] and x["f"] >= lim and x["l"] not in dichas][:2]:
            dichas.add(x["l"])
            L.append((E.get(t, t), x))
    return sorted(L, key=lambda z: z[1]["f"], reverse=True)[:3]


# ---------------------------------------------------------------- Lunes: empresas nuevas que pasan todos los filtros (scripts/pasan.js)
def aviso_pasan(state, ahora_ar, errors):
    """Avisa una sola vez cuando entra una nueva. Si sale y vuelve a entrar, avisa de nuevo recién si pasó 60 días afuera."""
    j = load(ROOT / "scripts" / "pasan.json", {})
    P = [x for x in (j.get("pasan") or []) if isinstance(x, dict) and x.get("t") and x.get("n")]
    hoy = ahora_ar.date()
    if not P or not 9 <= ahora_ar.hour < 21 or (hoy - datetime.fromisoformat(j["f"]).date()).days > 8:
        return 0
    v = state.get("pasan_av") or {}
    nuevas = [x for x in P if x["t"] not in v or (hoy - datetime.fromisoformat(v[x["t"]]).date()).days > 60]
    if nuevas:
        e = html.escape
        tit = "Empresas que hoy pasan todos los filtros" if not v else "Nueva para mirar" if len(nuevas) == 1 else "Nuevas para mirar"
        msg = f"👀 <b>{tit}</b>\n" + "\n".join(f"• {e(x['n'])} <i>({e(str(x.get('i') or '').lower())})</i>" for x in nuevas[:10])
        msg += "\n\nNo les falta ningún dato y no tienen nada flojo en los números. No quiere decir \"comprala\": quiere decir que vale la pena conocerla.\n👉 https://narigon-debug.github.io/tablero-inversiones/#empresas"
        if not telegram(msg, errors, True):
            return 0
    state["pasan_av"] = {**v, **{x["t"]: hoy.isoformat() for x in P}}
    return int(bool(nuevas))


# ---------------------------------------------------------------- Avisos de precio que se piden por Telegram ("BTC 52000")
def precio_aviso(clave, p, lista, cot):
    """Precio de hoy de lo que se pidió vigilar, en la misma unidad que muestra la app. None si no hay."""
    mep = (p["fx"].get("mep") or {}).get("venta")
    if ":" not in clave:
        if clave == "SPY":
            return USA.get("SPY") or safe(lambda: float(get_json("https://api.bitget.com/api/v2/spot/market/tickers?symbol=RSPYUSDT")["data"][0]["lastPr"]), [], "")
        if clave == "BTC":  # ojo: en Wall Street hay un papel con la sigla BTC que no es Bitcoin
            return value_of(p, "BTC")
        return USA.get(clave) or value_of(p, clave + "_US")  # si Wall Street no contesta, el último precio conocido
    t, x = clave.split(":", 1)
    fila = lambda panel: ((lista.get(panel) or {}).get(x) or [None])[0]
    if t == "cedear":
        us = {"BRKB": "BRK.B", "DISN": "DIS", "BA.C": "BAC"}.get(x, x)  # la sigla del CEDEAR no siempre es la de la acción
        return USA.get(us) or (cot.get("US_" + x) or [None])[0]
    if t == "ced":
        return fila("cedear") and mep and fila("cedear") / mep
    if t == "accion":
        return fila("accion") and mep and fila("accion") / mep
    if t == "on":  # cada 100 nominales; las que terminan en D o C ya están en dólares
        return fila("on") if x[-1:] in "DC" else fila("on") and mep and fila("on") / mep
    if t == "cripto":
        return fila("cripto")
    if t == "cot":
        v = (cot.get(x) or [None])[0]
        return v and v * (0.367437 if x == "ZS" else 1)  # soja: de centavos por bushel a dólares por tonelada
    if t == "fx":
        return (p["fx"].get(x) or {}).get("venta")
    return None


def txt_precio(clave, v):
    if v >= 1000 and abs(v - round(v)) < 0.005 or v >= 10000:
        n = f"{v:,.0f}".replace(",", ".")
    elif v >= 1:
        n = fmt(v)
    else:
        n = f"{v:.12f}".rstrip("0").replace(".", ",")
    if clave in ("cot:NDX", "cot:VIX"):
        return n
    return n + "%" if clave == "cot:TNX" else ("$ " if clave.startswith("fx:") else "R$ " if clave == "cot:BRL" else "US$ ") + n


VELAS = {}  # velas de esta corrida: se piden una sola vez por cripto, aunque la sigan varias personas


def extremos(clave, desde, errors):
    """Máximo y mínimo de una cripto desde la última revisión: así no se pierde un precio que se tocó entre dos corridas."""
    sym = "BTC" if clave == "BTC" else clave[7:] if clave.startswith("cripto:") else None
    if not sym:
        return None
    if sym not in VELAS:
        VELAS[sym] = safe(lambda: get_json(f"https://api.bitget.com/api/v2/spot/market/candles?symbol={sym}USDT&granularity=5min&limit=200")["data"], errors, "velas para avisos") or []
    v = [r for r in VELAS[sym] if int(r[0]) / 1000 >= desde]
    return (max(float(r[2]) for r in v), min(float(r[3]) for r in v)) if v else None


nombre_aviso = lambda k: avisos.TITULO.get(k) or k.split(":")[-1]
plazo = lambda s: "suba" if s == "+" else "baje" if s == "-" else "suba o baje"


def txt_pct(v):
    return f"{v:g}".replace(".", ",") + "%"


def lista_avisos(per, duenio):
    """La respuesta a "mis avisos"."""
    L = [f"• {nombre_aviso(a['k'])} {'sube' if a['s'] == '+' else 'baja'} a {txt_precio(a['k'], a['v'])}" for a in per["a"]]
    L += [f"• {nombre_aviso(a['k'])}: " + (f"{ {'+': 'si sube', '-': 'si baja'}.get(a['s'], 'cada')} {txt_pct(a['p'])}" if a["p"] else "sin aviso por porcentaje") for a in per["p"]]
    fijos = [n for k, n in FIJOS.values() if not any(a["k"] == k for a in per["p"])] if duenio else []
    r = "🔔 Tus avisos:\n" + "\n".join(L) if L else "No tenés avisos de precio."
    if fijos:
        r += f"\n\nAdemás te aviso si se mueven {txt_pct(ALERT_PCT)}: {', '.join(fijos)}. Para cambiar uno: \"BTC 5%\". Para apagarlo: \"BTC 0%\"."
    return r if L else r + "\n\n" + avisos.AYUDA


def atender_pedido(per, o, txt, fecha, precio, duenio):
    """Hace lo que pide un mensaje ya entendido. `per` es la persona: a (avisos por precio), p (por porcentaje), k y v (noticias) y t (temas que no quiere). Devuelve (respuesta, con formato)."""
    ahora = int(datetime.now(timezone.utc).timestamp())
    if o[0] == "noticias":
        return safe(lambda: contestar_noticias(o[1], txt, per), [], "") or ("No pude anotarlo en este momento. Probá de nuevo en un rato.", False)
    if o[0] == "lista":
        return lista_avisos(per, duenio), False
    if o[0] == "borrar":
        antes = len(per["a"]) + len(per["p"])
        fuera = lambda a: not o[1] or a["k"] in (o[1], o[1].replace("cedear:", "ced:"))
        per["a"], per["p"] = [a for a in per["a"] if not fuera(a)], [a for a in per["p"] if not fuera(a)]
        n = antes - len(per["a"]) - len(per["p"])
        return f"🗑 Borré {n} aviso(s)." if n else "No tenías avisos de eso.", False
    if o[0] not in ("nuevo", "pct"):
        return avisos.AYUDA, False
    k = o[1]
    if precio(k) is None and k.startswith("cedear:") and USA:  # con la fuente caída no se cambia la acción por el CEDEAR: se pide de nuevo
        k = "ced:" + k[7:]  # no hay precio de la acción en EE.UU.: vale el CEDEAR en dólares
    hoy, que = precio(k), f"{nombre_aviso(k)}{' (un CEDEAR)' if k.startswith('ced:') else ''}"
    if o[0] == "pct" and all(v == 0 for v, _ in o[2]):
        per["p"] = [a for a in per["p"] if a["k"] != k] + ([{"k": k, "p": 0, "s": None, "b": None}] if duenio and k in {x for x, _ in FIJOS.values()} else [])
        return f"🔕 Listo. No te aviso más por porcentaje de {que}.", False
    if hoy is None:
        return f"No tengo el precio de {nombre_aviso(k)} en este momento. Probá más tarde o con otra sigla.", False
    if o[0] == "nuevo":
        _, _, v, sentido = o
        lejos = f"\nSi querías un porcentaje, poné el signo: \"{nombre_aviso(k)} 5%\"." if not hoy / 5 < v < hoy * 5 else ""
        if lejos and (v <= hoy if sentido == "+" else v >= hoy and sentido == "-"):  # "BTC sube 5"
            return f"{que} ya está en {txt_precio(k, hoy)}.{lejos}", False
        sentido = sentido or ("+" if v >= hoy else "-")
        quedan = [a for a in per["a"] if (a["k"], a["v"]) != (k, v)]
        if len(quedan) >= avisos.MAX:
            return f"Ya tenés {avisos.MAX} avisos. Borrá alguno y volvé a pedirlo.", False
        per["a"] = quedan + [{"k": k, "v": v, "s": sentido, "t": min(ahora, fecha or ahora)}]
        return f"✅ Listo. Te aviso cuando {que} {'suba' if sentido == '+' else 'baje'} a {txt_precio(k, v)}.\nHoy está en {txt_precio(k, hoy)}.{lejos}", False
    if not all(1 <= v <= avisos.MAX_PCT and (s != "-" or v < 100) for v, s in o[2]):
        return f"Poné un porcentaje entre 1 y {avisos.MAX_PCT} (para una baja, menos de 100). Por ejemplo: BTC 5%", False
    for v, s in o[2]:  # "sube 5%" y "baja 3%" conviven; "5%" reemplaza a los dos
        per["p"] = [a for a in per["p"] if a["k"] != k or (a["p"] and s and a["s"] and a["s"] != s)]
        if len(per["p"]) >= avisos.MAX:
            return f"Ya tenés {avisos.MAX} avisos por porcentaje. Borrá alguno y volvé a pedirlo.", False
        per["p"].append({"k": k, "p": v, "s": s, "b": hoy})
    return f"✅ Listo. Te aviso cada vez que {que} {' o '.join(plazo(s) + ' ' + txt_pct(v) for v, s in o[2])}.\nHoy está en {txt_precio(k, hoy)}.", False


# La pantallita (bot.html) se abre al instante desde un botón del chat y no necesita que el robot conteste: por eso reemplaza a la lista de comandos.
PANEL = "https://narigon-debug.github.io/tablero-inversiones/bot.html"


def sacar_menu(state):
    """Borra una sola vez la lista de comandos vieja: tocarla no respondía hasta la próxima corrida y confundía."""
    if state.get("menu") == "no":
        return
    for alcance in ({"type": "default"}, {"type": "chat", "chat_id": TG_CHAT}):
        q = urllib.parse.urlencode({"scope": json.dumps(alcance)}).encode()
        with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TG_TOKEN}/deleteMyCommands", data=q), timeout=20) as r:
            r.read()
    state["menu"] = "no"


def elegido(per, datos, fecha, precio, duenio):
    """Aplica lo que se guardó en la pantallita: una lista de cambios sobre lo que ya había. Devuelve la respuesta."""
    try:
        O = [o for o in json.loads(datos)["o"] if isinstance(o, list) and len(o) > 1 and all(isinstance(x, (str, int, float)) and not isinstance(x, bool) for x in o)][:120]
    except (ValueError, TypeError, KeyError, RecursionError):
        O = []
    if not O:
        return "No pude leer lo que elegiste. Tocá el botón de abajo y probá de nuevo."
    G, nom, no = {v: k for k, v in TEMA_ORDEN.items() if k in temas_de(per)}, nombres_nots(), []
    fijas = {k for k, _ in FIJOS.values()} if duenio else set()
    for o in O:
        q, x, v = o[0], str(o[1])[:24], o[2] if len(o) > 2 else None
        s = o[3] if len(o) > 3 and o[3] in ("+", "-") else None
        es = (x, x.replace("cedear:", "ced:"))  # sin precio en Wall Street, el pedido quedó anotado como CEDEAR
        if q in ("t+", "t-") and x in G:
            per["t"] = [g for g in per["t"] if g != G[x]] + ([G[x]] if q == "t-" else [])
        elif q in ("o+", "o-") and x in OPCIONES:
            per["o"][x] = q == "o+"
        elif q in ("e+", "e-") and x in nom and ":" not in x:
            if q == "e+" and x not in de_noticias(per) and sum(v and k.startswith("e:") for k, v in per["o"].items()) >= MAX_AGENDA:
                no.append(f"{nom[x]}: en Agenda entran hasta {MAX_AGENDA}")
            else:
                per["o"]["e:" + x] = q == "e+"
        elif q == "w":
            H = lambda i: [m for m in str(o[i]).split(",") if re.fullmatch(r"[0-9]{1,4}", m)] if len(o) > i else []
            per["w"] = horario({"d": [c for c in x if c in "0123456"], "s": H(2), "f": H(3)})
        elif q in ("k+", "k-") and x in FIJAS and duenio:
            pone_fija(per, x, q == "k+")
        elif q == "k-":
            per["k"] = [t for t in per["k"] if t != x]
        elif q == "k+" and x in nom and x not in per["k"]:
            if len(per["k"]) >= MAX_NOTS:
                no.append(f"{nom[x]}: ya recibís noticias de {MAX_NOTS}")
            else:
                per["k"].append(x)
        elif q == "a-":
            per["a"] = [a for a in per["a"] if a["k"] not in es or a["v"] != v]
        elif q == "p-":
            per["p"] = [a for a in per["p"] if a["k"] not in es or a["s"] != s]
            if x in fijas and not any(a["k"] == x for a in per["p"]):
                per["p"].append({"k": x, "p": 0, "s": None, "b": None})
        elif q in ("a+", "p+") and re.fullmatch(r"[A-Za-z0-9.]{1,15}(:[A-Za-z0-9.]{1,15})?", x) and not isinstance(v, str) and v and 0 < v < 1e12:
            r = atender_pedido(per, ("nuevo", x, float(v), None) if q == "a+" else ("pct", x, [(float(v), s)]), "", fecha, precio, duenio)[0]
            if not r.startswith("✅"):
                no.append(r.split("\n")[0])
        ordena_agenda(per)
    A = [f"{nombre_aviso(a['k'])} a {txt_precio(a['k'], a['v'])}" for a in per["a"]] + [f"{nombre_aviso(a['k'])} { {'+': 'si sube', '-': 'si baja'}.get(a['s'], 'cada')} {txt_pct(a['p'])}" for a in per["p"] if a["p"]]
    A += [f"{n} cada {txt_pct(ALERT_PCT)}" for k, n in FIJOS.values() if k in fijas and not any(a["k"] == k for a in per["p"])]
    N = nombres_temas(per) + [nom.get(t, t) for t in per["k"]]
    return ("✅ Ya está andando lo que elegiste.\n\n🔔 " + (", ".join(A) or "Sin avisos de precio") + "\n📰 " + (", ".join(N) or "Sin noticias") + "\n📅 " + (", ".join(v for k, v in OPCIONES.items() if k != "semana" and opcion(per, k)) or "Sin agenda") + ("\n📊 Resultados de: " + ", ".join(sorted(nom.get(t, t) for t in sigue(per))) if sigue(per) else "") + "\n🕘 " + dice_horario(horario(per.get("w"))) + ("\n\n🤔 No pude: " + "; ".join(no) if no else ""))[:4000]


def orden_menu(txt, per):
    """Un comando (/noticias, /cripto), como si se hubiera escrito. None si no es ninguno."""
    m = re.fullmatch(r"/(\w{1,32})(?:@\w+)?\s*", txt)
    c = m and m.group(1).lower()
    if c in ("avisos", "noticias", "ayuda", "start"):
        return {"avisos": ("lista",), "noticias": ("noticias", None)}.get(c, ("ayuda",)), txt
    g = c and TEMA_DICHO.get(c)
    d = c and not g and buscar_nota("noticias " + c, empresas_lista())
    if not g and not d:
        return None
    si = g in per["t"] if g else d["t"] not in per["k"]
    return ("noticias", si), ("noticias " if si else "no más noticias ") + c


def contestar(per, textos, precio, duenio, manda):
    """Contesta todo lo que escribió una persona desde la última corrida. Un mensaje puede traer varios pedidos."""
    existe = lambda k: precio(k) is not None or (k.startswith("cedear:") and precio("ced:" + k[7:]) is not None)

    def empresa(t):
        """"tesla 5%", "avisame si coca cola baja 3%": la empresa, sin importar guiones ni espacios."""
        E = safe(empresas_lista, [], "") or []
        llano = lambda s: re.sub(r"[\W_]", "", "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower())
        t = " ".join(w for w in re.sub(r"[^\w.&' -]", " ", t).split() if llano(w) and llano(w) not in avisos.COMUNES and not w[0].isdigit())
        d = t and (next((d for d in E if any(llano(n) == llano(t) for n in noticias_emp.nombres(d))), None) or empresa_en(t, E))
        return "cedear:" + d["b"] if d else None
    entiende = lambda x: avisos.entender(x[:200], existe, empresa)
    n, ayuda, tocados = 0, False, set()
    for txt, fecha in textos[:20]:
        if txt.startswith("\0"):  # lo que guardó en la pantallita
            r = safe(lambda: elegido(per, txt[1:], fecha, precio, duenio), [], "") or "No pude guardar lo que elegiste. Probá de nuevo en un rato."
            per["m"] = None  # el botón se renueva siempre: si algo no se pudo, la pantallita no lo sigue mostrando como guardado
            n += manda(r, callado=r.startswith("✅") and "🤔" not in r)
            continue
        toque = safe(lambda: orden_menu(txt, per), [], "")
        if toque:  # dos toques seguidos, por la demora en contestar, valen por uno
            if txt not in tocados and not (toque[0][0] == "ayuda" and ayuda):
                tocados.add(txt)
                ayuda = ayuda or toque[0][0] == "ayuda"
                n += manda(*atender_pedido(per, toque[0], toque[1], fecha, precio, duenio))
            continue
        R, partes = [], avisos.partir(txt[:1500], entiende)
        for x in partes:
            o = entiende(x)
            if o[0] == "ayuda" and len(partes) > 1:
                R.append(("🤔 No entendí: " + x[:60], False))
            elif o[0] != "ayuda" or not ayuda:
                ayuda = ayuda or o[0] == "ayuda"
                R.append(atender_pedido(per, o, x[:200], fecha, precio, duenio))
        if len(R) == 1:
            n += manda(*R[0])
        elif R:  # todo junto, en un solo mensaje
            for f in (False, True):
                L = [r for r, con in R if con == f]
                n += bool(L) and manda("\n\n".join(L)[:4000] if not f else L[0], f)
                for r in L[1:] if f else []:
                    n += manda(r, True)
    return n


def revisar(per, p, precio, errors, manda):
    """Manda los avisos que se cumplieron. Los de precio llegan una sola vez; los de porcentaje, cada vez que se mueve eso desde el último."""
    ahora, n, quedan = int(datetime.now(timezone.utc).timestamp()), 0, []
    vieja = lambda k: k.startswith("fx:") and (p["fx"].get(k[3:]) or {}).get("viejo")  # precio viejo: no alcanza para avisar
    todos = per["a"]
    for i, a in enumerate(todos):
        k, v, hoy = a["k"], a["v"], precio(a["k"])
        if vieja(k):
            quedan.append(a)
            continue
        x = extremos(k, a["t"], errors)
        cumple = lambda alto, bajo: alto >= v if a["s"] == "+" else bajo <= v
        ya = hoy is not None and cumple(hoy, hoy)
        if ya or (x and cumple(*x)):
            msg = f"🔔 {nombre_aviso(k)} {'subió' if a['s'] == '+' else 'bajó'} a {txt_precio(k, v)}"
            msg += f"\nAhora está en {txt_precio(k, hoy)}." if ya else f"\nLo tocó y ahora está en {txt_precio(k, hoy)}." if hoy else ""
            per["a"] = quedan + todos[i + 1:]
            if manda_aviso(per, k, msg, manda):
                n += 1
                continue
        quedan.append({**a, "t": ahora} if hoy is not None else a)
    per["a"] = quedan
    for a in per["p"]:
        k, hoy = a["k"], precio(a["k"])
        if not a["p"] or not sano(hoy) or vieja(k):
            continue
        if not sano(a.get("b")):
            a["b"] = hoy
            continue
        ch = (hoy / a["b"] - 1) * 100
        if abs(ch) < a["p"] - 1e-9:
            continue
        if a["s"] and a["s"] != ("+" if ch > 0 else "-"):  # se movió para el lado que no pidió: no avisa, pero desde acá se cuenta el próximo
            a["b"] = hoy
            continue
        msg = f"{'📈' if ch > 0 else '📉'} {nombre_aviso(k)} {signo(ch)}% · {txt_precio(k, hoy)}\n   antes {txt_precio(k, a['b'])}"
        if abs(ch) >= 45 and not k.startswith("cripto:"):
            msg += "\nEs un salto muy grande: puede ser que la acción se haya dividido."
        if manda_aviso(per, k, msg, manda):
            a["b"] = hoy
            n += 1
    return n


# ---------------------------------------------------------------- Otras personas en el bot
# Entran solo si el dueño las acepta por chat. Reciben las mismas noticias; precios y temas los elige cada una. Nada de esto se muestra
# entre personas, y todo (también quiénes son) va cifrado en state.json. Sus errores no se anotan: data.json es público.
MAX_GENTE = 10
MAX_ESPERA = 5
AVISO_LEGAL = "Es información, no un consejo de inversión."


def leer_gente(state):
    x = avisos.descifrar(state.get("gente"), TG_TOKEN)
    x = x if isinstance(x, dict) else {}
    G = {"g": [], "e": [e for e in x.get("e") or [] if isinstance(e, dict) and e.get("id")], "no": dict(x.get("no") or {}), "c": int(x.get("c") or 0), "u": x.get("u") or ["", 0], "env": x.get("env") or []}  # u: día y cuántas urgentes fueron solo para ellos
    for g in x.get("g") or []:
        if isinstance(g, dict) and g.get("id"):
            G["g"].append({**{"a": [], "p": [], "k": [], "v": [], "t": [], "ya": [], "o": {}}, **g})
            sin_lo_del_duenio(G["g"][-1])
            safe(lambda: ordena_agenda(G["g"][-1]), [], "")
    return G


def guardar_gente(state, G):
    for g in G["g"]:
        g["v"], g["ya"] = g["v"][-120:], g["ya"][-40:]
    state["gente"] = avisos.cifrar(G, TG_TOKEN, 4096) if G["g"] or G["e"] or G["no"] else ""


def a_invitado(g, text, con_formato=False, callado=False):
    """Si bloqueó el bot no se insiste hasta que vuelva a escribir."""
    if g.get("x"):
        return False
    err = []
    ok = telegram(text, err, con_formato, g["id"], g, callado)
    if not ok and any(e.startswith("telegram: 403") for e in err):
        g["x"] = 1
    return ok


def quien(m):
    f = m.get("from") or {}
    nom = " ".join(re.sub(r"[^\w '-]", "", f"{f.get('first_name') or ''} {f.get('last_name') or ''}").split())[:30] or "Alguien"
    usu = re.sub(r"[^A-Za-z0-9_]", "", f.get("username") or "")[:32]
    return nom + (f" (@{usu})" if usu else "")


def orden_duenio(txt, G):
    """aceptar 1 · rechazar 1 · gente · echar 1. None si es otra cosa."""
    low = "".join(c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn").lower().strip(" .!/\"")
    if low in ("gente", "personas"):
        L = [f"{g['c']}. {g['n']}{' · bloqueó el bot' if g.get('x') else ''}" for g in G["g"]] + [f"{e['c']}. {e['n']} · esperando: \"aceptar {e['c']}\"" for e in G["e"]]
        return "👥 Usan tu bot:\n" + "\n".join(L) + "\n\nPara sacar a alguien: \"echar\" y su número." if L else "👥 Por ahora solo vos. Para sumar a alguien, que le escriba a este bot: te llega un mensaje para aceptarlo."
    m = re.fullmatch(r"(aceptar|acepto|rechazar|rechazo|echar)(?:\s+(?:a\s+)?(\d{1,6}))?", low)
    if not m:
        return None
    que, num_, echar = m.group(1), m.group(2), m.group(1) == "echar"
    de = G["g"] if echar else G["e"]
    x = next((e for e in de if str(e["c"]) == num_), None) if num_ else de[0] if len(de) == 1 and not echar else None
    if not x:
        return ("No encontré ese número. " if num_ else "¿A quién? Falta el número. " if de else "No hay nadie esperando. ") + "Escribí \"gente\" para ver la lista."
    if echar:
        G["g"].remove(x)
        a_invitado({"id": x["id"], "fuera": 1, "x": x.get("x")}, "Ya no vas a recibir mensajes de este bot.")
        return f"🗑 Listo, {x['n']} no recibe más nada y borré sus avisos."
    if que.startswith("rech"):
        G["e"].remove(x)
        G["no"][str(x["id"])] = datetime.now(timezone.utc).date().isoformat()
        return f"🚫 Listo, {x['n']} no entra."
    if len(G["g"]) >= MAX_GENTE:
        return f"Ya hay {MAX_GENTE} personas. Para hacer lugar, escribí \"gente\"."
    G["e"].remove(x)
    g = {"id": x["id"], "n": x["n"], "c": x["c"], "a": [], "p": [], "k": [], "v": [], "t": ["Tus inversiones"], "ya": [], "o": {}}
    G["g"].append(g)
    a_invitado(g, "✅ Ya estás adentro.\n\nLas noticias importantes te llegan solas, con un resumen a las 9, 13 y 16 h (sábados y domingos, 8:30 h).\n\n"
                  "Los precios, las noticias y los horarios los elegís vos: tocá \"" + avisos.BOTON + "\", abajo. Se abre al instante.\n\n"
                  "Si preferís, escribime (\"BTC 5%\"), pero contesto recién a los 30 a 60 minutos. Para irte: \"salir\". " + AVISO_LEGAL)
    return f"✅ Listo, {x['n']} ya está adentro. Recibe las noticias y pone sus propios avisos. No ve los tuyos."


def pedir_entrar(m, G):
    """Alguien nuevo le escribió al bot: se anota una sola vez y se le pregunta al dueño."""
    chat = m["chat"]["id"]
    if (m.get("chat") or {}).get("type") != "private" or (m.get("from") or {}).get("is_bot") or str(chat) in G["no"]:
        return
    if len(G["e"]) >= MAX_ESPERA or any(e["id"] == chat for e in G["e"]):
        return
    G["c"] += 1
    G["e"].append({"id": chat, "n": quien(m), "c": G["c"], "f": datetime.now(timezone.utc).date().isoformat()})


def avisar_espera(G, errors):
    """Le avisa al dueño (y a quien espera) una sola vez."""
    n = 0
    for e in G["e"]:
        if not e.get("av") and telegram(f"👤 {e['n']} quiere usar tu bot.\n\nSi sabés quién es, contestame: aceptar {e['c']}\nSi no: rechazar {e['c']}\n\nVa a recibir las mismas noticias y a poner sus propios avisos. No ve los tuyos.", errors):
            e["av"], n = 1, n + 1
            a_invitado(e, "👋 Hola. Este bot es privado. Ya pregunté si podés entrar: cuando me contesten, te escribo.")
    return n


def avisos_de_precio(p, lista, cot, state, G, errors):
    """Lee lo que se le escribió al bot, guarda los avisos de cada persona (cifrados) y manda los que se cumplieron."""
    memo = {}

    def precio(k):
        if k not in memo:
            memo[k] = precio_aviso(k, p, lista, cot)
        return memo[k]
    yo = {"a": avisos.descifrar(state.get("avisos"), TG_TOKEN), "p": avisos.descifrar(state.get("pct"), TG_TOKEN) or [], **leer_nots(state)}
    manda_yo = lambda text, con_formato=False, callado=False: telegram(text, errors, con_formato, callado=callado)
    if any(avisos.descifrar(state.get(c), TG_TOKEN) is None for c in ("avisos", "pct", "gente")):
        manda_yo("⚠️ No pude leer tus avisos guardados (puede ser porque cambió la clave del bot). Volvé a pedírmelos. Si habías sumado a alguien, que le escriba de nuevo al bot.")
    yo["a"] = yo["a"] or []
    YO.clear()
    YO.update(yo, m=state.get("panel"))
    yo = YO
    safe(lambda: de_la_app(yo), [], "")  # antes de leer los mensajes: si se tocó en los dos lados, vale lo de Telegram
    if "panel" not in state and manda_yo("⚙️ Ahora elegís tus avisos y tus noticias desde un botón: \"" + avisos.BOTON + "\", abajo de todo. Se abre al instante."):
        state["panel"] = yo["m"] or ""

    def pedir():
        q = urllib.parse.urlencode({"offset": state.get("tg_offset") or 0, "timeout": 0, "allowed_updates": '["message"]'}).encode()
        with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TG_TOKEN}/getUpdates", data=q), timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))["result"]

    hoy = datetime.now(timezone.utc).date()
    dias = lambda f: (hoy - datetime.fromisoformat(f).date()).days
    G["no"] = {k: f for k, f in G["no"].items() if dias(f) <= 30}
    G["e"] = [e for e in G["e"] if dias(e["f"]) <= 30]
    enviados, mios, de_otros = 0, [], {}
    for _ in range(5):  # de a 100: que nadie pueda tapar los mensajes del dueño escribiendo mucho
        U = safe(pedir, errors, "telegram (leer mensajes)") or []
        for u in U:
            state["tg_offset"] = u["update_id"] + 1
            m = u.get("message") or {}
            chat, txt = (m.get("chat") or {}).get("id"), m.get("text")
            guardado = (m.get("web_app_data") or {}).get("data")
            if isinstance(guardado, str):
                txt = "\0" + guardado
            if chat is None:
                continue
            if str(chat) == TG_CHAT:
                r = isinstance(txt, str) and txt and safe(lambda: orden_duenio(txt, G), [], "")
                if r:
                    enviados += manda_yo(r)
                elif isinstance(txt, str) and txt:
                    mios.append((txt, m.get("date")))
                continue
            g = next((g for g in G["g"] if g["id"] == chat), None)
            if not g:
                safe(lambda: pedir_entrar(m, G), [], "")
                continue
            g.pop("x", None)
            if not isinstance(txt, str) or not txt:
                continue
            if txt.lower().strip(" .!/") in ("salir", "stop"):
                G["g"].remove(g)
                de_otros.pop(chat, None)
                a_invitado({"id": g["id"], "fuera": 1}, "👋 Listo, no te escribo más y borré tus avisos. Si querés volver, escribime.")
                enviados += manda_yo(f"👤 {g['n']} dejó el bot.")
                continue
            de_otros.setdefault(chat, []).append((txt, m.get("date")))
        if len(U) < 100:
            break
    enviados += avisar_espera(G, errors)
    enviados += contestar(yo, mios, precio, True, manda_yo)
    enviados += revisar(yo, p, precio, errors, manda_yo)
    state["avisos"] = avisos.cifrar(yo["a"], TG_TOKEN) if yo["a"] else ""
    state["pct"] = avisos.cifrar(yo["p"], TG_TOKEN, 2048) if yo["p"] else ""
    guardar_nots(state, yo)
    for g in G["g"]:  # lo que falle con una persona no frena a las demás
        manda = lambda text, con_formato=False, callado=False: a_invitado(g, text, con_formato, callado)
        safe(lambda: contestar(g, de_otros.get(g["id"], []), precio, False, manda), [], "")
        safe(lambda: revisar(g, p, precio, [], manda), [], "")
    return enviados


def sin_lo_mio(t):
    """El análisis de una noticia, sin lo que habla de las inversiones del dueño: para mandárselo a otra persona."""
    for a, b in ((r" \(tu CEDEAR [^)]*\)| \(tus CEDEARs[^)]*\)", ""), (r"tu CEDEAR (?:NVDA|GOOGL)(?: y el token rNVDA)?|tu CEDEAR", "su CEDEAR"), (r"\btus CEDEARs", "los CEDEARs"), (r"\bTus CEDEARs", "Los CEDEARs"),
                 (r"su CEDEAR se mueven igual", "su CEDEAR se mueve igual"), (r"Son resultados de otra empresa, no de las tuyas\.", "Son resultados de otra empresa."), (r"donde tenés tu plata \(Bitget\)", "donde tenés tu plata"),
                 (r"[Aa] tus inversiones las afecta poco", "a Google, Nvidia y el Bitcoin los afecta poco"), (r"A tus inversiones casi no las afecta", "A las acciones de EE.UU. casi no las afecta"), (r"No toca directo tus inversiones", "No toca directo a las acciones de EE.UU."),
                 (r"en dólares quedan igual: te protegen\.", "en dólares quedan igual."), (r"Habla de (?:una empresa|Google|Nvidia) que tenés\.", ""), (r"Habla del Bitcoin, que tenés\.", "")):
        t = re.sub(a, b, t)
    return t.strip()


def para_otro(i):
    return {**i, "por_que": sin_lo_mio(i.get("por_que") or "")}


def resumen_otro(g, p, ag, noticias, ahora_ar, turno, lista, cot, desde):
    """El resumen de otra persona: las mismas noticias (menos los temas que sacó), sus precios y las empresas que pidió."""
    noticias = [i for i in noticias if quiere(g, i)]
    claves = [k for k in dict.fromkeys(a["k"] for a in g["p"] + g["a"])][:8]
    V = [(k, precio_aviso(k, p, lista, cot)) for k in claves or ["BTC"]]
    pedidas = safe(lambda: noticias_pedidas(g, noticias), [], "") or []
    t = armar_resumen(p, agenda_para(g, ag), noticias, ahora_ar, turno, pedidas, g["t"], [f"{nombre_aviso(k)} {txt_precio(k, v)}" for k, v in V if v], desde)
    if not claves:
        t = t.replace("\n\n", "\nTodavía no elegiste precios: tocá el botón de abajo.\n\n", 1)
    if a_invitado(g, t, True):
        g["v"] += [huella(x) for _, x in pedidas]
        return True
    return False


def resumenes_otros(G, p, ag, rec, ahora_ar, corrida, ult, lista, cot):
    """A cada persona, el resumen de su horario, con las noticias que salieron desde el anterior. Lo que falle con una no frena a las demás; si no salió, se reintenta en la próxima corrida."""
    for g in G["g"]:
        g.setdefault("ur", ult)  # quien recién entra espera al próximo
        turno = safe(lambda: turno_de(g, ahora_ar), [], "")
        if not turno or g["ur"] == turno["clave"]:
            continue
        desde = g.get("ts") or (datetime.fromisoformat(corrida) - timedelta(hours=18)).isoformat()  # sin resumen anterior: desde la tarde de ayer
        nuevas = [i for i in rec if i["ts"] > desde and claves_noticia(i)[-1] not in (g.get("nv") or [])]
        if safe(lambda: resumen_otro(g, p, ag, nuevas, ahora_ar, turno, lista, cot, desde), [], ""):
            g["ur"], g["ts"], g["nv"] = turno["clave"], corrida, []


def main():
    errors = []
    prev = load(DATA, {})
    state = load(STATE, {"base": {}, "news_seen": []})
    p = prices(prev, errors)
    n = news(errors) or prev.get("noticias") or []  # si fallan todas, quedan las últimas
    traducir(n, state, errors)
    ia_analizar(n, state, errors)
    for i in n:
        i.pop("resumen", None)  # solo se usa para la IA; no hace falta publicarlo
    safe(lambda: history(p, errors), errors, "historial")
    lista = catalog(prev, errors) if not os.environ.get("SOLO_AVISOS") else (prev.get("lista") or {})
    ag = agenda(prev, errors)
    cot = cotizaciones(prev, errors)

    sent = 0
    tg_on = bool(TG_TOKEN and TG_CHAT)
    G = leer_gente(state) if tg_on else {"g": []}

    def a_todos(text, que, empresa=None):
        """Los datos y discursos importantes, a todos los que lo tengan prendido. `text` es HTML. False si falló el del dueño: se reintenta.
        Los resultados de Google y Nvidia van solo al dueño: a los demás les llegan en el resumen, como los de cualquier empresa que elijan."""
        va = safe(lambda: FINNHUB_SYM[empresa] in sigue(YO), [], "") is not False if empresa else opcion(YO, que)
        if va and not telegram(text, errors, True):
            return False
        for g in G["g"]:
            if not empresa and opcion(g, que):
                a_invitado(g, text, True)
        return True
    if tg_on and not state.get("tg_ok"):
        if telegram(f"✅ Conectado. Te aviso: precios ±{ALERT_PCT:g}%, noticias críticas, datos de EE.UU. antes y cuando salen, y un resumen a las 9, 13 y 16 h.", errors):
            state["tg_ok"] = True

    if tg_on:
        safe(lambda: sacar_menu(state), errors, "menú de Telegram")
        try:
            sent += avisos_de_precio(p, lista, cot, state, G, errors)
        except Exception as e:  # sin el detalle: podría nombrar lo que alguien sigue, y data.json es público
            errors.append(f"avisos de precio: {type(e).__name__}")

    # Avisos de precio: ±ALERT_PCT desde el último aviso. Si el dueño eligió su propio porcentaje para uno, acá no se repite.
    propios = {a["k"] for a in avisos.descifrar(state.get("pct"), TG_TOKEN) or []} if tg_on else set()
    for key, (label, cur) in WATCH.items():
        val = value_of(p, key)
        bases = state.setdefault("base_usd", {})  # en dólares (antes era en pesos)
        if FIJOS[key][0] in propios:
            bases.pop(key, None)
            continue
        if not val:
            continue
        base = bases.get(key)
        if not base:
            bases[key] = val
            continue
        ch = (val / base - 1) * 100
        if abs(ch) >= ALERT_PCT:
            arrow = "📈" if ch > 0 else "📉"
            msg = f"{arrow} {label} {signo(ch)}% · {cur} {num(val)}\n   antes {cur} {num(base)}"
            if not tg_on or (manda_aviso(YO, FIJOS[key][0], msg, lambda t, f=False: telegram(t, errors, f)) if YO else telegram(msg, errors)):
                bases[key] = val
                sent += tg_on
    if YO:
        guardar_nots(state, YO)

    # Noticias importantes nuevas: no se mandan sueltas, se juntan para el próximo resumen.
    vistas = dict.fromkeys(state.get("news_seen") or [])  # en orden: se olvidan las más viejas
    first_run = not vistas
    corrida = datetime.now(timezone.utc).isoformat(timespec="seconds")
    vence, dos_dias = ((datetime.now(timezone.utc) - timedelta(days=d)).isoformat() for d in (8, 2))
    pasa_hoy = lambda i: not any(descartada(i[k]) for k in ("titulo", "titulo_en") if i.get(k))  # lo que quedó en la cola también cumple las reglas de hoy
    pend = [i for i in state.get("news_pend") or [] if i.get("ts", corrida) > vence and pasa_hoy(i)]
    # Las mismas noticias, pero sin vaciar al mandar el resumen del dueño: cada persona tiene su horario y toma las que salieron desde su último resumen.
    rec = [i for i in state.get("news_rec") or [] if i["ts"] > vence and pasa_hoy(i)]
    por_link = {i["link"]: i for i in n}
    for q in pend + rec:  # si se tradujo después de anotarla, usar el título en castellano
        x = por_link.get(q["link"])
        if x and x.get("titulo_en") and not q.get("titulo_en"):
            q["titulo_en"], q["titulo"] = x["titulo_en"], x["titulo"]
    for i in n:
        ks = claves_noticia(i)
        nueva = not any(k in vistas for k in ks)
        if not i["nivel"] and nueva and not first_run:
            continue  # todavía no importa: si más medios la levantan, entra después
        for k in ks:  # las que siguen saliendo vuelven al final de la fila
            vistas.pop(k, None)
            vistas[k] = None
        if not (nueva and i["nivel"]) or first_run:
            continue
        if not any(misma_noticia(i, x) for x in pend + (state.get("news_env") or [])):
            pend.append({**{k: i.get(k) for k in ("titulo", "titulo_en", "fuente", "link", "fecha", "nivel", "grupo", "por_que", "anticipa", "impacto", "aprende", "ia") + PUNTAJE}, "ts": corrida})
        if not any(misma_noticia(i, x) for x in rec if x["ts"] > dos_dias):  # sin mirar lo que ya recibió el dueño: cada uno eligió lo suyo
            rec.append({**{k: i.get(k) for k in ("titulo", "titulo_en", "fuente", "link", "fecha", "nivel", "grupo", "por_que", "anticipa", "impacto") + PUNTAJE}, "ts": corrida})
    # Las que ya estaban en espera suman puntos si, desde entonces, más medios las cuentan. De un mismo tema se avisa una sola vez al instante cada 12 h.
    medio_dia = (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()
    state["ev_env"] = avisados_ev = {k: t for k, t in (state.get("ev_env") or {}).items() if t > medio_dia}
    if elegir.V:
        for i in pend + rec:
            elegir.puntuar(i)
        elegir.una_roja_por_tema(rec)
    elegir.una_roja_por_tema(pend, avisados_ev)
    state["news_rec"] = rec = elegir.guardar(rec, 80)
    safe(lambda: marcar_datos(pend + rec, ag), errors, "noticias que repiten un dato")
    state["news_seen"] = list(vistas)[-1500:]

    # Las 🔴 críticas van al instante (como mucho 4 por día); el resto espera al próximo resumen.
    hoy = datetime.now(timezone(timedelta(hours=-3))).date().isoformat()
    if state.get("criticas_dia") != hoy:
        state["criticas_dia"], state["criticas_n"] = hoy, 0
    queda, mis = [], leer_nots(state) if tg_on else None
    noche = datetime.now(timezone(timedelta(hours=-3))).hour in (23, 0, 1, 2, 3, 4, 5, 6)  # de noche llegan sin sonido
    for i in sorted(pend, key=lambda i: -elegir.puntos(i)):
        sin_traducir = es_ingles(i["titulo"]) and not i.get("titulo_en")  # espera a la traducción o al resumen
        if tg_on and i.get("nivel") == 3 and not sin_traducir and elegir.fresca(i, datetime.now(timezone.utc)):  # lo que ya tiene horas espera al resumen
            ya_otros = any(misma_noticia(i, x) for x in G["env"])
            cl = claves_noticia(i)[-1]
            yo, otros = quiere(mis, i), [g for g in G["g"] if quiere(g, i) and not ya_otros and cl not in (g.get("nv") or []) and i.get("ts", corrida) > (g.get("ts") or "")]
            if not yo and not otros:
                continue  # nadie quiere ese tema
            # Las de un tema que el dueño apagó tienen su propio tope: no le gastan el suyo.
            de_otros = G["u"][1] if (G.get("u") or [""])[0] == hoy else 0
            if (state["criticas_n"] if yo else de_otros) >= 4:
                queda.append(i)
                continue
            if not yo or telegram(linea_noticia(i), errors, True, callado=noche):
                if i.get("ev"):
                    avisados_ev[i["ev"]] = corrida
                for g in otros:
                    if a_invitado(g, linea_noticia(para_otro(i), True), True, noche):
                        g["nv"] = ((g.get("nv") or []) + [cl])[-30:]  # no se repite en su resumen
                if yo:
                    recordar_enviada(state, i)
                    state["criticas_n"] += 1
                else:  # fue solo para los demás: al dueño no le cuenta como ya mandada
                    G["env"] = (G["env"] + [{"titulo": i["titulo"], "por_que": i.get("por_que")}])[-20:]
                    G["u"] = [hoy, de_otros + 1]
                sent += yo
                continue
        queda.append(i)
    state["news_pend"] = elegir.guardar(sorted(queda, key=lambda i: i.get("ts") or ""), 40)

    # Resúmenes: cada persona, en los días y horas que eligió. De entrada, 9, 13 y 16 h (hora Argentina) los días hábiles y 8:30 h los fines de semana.
    ahora_ar = datetime.now(timezone(timedelta(hours=-3)))
    ult = state.get("ult_resumen")
    if tg_on:
        safe(lambda: resumenes_otros(G, p, ag, rec, ahora_ar, corrida, ult, lista, cot), [], "")
    nots = leer_nots(state) if tg_on else None
    turno = turno_de(nots, ahora_ar) if tg_on else None
    if turno and ult != turno["clave"]:
        pedidas = safe(lambda: noticias_pedidas(nots, state["news_pend"]), [], "") or []  # sin anotar el error: data.json es público
        if telegram(armar_resumen(p, safe(lambda: agenda_para(YO, ag), [], "") or ag, [i for i in state["news_pend"] if quiere(nots, i)], ahora_ar, turno, pedidas, nots["t"], None, state.get("ult_ts") or (datetime.fromisoformat(corrida) - timedelta(hours=18)).isoformat()), errors, True):
            nots["v"] += [huella(x) for _, x in pedidas]
            guardar_nots(state, nots)
            for i in state["news_pend"]:
                recordar_enviada(state, i)
            state["ult_resumen"], state["ult_ts"] = turno["clave"], corrida
            state["news_pend"] = []
            sent += 1

    if tg_on:
        sent += safe(lambda: aviso_pasan(state, ahora_ar, errors), errors, "empresas para mirar") or 0

    # Aviso antes de cada dato importante (tasas, inflación, empleo, INDEC): hasta 2 horas antes, una sola vez.
    # Como el sistema corre cada ~30 min, el aviso llega entre 2 h y 30 min antes.
    avisados = set(state.get("ev_avisados") or [])
    ahora_utc = datetime.now(timezone.utc)
    if tg_on:
        for e in todos_eventos(ag):
            f = datetime.fromisoformat(e["fecha"])
            clave_ev = e["fecha"] + " " + e["nombre"]
            if clave_ev in avisados or not (ahora_utc <= f <= ahora_utc + timedelta(hours=2)):
                continue
            hora = f.astimezone(timezone(timedelta(hours=-3))).strftime("%H:%M")
            datos = " · ".join(x for x in (f"se espera {cifra(e['esperado'])}" if e.get("esperado") else "", f"antes {cifra(e['anterior'])}" if e.get("anterior") else "") if x)
            L = [f"⏰ {hora} h · {con_enlace(e['nombre'], e.get('l'))}"] + ([html.escape(datos)] if datos else []) + ["Puede mover fuerte el precio: si ibas a operar, mejor esperar el dato."]
            if a_todos("\n".join(L), e.get("c") or botoncito(e)):
                avisados.add(clave_ev)
                sent += 1
        for h in ag.get("habla") or []:  # solo los discursos que el calendario marca como de mucho peso; el resto va en el resumen
            f = datetime.fromisoformat(h["fecha"])
            clave_h = "habla " + h["fecha"] + " " + h["quien"]
            if h["alto"] and clave_h not in avisados and ahora_utc <= f <= ahora_utc + timedelta(hours=2):
                if a_todos(f"⏰ {f.astimezone(timezone(timedelta(hours=-3))):%H:%M} h · Habla {con_enlace(h['quien'], h.get('l'))}" + (f"\nTema: {html.escape(h['tema'], quote=False)}" if h.get("tema") else "") + "\nPuede mover fuerte el precio: si ibas a operar, mejor esperar a que termine.", h["c"]):
                    avisados.add(clave_h)
                    sent += 1
        # Resultados de Google y Nvidia: aviso el primer día del período estimado.
        hoy_s = ahora_ar.date().isoformat()
        for r in ag.get("resultados") or []:
            clave_r = "res " + r["empresa"] + " " + r["desde"]
            if r["desde"] == hoy_s and r.get("real") is None and clave_r not in avisados and ahora_ar.hour >= 9:
                cu = {"amc": "hoy, después del cierre", "bmo": "hoy, antes de la apertura"}.get(r.get("hora"), "hoy")
                if r.get("fecha"):
                    esp = f" · esperado US$ {num(r['esp'])} por acción" if r.get("esp") is not None else ""
                    msg_r = f"📅 {con_enlace(r['empresa'], r.get('l'))} presenta resultados {cu}{esp}\nEl precio puede moverse fuerte."
                else:
                    msg_r = f"📅 {r['empresa']} presenta resultados por estos días (estimado)\nEse día el precio se mueve fuerte. Fecha exacta: https://es.investing.com/earnings-calendar/"
                if a_todos(msg_r, "resultados", r["empresa"]):
                    avisados.add(clave_r)
                    sent += 1
        # Ya salió el dato: cuánto dio, contra lo que se esperaba. Al instante, solo los de más peso (la Fed, inflación, empleo y la inflación argentina); los demás van en el resumen siguiente.
        salieron = {}
        for e in todos_eventos(ag):
            clave_d = f"dio {e['fecha']} {e['nombre']}"
            if e.get("dio") and (e.get("pais") == "AR" or DE_PESO.search(e.get("original") or "")) and clave_d not in avisados and ahora_ar.hour >= 8 and timedelta(0) <= ahora_utc - datetime.fromisoformat(e["fecha"]) < timedelta(hours=36):
                salieron.setdefault(e.get("c") or botoncito(e), []).append((clave_d, "📊 " + dice_dato(e) + "\n" * bool(sorpresa(e)) + sorpresa(e)))
        for c, L in salieron.items():
            if a_todos("\n\n".join(m for _, m in L), c):
                avisados.update(k for k, _ in L)
                sent += 1
    state["ev_avisados"] = sorted(avisados)[-100:]
    if tg_on:
        guardar_gente(state, G)

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data = {
        "actualizado": now,
        "fx": p["fx"],
        "assets": p["assets"],
        "noticias": n,
        "lista": lista,
        "cotiz": cot,
        "agenda": ag,
        "ia": {k: state.get("ia", {}).get(k) for k in ("mes", "usd", "tope", "estado")},
        "telegram_activo": tg_on,
        **({"app_noticias": APP["e"]} if APP.get("e") else {}),
        "umbral_aviso": ALERT_PCT,
        "errores": errors,
    }
    DATA.write_text(json.dumps(limpio(data), ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
    if YO:
        state["panel"] = YO.get("m") or ""
    STATE.write_text(json.dumps(limpio(state), ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
    print(f"OK {now} · activos {len(p['assets'])} · dólares {len(p['fx'])} · noticias {len(n)} · telegram {sent} · errores {len(errors)}")
    for e in errors:
        print("  -", e)
    if not p["assets"] and not p["fx"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
