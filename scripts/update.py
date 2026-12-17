"""Trae precios y noticias, guarda data.json y avisa por Telegram.

Corre en GitHub Actions cada 5 minutos. Solo usa la biblioteca estándar de Python.
No guarda ni conoce las cantidades de nadie: solo precios públicos.
"""
import email.utils
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
STATE = ROOT / "state.json"
UA = {"User-Agent": "Mozilla/5.0 (tablero-inversiones; GitHub Actions)"}

ALERT_PCT = float(os.environ.get("ALERT_PCT") or 3)
TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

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
]
# Palabras que hacen "importante" una noticia (y que disparan aviso por Telegram).
HOT = re.compile(
    r"nvidia|google|alphabet|bitcoin|\bbtc\b|bcra|banco central|\bfed\b|reserva federal|powell|"
    r"\bd[oó]lar\b|\bcepo\b|brecha cambiaria|devalu|riesgo pa[ií]s|cedears?\b|bitget",
    re.I,
)

# Qué precios vigilar para los avisos: clave -> (nombre, moneda)
WATCH = {
    "GOOGL": ("Google CEDEAR", "$"),
    "NVDA": ("Nvidia CEDEAR", "$"),
    "rNVDA": ("Token rNVDA (Bitget)", "US$"),
    "BTC": ("Bitcoin", "US$"),
    "mep": ("Dólar MEP", "$"),
    "ccl": ("Dólar CCL", "$"),
}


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


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def prices(prev, errors):
    p = {"fx": {}, "assets": {}}

    dol = safe(lambda: get_json("https://dolarapi.com/v1/dolares"), errors, "dolarapi")
    if dol:
        names = {"oficial": "oficial", "blue": "blue", "bolsa": "mep", "contadoconliqui": "ccl", "cripto": "cripto", "tarjeta": "tarjeta"}
        for x in dol:
            k = names.get(x.get("casa"))
            if k:
                p["fx"][k] = {"compra": x.get("compra"), "venta": x.get("venta"), "fecha": x.get("fechaActualizacion")}

    ced = safe(lambda: get_json("https://data912.com/live/arg_cedears"), errors, "data912 cedears")
    if ced:
        for sym in ("GOOGL", "NVDA"):
            row = next((x for x in ced if x.get("symbol") == sym), None)
            if row and row.get("c"):
                p["assets"][sym] = {"precio": row["c"], "moneda": "ARS", "var_dia": row.get("pct_change"),
                                    "compra": row.get("px_bid"), "venta": row.get("px_ask"), "fuente": "data912 (BYMA, puede tener demora)"}

    usa = safe(lambda: get_json("https://data912.com/live/usa_stocks"), errors, "data912 usa")
    if usa:
        for sym in ("GOOGL", "NVDA"):
            row = next((x for x in usa if x.get("symbol") == sym), None)
            if row and row.get("c"):
                p["assets"][sym + "_US"] = {"precio": row["c"], "moneda": "USD", "var_dia": row.get("pct_change"), "fuente": "data912 (Nasdaq)"}

    def bitget(sym):
        d = get_json(f"https://api.bitget.com/api/v2/spot/market/tickers?symbol={sym}")["data"][0]
        return {"precio": float(d["lastPr"]), "moneda": "USD", "var_dia": round(float(d.get("change24h") or 0) * 100, 2), "fuente": "Bitget"}

    btc = safe(lambda: bitget("BTCUSDT"), errors, "bitget BTC")
    if not btc:
        def cg():
            d = get_json("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd&include_24hr_change=true")["bitcoin"]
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


def catalog(prev, errors):
    """Lista pública de precios para buscar y agregar inversiones en la página.

    Formato compacto: {tipo: {símbolo: [precio, variación del día %]}}.
    Bonos, letras y ON cotizan cada 100 de valor nominal.
    """
    out = {}
    panels = {"cedear": "arg_cedears", "accion": "arg_stocks", "bono": "arg_bonds", "letra": "arg_notes", "on": "arg_corp"}

    def panel(tipo):
        rows = get_json(f"https://data912.com/live/{panels[tipo]}")
        syms = {r["symbol"] for r in rows}
        res = {}
        for r in rows:
            s, c = r.get("symbol"), r.get("c")
            if not s or not c:
                continue
            # En CEDEARs y acciones, las versiones en dólares (terminan en D o C) se omiten.
            if tipo in ("cedear", "accion") and len(s) > 2 and s[-1] in "DC" and s[:-1] in syms:
                continue
            res[s] = [c, r.get("pct_change")]
        return res

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {t: ex.submit(safe, lambda t=t: panel(t), errors, f"lista {t}") for t in panels}

        fc = ex.submit(safe, lambda: get_json("https://api.bitget.com/api/v2/spot/market/tickers")["data"], errors, "lista cripto")
        for t, f in futs.items():
            out[t] = f.result() or (prev.get("lista") or {}).get(t) or {}
        rows = fc.result()

    if rows:
        rows = [r for r in rows if r["symbol"].endswith("USDT") and float(r.get("lastPr") or 0) > 0]
        rows.sort(key=lambda r: -float(r.get("usdtVolume") or 0))
        # Los tokens de acciones (rNVDA, rSPY...) van aparte: Bitget les infla el volumen.
        es_tok = lambda r: r["symbol"].startswith("R") and r.get("openUtc") == "0"
        tok = [r for r in rows if es_tok(r)]
        coins = [r for r in rows if not es_tok(r)]
        pick = coins[:150] + tok[:80]
        out["cripto"] = {r["symbol"][:-4]: [float(r["lastPr"]), round(float(r.get("change24h") or 0) * 100, 2)] for r in pick}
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
CRIPTO = r"(bitcoin|btc|cripto|crypto|ethereum|stablecoin)"
REGLAS = [
    ("Tus inversiones", 3, EMP + r".*(earnings|results|quarter|guidance|revenue|beats|misses|resultados|trimestr|balance)|(earnings|results|resultados).*" + EMP,
     "Los resultados de la empresa suelen mover fuerte su precio."),
    ("Tus inversiones", 3, EMP + r".*(antitrust|lawsuit|ruling|judge|court|doj|ftc|fined?|regulat|probe|antimonopol|demanda|fallo|juez|multa|investigaci)|(antitrust|doj|ftc|eu|ue|juez|tribunal).*" + EMP,
     "Un fallo, una multa o una regulación puede cambiar el negocio de la empresa."),
    ("Tus inversiones", 3, r"(export (ban|curbs?|controls?|restrictions?)|chip (ban|curbs?|restrictions?)|restricci[oó]n.*chips|chips.*china|china.*chips)",
     "Las restricciones para vender chips pegan directo en las ventas de Nvidia."),
    ("Tus inversiones", 2, EMP + r".*(ceo|cfo|resigns?|steps down|appoint|renuncia|nuevo director|jensen huang|pichai)",
     "Un cambio en quién conduce la empresa puede cambiar su rumbo."),
    ("Tus inversiones", 2, EMP + r".*(plunge|soar|surge|tumble|sink|slump|jump|rall(y|ies)|record|sell-?off|desplom|se dispara|r[eé]cord|cae fuerte|sube fuerte)|(desplom|se dispara|se hunde|cae fuerte|sube fuerte).*" + EMP,
     "El precio ya se está moviendo fuerte."),
    ("Tus inversiones", 2, EMP + r".*(contract|deal|partnership|acqui|order|launch|unveil|acuerdo|contrato|adquisi|lanza|presenta)",
     "Un contrato grande o un lanzamiento puede cambiar lo que se espera de la empresa."),
    ("Tus inversiones", 1, EMP, "Habla de una empresa que tenés."),

    ("Mundo", 3, r"(\bfed\b|fomc|federal reserve|reserva federal).*((raises|cuts|lowers|holds|keeps|leaves) (interest )?rates|rate decision|decisi[oó]n de tasas|(sube|baja|recorta|mantiene) (la )?tasa)",
     "Las tasas de la Fed mueven todo: acciones, Bitcoin y dólar."),
    ("Mundo", 3, r"^(?!.*" + CRIPTO + r").*(bank (run|failure|collapse)|banking crisis|crisis bancaria|default|market crash|crash|colapso)",
     "Una crisis financiera hace caer a casi todo de golpe."),
    ("Mundo", 2, r"(central bank|banco central europeo|\becb\b|\bbce\b|bank of (england|japan)).*(hike|cut|raises|lowers|sube|baja|recorta)",
     "Cuando los bancos centrales suben las tasas, el mercado se aleja de las acciones y del cripto."),
    ("Mundo", 2, r"(\bfed\b|fomc|federal reserve|powell|reserva federal)", "Lo que dice la Fed anticipa sus próximas decisiones sobre las tasas."),
    ("Mundo", 2, r"^(?!.*(brazil|india|japan|\buk\b|britain|euro|germany|china|mexico|canada|australia|turkey|brasil|m[eé]xico|jap[oó]n|alemania)).*(inflation|\bcpi\b|\bpce\b|jobs report|payrolls|unemployment|jobless|inflaci[oó]n (de|en) (ee\.? ?uu|estados unidos)|empleo (de|en) (ee\.? ?uu|estados unidos))",
     "La inflación y el empleo de EE.UU. definen qué va a hacer la Fed."),
    ("Mundo", 2, r"(tariffs?|aranceles?|trade war|guerra comercial|sanctions?|sanciones)", "Los aranceles y los conflictos comerciales golpean a las tecnológicas."),
    ("Mundo", 2, r"(recession|recesi[oó]n|\bwar\b|guerra|invasion|invasi[oó]n|missile|misil|attack on|ataque)", "Los conflictos y la recesión asustan al mercado y lo hacen bajar."),
    ("Mundo", 2, r"(s&p 500|s&p|nasdaq|dow|wall street|stocks|acciones|bolsas?).*(plunge|tumble|sell-?off|record|rout|slump|soar|desplom|r[eé]cord|cae fuerte|se hunde)",
     "Cuando se mueve todo Wall Street, se mueven tus CEDEARs."),
    ("Mundo", 1, r"(china|bonos del tesoro|treasury yields?|bond yields?|liquidity|liquidez|petr[oó]leo|\boil\b|\bbce\b|\becb\b|bank of japan|bank of england|central banks?|bancos centrales|inflation|inflaci[oó]n)",
     "Afecta el clima de los mercados del mundo."),

    ("Argentina", 2, r"((bcra|banco central).*(tasa|reservas|compr|vend|medida|resoluci|norma|bandas?))|\bcepo\b|devalu|bandas? cambiari", "Afecta el valor del peso y el precio de tus CEDEARs en pesos."),
    ("Argentina", 2, r"(inflaci[oó]n.*(indec|mensual|anual|ipc|de (enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)))|\bindec\b",
     "La inflación argentina mueve tasas, dólar y lo que rinden tus pesos."),
    ("Argentina", 2, r"(riesgo pa[ií]s|\bfmi\b|\bimf\b|argentina.*(debt|bonds?|default)|deuda argentina|bonos argentinos|vencimientos? de deuda)",
     "Mide la confianza en Argentina: mueve bonos, acciones locales y dólar."),
    ("Argentina", 2, r"(cedears?|\bcnv\b|impuesto.*(financ|d[oó]lar|cripto|inversi)|ganancias.*inversi|blanqueo|retenciones)",
     "Puede cambiar cómo operás o cuánto pagás de impuestos."),
    ("Argentina", 1, r"(d[oó]lar.*(salt|dispar|r[eé]cord|sube|cae|baja|presi[oó]n)|brecha cambiaria|\bmep\b|contado con liqui|\bccl\b)",
     "Mueve cuánto valen tus pesos en dólares."),

    ("Cripto", 3, r"(" + CRIPTO[1:-1] + r"|exchange|bitget|binance|coinbase|kraken|okx|bybit|defi|tether).*(hack|exploit|insolv|bankrupt|quiebra|robo|stolen|drained|withdrawals? (halted|paused|frozen)|retiros (suspendidos|congelados))|(hack|exploit|insolv|bankrupt|quiebra).*(" + CRIPTO[1:-1] + r"|exchange|bitget|binance|coinbase)",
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
    r"(cathie wood|buffett|burry|ackman|pelosi|dalio|druckenmiller|saylor).*(buy|sell|dump|stake|bought|sold|compr|vend)|"
    r"d[oó]lar (blue )?hoy|minuto a minuto|a cu[aá]nto (cotiza|opera|cerr)|cotizaci[oó]n del d[oó]lar|precio del d[oó]lar|"
    r"stock market today|live updates?|en vivo|hor[oó]scopo|bitcoin hoy|precio del bitcoin hoy|cotizaci[oó]n (del|de) (btc|bitcoin)|most traded|movimientos en preapertura)",
    re.I,
)
ANTICIPA = re.compile(
    r"\b(ahead of|expected to|set to|poised to|plans? to|will (decide|meet|report|announce|vote)|next week|this week|preview|what to (watch|expect)|"
    r"se espera|podr[ií]a|prev[eé]|anticipa|antes de|la semana que viene|esta semana|ma[ñn]ana|se reunir[aá]|decidir[aá]|presentar[aá])\b",
    re.I,
)


def clasificar(i):
    """Le pone nivel (0 a 3), grupo, por qué importa y si anticipa algo que va a pasar."""
    t = i["titulo"]
    i.update(nivel=0, grupo="", por_que="", anticipa=False)
    mejor = None
    for g, n, rx, q in REGLAS:
        if rx.search(t) and (not mejor or n > mejor[1]):
            mejor = (g, n, q)
    if not mejor:
        return i
    pregunta = t.rstrip().endswith("?") and not re.match(r"\s*(¿\s*)?(por qu[eé]|why)\b", t, re.I)
    if DESCARTAR.search(t) or (pregunta and mejor[1] < 3):
        return i
    g = mejor[0]
    # Medios argentinos hablando de recesión, PBI o crisis sin nombrar otro país: es la economía argentina.
    if g == "Mundo" and i.get("fuente") in ("Ámbito", "Infobae") and not re.search(r"ee\.? ?uu|estados unidos|\bfed\b|wall street|china|europa|mundial|global|brasil", t, re.I):
        g = "Argentina"
    i.update(nivel=mejor[1], grupo=g, por_que=mejor[2], anticipa=bool(ANTICIPA.search(t)))
    return i


def palabras(t):
    return {w for w in re.findall(r"\w{4,}", t.lower())}


def misma_noticia(a, b):
    wa, wb = palabras(a), palabras(b)
    return bool(wa and wb) and len(wa & wb) / len(wa | wb) >= 0.5

NIVEL_EMOJI = {3: "🔴", 2: "🟠", 1: "🟡"}


def news(errors):
    items = []

    def one(feed):
        name, url = feed

        def read():
            root = ET.fromstring(get(url))
            out = []
            for it in root.iter("item"):
                title = (it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                if not title or not link:
                    continue
                out.append({"fuente": name, "titulo": title, "link": link,
                            "fecha": parse_date(it.findtext("pubDate"))})
                if len(out) >= 15:
                    break
            return out
        return safe(read, errors, f"rss {name}") or []

    # Todas las fuentes a la vez, para no esperar a la más lenta varias veces.
    with ThreadPoolExecutor(max_workers=len(FEEDS)) as ex:
        for got in ex.map(one, FEEDS):
            items.extend(got)
    for i in items:
        clasificar(i)
        i["importante"] = i["nivel"] > 0
    # La misma noticia en varias fuentes: queda una sola (la de mayor nivel, y si empatan la más nueva).
    items.sort(key=lambda i: (-i["nivel"], -(datetime.fromisoformat(i["fecha"]).timestamp() if i["fecha"] else 0)))
    uniq = []
    for i in items:
        if any(misma_noticia(i["titulo"], u["titulo"]) for u in uniq):
            continue
        uniq.append(i)
    uniq.sort(key=lambda i: i["fecha"] or "", reverse=True)
    imp = [i for i in uniq if i["nivel"]][:60]
    resto = [i for i in uniq if not i["nivel"]][:max(0, 80 - len(imp))]
    return sorted(imp + resto, key=lambda i: i["fecha"] or "", reverse=True)


def telegram(text, errors):
    if not (TG_TOKEN and TG_CHAT):
        return False
    body = urllib.parse.urlencode({"chat_id": TG_CHAT, "text": text, "disable_web_page_preview": "true"}).encode()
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
    return v and not v.get("viejo") and v.get("precio")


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
    if stale:
        series = {}

        def ced(sym):
            rows = get_json(f"https://data912.com/historical/cedears/{sym}")
            return {r["date"]: r["c"] for r in rows[-HIST_DAYS:] if r.get("c")}

        def bitget_days(sym):
            rows = get_json(f"https://api.bitget.com/api/v2/spot/market/candles?symbol={sym}&granularity=1day&limit={HIST_DAYS}")["data"]
            return {datetime.fromtimestamp(int(r[0]) / 1000, timezone.utc).strftime("%Y-%m-%d"): float(r[4]) for r in rows}

        def mep_days():
            rows = get_json("https://api.argentinadatos.com/v1/cotizaciones/dolares/bolsa")
            return {r["fecha"]: r["venta"] for r in rows[-HIST_DAYS:] if r.get("venta")}

        for key, fn in (("GOOGL", lambda: ced("GOOGL")), ("NVDA", lambda: ced("NVDA")),
                        ("BTC", lambda: bitget_days("BTCUSDT")), ("rNVDA", lambda: bitget_days("RNVDAUSDT")),
                        ("mep", mep_days)):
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
        HIST.write_text(json.dumps(h, separators=(",", ":")), encoding="utf-8")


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


def _viejo(a, k, horas, now):
    try:
        return now - datetime.fromisoformat(a[k]) > timedelta(hours=horas)
    except Exception:
        return True


def agenda(prev, errors):
    """Calendario económico de la semana: los datos de EE.UU. que más mueven el mercado."""
    a = dict(prev.get("agenda") or {})
    now = datetime.now(timezone.utc)

    if _viejo(a, "eventos_t", 4, now):
        ev = safe(lambda: get_json("https://nfs.faireconomy.media/ff_calendar_thisweek.json"), errors, "calendario económico")
        if ev is not None:
            out = []
            for x in ev:
                if x.get("impact") != "High" or x.get("country") != "USD":
                    continue
                try:
                    f = datetime.fromisoformat(x["date"]).astimezone(timezone.utc).isoformat(timespec="minutes")
                except Exception:
                    continue
                n, q = nombre_evento(x.get("title", ""))
                out.append({"fecha": f, "nombre": n, "que": q, "original": x.get("title"),
                            "esperado": x.get("forecast") or "", "anterior": x.get("previous") or ""})
            a["eventos"] = out
            a["eventos_t"] = now.isoformat(timespec="seconds")

    a.pop("resultados", None)
    a.pop("resultados_t", None)
    return a


def linea_noticia(i):
    """🟠 Argentina · título (fuente) + por qué importa + link."""
    em = NIVEL_EMOJI.get(i.get("nivel") or 1, "🟡")
    cab = f"{em} {i.get('grupo') or 'Noticia'}" + (" · ⏭ lo que viene" if i.get("anticipa") else "")
    pq = f"\n   Por qué importa: {i['por_que']}" if i.get("por_que") else ""
    return f"{cab}\n{i['titulo']} ({i['fuente']}){pq}\n   {i['link']}\n"


def armar_resumen(p, a, noticias, ahora_ar, turno):
    """Un solo mensaje con precios, datos de EE.UU. que vienen y noticias importantes juntadas."""
    ar = timezone(timedelta(hours=-3))
    icono = {"8:30": "☀️", "9": "☀️", "13": "🕐", "16": "🕓"}.get(turno, "🗞")
    L = [f"{icono} Resumen de las {turno} h", ""]

    def var(v):
        x = v.get("var_dia")
        return f" ({x:+.1f}% hoy)".replace(".", ",") if isinstance(x, (int, float)) else ""
    pr = []
    for k, nom, cur in (("GOOGL", "Google", "$"), ("NVDA", "Nvidia", "$"), ("BTC", "Bitcoin", "US$")):
        v = p["assets"].get(k)
        if v and v.get("precio"):
            pr.append(f"• {nom}: {cur} {fmt(v['precio'])}{var(v)}")
    mep = (p["fx"].get("mep") or {}).get("venta")
    if mep:
        pr.append(f"• Dólar MEP: $ {fmt(mep)}")
    if pr:
        L += ["Precios ahora:"] + pr + [""]

    hoy, man = [], []
    for e in a.get("eventos") or []:
        f = datetime.fromisoformat(e["fecha"]).astimezone(ar)
        extra = f" (se espera {e['esperado']})" if e.get("esperado") else ""
        if f.date() == ahora_ar.date() and f >= ahora_ar - timedelta(minutes=30):
            hoy.append(f"• {f:%H:%M} · {e['nombre']}{extra}")
        elif turno == "16" and f.date() == ahora_ar.date() + timedelta(days=1):
            man.append(f"• {f:%H:%M} · {e['nombre']}{extra}")
    if hoy:
        L += ["Datos de EE.UU. que pueden mover el mercado hoy:"] + hoy + [""]
    if man:
        L += ["Mañana:"] + man + [""]

    if noticias:
        L.append("Noticias desde el último resumen:")
        for i in sorted(noticias, key=lambda i: -(i.get("nivel") or 1))[:5]:
            L.append(linea_noticia(i))
        if len(noticias) > 5:
            L.append(f"(y {len(noticias) - 5} más en la página)")
        L.append("")
    elif not hoy and not man:
        L += ["Sin noticias importantes desde el último resumen.", ""]
    L.append("Ver todo: https://narigon-debug.github.io/tablero-inversiones/")
    return "\n".join(L)


def main():
    errors = []
    prev = load(DATA, {})
    state = load(STATE, {"base": {}, "news_seen": []})
    p = prices(prev, errors)
    n = news(errors) or prev.get("noticias") or []  # si fallan todas, quedan las últimas
    safe(lambda: history(p, errors), errors, "historial")
    lista = catalog(prev, errors) if not os.environ.get("SOLO_AVISOS") else (prev.get("lista") or {})
    ag = agenda(prev, errors)

    sent = 0
    tg_on = bool(TG_TOKEN and TG_CHAT)
    if tg_on and not state.get("tg_ok"):
        if telegram(f"✅ Tablero de inversiones conectado. Te aviso al instante si un precio se mueve ±{ALERT_PCT:g}%, las noticias críticas al momento, y el resto en un resumen a las 9, 13 y 16 h (fines de semana, 8:30 h).", errors):
            state["tg_ok"] = True

    # Avisos de precio: ±ALERT_PCT desde el último aviso.
    for key, (label, cur) in WATCH.items():
        val = value_of(p, key)
        if not val:
            continue
        base = state["base"].get(key)
        if not base:
            state["base"][key] = val
            continue
        ch = (val / base - 1) * 100
        if abs(ch) >= ALERT_PCT:
            arrow = "📈" if ch > 0 else "📉"
            pc = f"{ch:+.1f}".replace(".", ",")
            msg = (f"{arrow} {label}: {pc}% desde el último aviso\n"
                   f"Ahora {cur} {fmt(val)} (antes {cur} {fmt(base)})")
            if not tg_on or telegram(msg, errors):
                state["base"][key] = val
                sent += tg_on

    # Noticias importantes nuevas: no se mandan sueltas, se juntan para el próximo resumen.
    seen = set(state.get("news_seen") or [])
    first_run = not seen
    pend = list(state.get("news_pend") or [])
    for i in n:
        h = hashlib.sha1(i["titulo"].encode("utf-8")).hexdigest()[:12]
        if h not in seen:
            seen.add(h)
            if i["nivel"] and not first_run:
                pend.append({k: i[k] for k in ("titulo", "fuente", "link", "nivel", "grupo", "por_que", "anticipa")})
    state["news_seen"] = list(seen)[-800:]

    # Las 🔴 críticas van al instante (como mucho 4 por día); el resto espera al próximo resumen.
    hoy = datetime.now(timezone(timedelta(hours=-3))).date().isoformat()
    if state.get("criticas_dia") != hoy:
        state["criticas_dia"], state["criticas_n"] = hoy, 0
    queda = []
    for i in pend:
        if tg_on and i.get("nivel") == 3 and not i.get("enviada") and state["criticas_n"] < 4:
            if telegram("🔴 NOTICIA CRÍTICA\n" + linea_noticia(i), errors):
                state["criticas_n"] += 1
                sent += 1
                continue
        queda.append(i)
    state["news_pend"] = queda[-30:]

    # Resúmenes: 9, 13 y 16 h (hora Argentina) los días hábiles; 8:30 h los fines de semana.
    ahora_ar = datetime.now(timezone(timedelta(hours=-3)))
    turnos = ("9", "13", "16") if ahora_ar.weekday() < 5 else ("8:30",)
    minutos = lambda t: int(t.split(":")[0]) * 60 + (int(t.split(":")[1]) if ":" in t else 0)
    ahora_min = ahora_ar.hour * 60 + ahora_ar.minute
    turno = max([t for t in turnos if minutos(t) <= ahora_min], key=minutos, default=None)
    clave = f"{ahora_ar.date().isoformat()} {turno}"
    if tg_on and turno is not None and ahora_min < minutos(turno) + 120 and state.get("ult_resumen") != clave:
        if telegram(armar_resumen(p, ag, state["news_pend"], ahora_ar, turno), errors):
            state["ult_resumen"] = clave
            state["news_pend"] = []
            sent += 1

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data = {
        "actualizado": now,
        "fx": p["fx"],
        "assets": p["assets"],
        "noticias": n,
        "lista": lista,
        "agenda": ag,
        "telegram_activo": tg_on,
        "umbral_aviso": ALERT_PCT,
        "errores": errors,
    }
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK {now} · activos {len(p['assets'])} · dólares {len(p['fx'])} · noticias {len(n)} · telegram {sent} · errores {len(errors)}")
    for e in errors:
        print("  -", e)
    if not p["assets"] and not p["fx"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
