"""Noticias importantes de cada empresa de la lista de acciones, y de las criptos más conocidas -> noticias.json
Lo que se guarda para la ficha de cada empresa -> destacadas.json: "n", las 5 más importantes del último año; "m", hasta 12 de los últimos 3 meses; "b", cuándo presenta el próximo balance. El bot no lo usa

Se bajan las de TODAS las empresas, a propósito: el repositorio es público, y así no se sabe cuáles sigue el usuario.
La app muestra solo las elegidas (lo guarda cada dispositivo) y el bot manda las que se le pidieron (lista cifrada en state.json).
La fuente (Yahoo Finance) trae sobre todo opiniones y publicidad: acá pasa solo un hecho concreto sobre esa empresa.
"""
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from elegir import FLOJOS, fiel
from solidez import PAIS, bolsa, pide

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "noticias.json")
UA = {"User-Agent": "tablero-inversiones"}
DIAS, POR_EMPRESA = 14, 4
ANIO, A_MANO, DEL_ANIO = os.path.join(RAIZ, "destacadas.json"), os.path.join(RAIZ, "scripts", "noticias_texto.json"), 5
MESES, EN_MESES = 90, 12
# Cuánto pesa cada tipo para quedar entre las del año. Los resultados salen cada tres meses y pasan rápido: pesan menos y entran dos como mucho.
PESA = {"Juicios y multas": 5, "Deuda y riesgo": 5, "Quién la maneja": 5, "Compra o venta de empresas": 4, "Medicamentos": 4, "Permisos y reglas": 4, "Cómo opera": 3, "Resultados": 2, "Dividendo y acciones": 2}

# Otros nombres con los que aparece en los títulos. El resto se busca por el nombre de la lista.
ALIAS = {"GOOGL": ["Alphabet"], "KO": ["Coke"], "BRK.B": ["Berkshire Hathaway"], "PEP": ["PepsiCo"], "TSM": ["Taiwan Semiconductor"], "XOM": ["ExxonMobil"],
         "MSTR": ["MicroStrategy"], "KEEL": ["Keel Infrastructure", "Bitfarms"], "MGLU3": ["Magalu"], "PDD": ["PDD Holdings", "Temu"], "COST": ["Costco"], "VZ": ["Verizon"],
         "COIN": ["Coinbase"], "F": ["Ford"], "GM": ["GM"], "HON": ["Honeywell"], "HOOD": ["Robinhood"], "GILD": ["Gilead"], "ASR": ["Asur"], "PAC": ["Grupo Aeroportuario del Pacifico"],
         "AMX": ["America Movil"], "ITUB": ["Itau"], "VIV": ["Telefonica Brasil", "Vivo"], "TIMB": ["TIM SA", "TIM S.A."], "AKO.B": ["Embotelladora Andina"], "SBS": ["Sabesp"],
         "CAAP": ["Corporacion America"], "B3SA3": ["B3 SA"], "RDOR3": ["Rede D'Or"], "BMY": ["Bristol Myers", "Bristol-Myers"], "BAC": ["BofA"], "LMT": ["Lockheed Martin"],
         "USB": ["US Bancorp", "U.S. Bancorp"], "BNY": ["BNY"], "MUFG": ["MUFG"], "BSBR": ["Banco Santander Brasil"], "WDC": ["Western Digital"], "MRSH": ["Marsh McLennan"], "KEP": ["KEPCO"],
         "SHEL": ["Shell"], "B": ["Barrick"], "DE": ["John Deere"], "ANF": ["Abercrombie & Fitch"], "MRVL": ["Marvell"], "ASTS": ["AST SpaceMobile"], "NBIS": ["Nebius"], "RIOT": ["Riot"], "BKNG": ["Booking Holdings"]}
# Nombres que también son una palabra común en inglés: solo cuentan si abren el título o van con la sigla entre paréntesis
COMUN = {"TGT", "XYZ", "SNAP", "ROST", "SE", "ARM", "SNA", "V", "MA", "ZM", "DOW", "MSTR", "PRIO3", "CLS", "ONDS", "ING", "RIO", "XP", "NOW", "META", "IBKR", "CCL", "LIN", "RACE", "VALE", "HUT", "VIST", "AVY", "IP", "C", "CEG", "MOS", "RIOT"}

ACCION = r"(?:beats?|miss(?:es|ed)?|tops?|topped|ris(?:es|e|ing)|rose|falls?|fell|drops?|dropped|jumps?|jumped|slumps?|plunges?|surges?|climbs?|cuts?|rais(?:es|ed)|lowers?|lowered|lifts?|lifted|hikes?|reports?|reported|posts?|posted|swings?|warns?|warned|trims?|reaffirms?|withdraws?|slides?|grows?|grew|doubles?|narrows?|widens?|exceeds?|declines?)"
TIPOS = [
    ("Juicios y multas", r"\b(lawsuits?|su(?:es|ed|ing)|probes?|investigat\w+|fraud(?! (?:prevention|detection|protection))|fine[sd]?|antitrust|settle(?:s|d|ment)|recalls?|subpoena\w*|jury verdict|indict\w*|restat(?:es|ed|ement)|sanction\w*|bribery|on trial|court|judge|penalt(?:y|ies)|guilty|whistleblower|jury|violated)\b"),
    ("Deuda y riesgo", r"\b(bankruptcy|chapter 11|default(?:s|ed)?|moody'?s|fitch|junk|credit rating|going concern|debt (?:offering|restructuring)|restructur\w+|delist\w*|(?:senior|convertible) notes)\b"),
    ("Medicamentos", r"\b(?:trials?|study|drug|therapy)\b.*\b(?:fail(?:s|ed)?|miss(?:es|ed)?|meets?|met|succeeds?|halt(?:s|ed)?)\b|\b(?:fda|ema)\b"),
    ("Quién la maneja", r"\b(ceo|cfo|chief (?:executive|financial)|chair(?:man|woman)?)\b.*\b(steps? down|resign\w*|depart\w*|retir\w+|ous?t\w*|fired|replac\w+|succe\w+|leav(?:es|ing)|names?|named|appoint\w*|dies)\b|\b(names?|named|appoints?|ousts?|fires?)\b.*\b(ceo|cfo|chief (?:executive|financial)|chair(?:man|woman)?)\b"),
    ("Compra o venta de empresas", r"\b(acquir\w+|acquisition|merg(?:er|es|ing)|takeover|buyout|spin-?offs?|spins? off|divest\w*|to buy|agrees to (?:buy|sell)|(?:sells?|sold|buys?|takes?) (?:its|a|an|the|\d+%)?.{0,30}\b(?:stake|unit|business|division))\b"),
    ("Permisos y reglas", r"\b(regulators?|export (?:curbs?|controls?|licen[sc]es?)|tariffs?|banned|bans?)\b|\b(approv(?:es|ed|al)|rejects?|rejected|blocks?|blocked)\b"),
    ("Resultados", r"\b(q[1-4]|(?:first|second|third|fourth)[- ]quarter|quarter(?:ly)?|earnings|full[- ]year|fiscal|annual|guidance|outlook|forecasts?|profits?|revenues?|sales|net income)\b.*\b" + ACCION + r"\b|\b" + ACCION + r"\b.*\b(q[1-4]|quarter(?:ly)?|earnings|guidance|outlook|forecasts?|profits?|revenues?|net income|sales)\b"),
    ("Dividendo y acciones", r"\b(cuts?|suspends?|slash(?:es)?|raises?|hikes?|increases?|boosts?|eliminates?|resumes?|declares?)\b.{0,25}\bdividend\b|\bstock split\b|\b(announces?|authorizes?|launches?|approves?|completes?)\b.{0,40}\b(buyback|repurchase)\b|\b(share|stock|equity) (sale|offering)\b"),
    ("Cómo opera", r"\b(layoffs?|lay(?:s|ing)? off|job cuts?|cuts? .{0,20}(?:jobs|workforce)|(?<!US )(?<!U\.S\. )(?<!air )(?<!military )(?<!drone )(?<!missile )strikes?(?! (?:(?:a|new|multi\S*) )?(?:deal|agreement|pact|partnership|on|against|back|gold|oil))|cyber-?attack|hack(?:ed)?|data breach|outage|explosion|shut(?:s|ting)? down|halts?|halted|suspends? production|clos(?:es|ing) .{0,20}(?:plants?|stores|factor\w+))\b"),
]
TIPOS = [(n, re.compile(r, re.I)) for n, r in TIPOS]
# Opiniones, recomendaciones, listas, resúmenes automáticos y avisos de estudios de abogados
FUERA = re.compile(
    r"\?|\b(should|could|might|may|would|why|how|what|here'?s|better|best|worst|top|versus|vs\.?|opinion|analysts?|price target|fair value|valuation|undervalued|overvalued|upside|downside|bull(?:ish)?|bear(?:ish)?|"
    r"retirees?|millionaire|cramer|buffett|zacks|trending|etfs?|portfolio|investors?|investing|to watch|watchlist|stocks|reasons?|dividend stock|passive income|yield|"
    r"transcript|call highlights|preview|ahead of|to report|set to|expected|expects|insiders?|transactions?|director sold|law firm|shareholder alert|class action|deadline|lost money|encourages|reminds?|"
    r"rosen|pomerantz|levi & korsinsky|hagens berman|market report|market size|cagr|by 20[2-9]\d|\$10,?000|\$1,?000|russell|joins|options|short interest|technical|rsi|52-week|all-time high|outpaces|gains? (?:from|as)|"
    r"s&p 500|former|supplier|investigator|resubmits|strategic alliance|predicts?|chances?|odds|overweight|underweight|initiat\w+|upgrad\w+|(?:wells fargo|jpmorgan|morgan stanley|goldman|barclays|citi|bofa|ubs|mizuho|needham|jefferies|oppenheimer|keybanc|piper) (?:says|sees|cuts|raises|lifts|lowers|keeps|maintains|downgrades)|story|narrative|setup|case for|catalysts?|play|bet|forecast to grow|to buy and|(?:to|stocks? to) avoid|fires back|stock movers|equals about|derivative|redemption of)\b", re.I)
MALAS = ("fool.com", "trefis.com", "247wallst.com", "tikr.com", "marketbeat.com", "barchart.com", "stocktwits.com", "advfn.com", "gurufocus.com", "insidermonkey.com", "benzinga.com/insights", "simplywall.st")

# Criptos que se pueden pedir por Telegram ("noticias SOL"). La clave lleva "cripto:" para no confundirla con la sigla de una acción.
MONEDAS = [{"t": "cripto:" + s, "s": s, "n": n} for s, n in (("BTC", "Bitcoin"), ("ETH", "Ethereum"), ("SOL", "Solana"), ("XRP", "XRP"), ("DOGE", "Dogecoin"), ("ADA", "Cardano"), ("BNB", "BNB"),
                                                             ("LTC", "Litecoin"), ("LINK", "Chainlink"), ("AVAX", "Avalanche"), ("TRX", "Tron"), ("DOT", "Polkadot"))]
TIPOS_C = [
    ("Hackeos y fallas", r"\b(hack(?:s|ed|ers?)?|exploit(?:s|ed)?|drain(?:s|ed)|stolen|steals?|security (?:incident|breach|flaw)|outage|vulnerabilit\w+|halt(?:s|ed)|goes down|froze|frozen|freezes)\b"),
    ("Leyes y permisos", r"\b(sec|cftc|regulators?|regulation|court|judge|lawsuits?|sues?|sued|senate|congress|bill|law|ban(?:s|ned)?|approv(?:es|ed|al)|rejects?|rejected|licen[sc]es?|sanction\w*|tax(?:es)?)\b"),
    ("Fondos y compras grandes", r"\betfs?\b.*\b(inflows?|outflows?|launch\w*|files?|filed|filing|debuts?|record)\b|\b(inflows?|outflows?)\b.*\betfs?\b|\b(buys?|bought|sells?|sold|acquires?|moves?|moved|dumps?|offloads?)\b.*(?:\$\s?\d[\d.,]*\s?(?:billion|bn|b)\b|\$\s?\d{3,}(?:\.\d+)?\s?(?:million|m)\b|\b\d\d%)"),
    ("Cambios en la red", r"\b(upgrades?|hard fork|mainnet|goes live|halving|token burn|burns|unlock(?:s|ed)?|delist\w*|lists?|listing)\b"),
    ("Movimiento fuerte", r"\b(tops?|hits?|drops?|falls?|fell|slides?|sinks?|plunges?|tumbles?|crash(?:es|ed)?|surges?|jumps?|soars?|climbs?|rall(?:y|ies)|breaks?|reclaims?|loses?|slips?)\b.*(?:\$\s?\d|\d%|\brecord\b|\b(?:lowest|highest)\b|\b(?:low|high)\b)"),
]
TIPOS_C = [(n, re.compile(r, re.I)) for n, r in TIPOS_C]
FUERA_C = re.compile(
    r"\?|\b(should|could|might|may|would|why|how|what|here'?s|better|best|worst|top \d+|\d+ (?:cryptos?|altcoins|reasons?|things)|versus|vs\.?|opinion|analysts?|price target|undervalued|overvalued|bull(?:ish)?|bear(?:ish)?|"
    r"millionaire|cramer|buffett|trending|to watch|watchlist|reasons?|passive income|transcript|preview|ahead of|set to|expected|expects|law firm|class action|deadline|prediction|predicts?|forecasts?|chances?|odds|technical|rsi|"
    r"chatgpt|gemini|grok|claude|ai (?:says|sees)|veteran|schiff|says|warns?|flags|signals?|support|resistance|the year in|year in review|crypto market today|before the bell|story|narrative|setup|case for|catalysts?|play|bet|life-changing|"
    r"identifies|explained|guide|review|market (?:report|size)|worth|community|path to|on track|eyes|poised|buys no|zero|presale|meme ?coins?|futures lower|still can'?t)\b", re.I)


def empresas():
    h = open(os.path.join(RAIZ, "empresas.html"), encoding="utf-8").read()
    return json.loads(re.search(r"^const D=(.*);\r?$", h, re.M).group(1))


def simbolo(d):
    if d["t"].startswith("cripto:"):  # una cripto
        return d["s"] + "-USD"
    m, s = d["e"].split("-", 1)
    return s + ".SA" if m == "BMFBOVESPA" else s + ".DE" if m == "XETR" else d["t"].replace(".", "-")


def nombres(d):
    if d["t"].startswith("cripto:"):
        return [d["n"]] + ([d["s"]] if d["s"] != d["n"] else [])
    n = re.sub(r"\s*\(.*?\)", "", d["n"]).strip()
    return [x for x in dict.fromkeys([n] + ALIAS.get(d["t"], []))]


def habla_de(tit, d):
    """¿El título es sobre esta empresa y no solo la nombra? Va al principio, con su sigla, o es a quien le pasó algo."""
    t = tit.replace("’", "'")
    if d["t"].startswith("cripto:"):  # una cripto: que no haya otra nombrada antes
        P = sorted((x.start(), m["s"]) for m in MONEDAS for x in [re.search(r"(?<![\w&-])(?:" + re.escape(m["n"]) + "|" + m["s"] + r")(?![\w&]|-linked)", t)] if x)
        return bool(P) and P[0][1] == d["s"]
    if re.search(r"[(:]\s?" + re.escape(d["t"].replace("-", ".")) + r"\)", t):
        return True
    for n in nombres(d):
        x = re.search(r"(?<![\w&-])" + re.escape(n) + r"(?![\w&]|-\w)", t)
        if x and (x.start() < 4 or (d["t"] not in COMUN and x.start() < 45)):
            return True
    return False


def clase(tit, d):
    if d["t"].startswith("cripto:"):
        return next((n for n, r in TIPOS_C if r.search(tit)), None) if not FUERA_C.search(tit) and habla_de(tit, d) else None
    if FUERA.search(tit) or not habla_de(tit, d):
        return None
    return next((n for n, r in TIPOS if r.search(tit)), None)


def bajar(d):
    url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={urllib.parse.quote(simbolo(d))}&region=US&lang=en-US"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        raw = r.read()
    return leer(re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw), d)


def leer(raw, d):
    out = []
    for it in ET.fromstring(raw).iter("item"):
        tit = html.unescape(re.sub(r"\s+", " ", it.findtext("title") or "")).strip()
        link = (it.findtext("link") or "").strip()
        host = urllib.parse.urlsplit(link).hostname or ""
        try:
            f = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except Exception:
            continue
        if not tit or not link.startswith("https://") or any(host.endswith(m) or m in link for m in MALAS):
            continue
        c = clase(tit, d)
        if c:
            out.append({"t": tit[:220], "c": c, "l": link.split("?")[0], "f": f.isoformat(timespec="minutes"), "s": host.replace("www.", "")})
    return out


VACIAS = set("the and for with from after over into its amid says said will has have been this that new more than deal company companies stock shares inc corp group update".split())


def palabras(t, d):
    propias = {w for n in nombres(d) for w in re.findall(r"[a-z0-9]{3,}", n.lower())} | {d["t"].lower()}
    return {w[:6] for w in re.findall(r"[a-z0-9]{3,}", t.lower()) if w not in VACIAS and w not in propias}


def nombradas(x, d):
    """Otras empresas o productos que nombra el título (con mayúscula, después de la primera palabra)."""
    return {w.lower() for w in re.findall(r"(?<=\s)[A-Z][A-Za-z]{4,}", x.get("o") or x["t"])} & {w for w in re.findall(r"[a-z]{5,}", (x.get("o") or x["t"]).lower()) if w[:6] in palabras(x.get("o") or x["t"], d)} - {"stake", "acquisition", "acquire", "completes", "approval", "lawsuit", "quarter", "revenue", "earnings", "china", "profit", "drops", "raises", "court", "judge", "settlement"}


def sin_repetir(L, d):
    """La misma noticia contada por varios diarios queda una sola vez: la primera que salió."""
    out = []
    for x in sorted(L, key=lambda x: x["f"]):
        w = palabras(x.get("o") or x["t"], d)
        cerca = lambda y: abs((datetime.fromisoformat(x["f"]) - datetime.fromisoformat(y["f"])).days) <= 5
        if any(x["l"] == y["l"] or (cerca(y) and (len(w & palabras(y.get("o") or y["t"], d)) >= 2 or (x["c"] == y["c"] and nombradas(x, d) & nombradas(y, d)))) for y in out):
            continue
        out.append(x)
    return out[::-1]


def traducir(t):
    """MyMemory, el mismo traductor que usa update.py. Si no contesta, queda en inglés."""
    q = urllib.parse.quote(t[:450])
    with urllib.request.urlopen(urllib.request.Request(f"https://api.mymemory.translated.net/get?q={q}&langpair=en%7Ces-AR", headers=UA), timeout=15) as r:
        j = json.loads(r.read().decode("utf-8"))
    es = html.unescape((j.get("responseData") or {}).get("translatedText") or "")
    return fiel(t, es) if j.get("responseStatus") == 200 and es and es.upper() != es and "MYMEMORY" not in es.upper() else None


def sanas(n):
    """Lo guardado antes: si la traducción cambió una cifra, se corrige o vuelve al original para traducirlo de nuevo."""
    for x in (x for L in n.values() if isinstance(L, list) for x in L if isinstance(x, dict) and isinstance(x.get("o"), str) and isinstance(x.get("t"), str)):
        x["t"] = fiel(x["o"], x["t"]) or x["o"]
        if x["t"] == x["o"]:
            del x["o"]
    return n


def juntar(antes, nuevas, E, ahora):
    """Suma lo nuevo a lo que ya había (con su traducción), saca lo viejo y deja hasta POR_EMPRESA por empresa."""
    lim = (ahora - timedelta(days=DIAS)).isoformat()
    n = {}
    for d in E:
        va = antes.get(d["t"])
        va = [x for x in va if isinstance(x, dict) and all(isinstance(x.get(k), str) for k in "tclfs") and (not x.get("o") or clase(x["o"], d))] if isinstance(va, list) else []
        ya = {x["l"] for x in va}
        L = [x for x in va + [x for x in nuevas.get(d["t"], []) if x["l"] not in ya] if lim <= x["f"] <= (ahora + timedelta(hours=1)).isoformat()]
        L = sin_repetir(L, d)[:POR_EMPRESA]
        if L:
            n[d["t"]] = L
    return n


def vale(x):
    """Puntos para quedar entre las del año: el tipo, si habla de miles de millones y si la cargamos a mano desde la página oficial."""
    o = x.get("o") or x["t"]
    return PESA.get(x["c"], 0) + (1 if re.search(r"billion|\bbn\b|miles? de millones|mil millones", o, re.I) else 0) + (1 if re.search(r"\bCEO\b|chief executive", o) else 0) + (2 if x.get("m") else 0)


def unir(*listas):
    """Una vez cada nota, por su link. Si una copia ya está traducida, queda esa."""
    u = {}
    for x in (x for L in listas for x in L):
        if isinstance(x, dict) and all(isinstance(x.get(k), str) for k in "tclfs") and (x["l"] not in u or x.get("o") and not u[x["l"]].get("o")):
            u[x["l"]] = x
    return list(u.values())


def guardadas(antes, hoy, mano, E, ahora):
    """(las 5 del año, las de 3 meses) de cada empresa, de la más nueva a la más vieja. Junta lo que ya estaba, lo de hoy y lo cargado a mano."""
    hace = lambda dias: (ahora - timedelta(days=dias)).isoformat()
    lim, lim3, nuevo, fin, anio, meses = hace(365), hace(MESES), hace(DIAS), (ahora + timedelta(hours=1)).isoformat(), {}, {}
    for d in E:
        t = d["t"]
        M = [{**x, "f": x["f"][:10] + "T12:00+00:00", "m": 1} for x in mano.get(t, [])]
        va = [x for x in unir(*[(a.get(t) or []) for a in antes], hoy.get(t, [])) if not x.get("m") and clase(x.get("o") or x["t"], d)]
        L = sin_repetir([x for x in unir(M, va) if lim <= x["f"] <= fin and x["c"] in PESA], d)
        res, el = 0, []
        for x in sorted((x for x in L if x.get("m") or not FLOJOS.search(x["l"]) and not re.search(r"\((?:Nasdaq\w*|NYSE\w*):", x.get("o") or x["t"])), key=lambda x: (vale(x), x["f"]), reverse=True):
            res += x["c"] == "Resultados"
            if len(el) < DEL_ANIO and (x["c"] != "Resultados" or res <= 2):
                el.append(x)
        # las de las últimas dos semanas quedan siempre; de las demás, las que más pesan
        ul = sorted((x for x in L if x["f"] >= lim3), key=lambda x: (x["f"] >= nuevo, vale(x), x["f"]), reverse=True)[:EN_MESES]
        for donde, q in ((anio, el), (meses, ul)):
            if q:
                donde[t] = sorted(q, key=lambda x: x["f"], reverse=True)
    return anio, meses


def fechas(E, antes, hoy):
    """Cuándo presenta el próximo balance cada una, según TradingView: {sigla: AAAA-MM-DD}. Es una fecha aproximada hasta que la empresa la confirma. Si no contesta, quedan las de antes."""
    b, M = {t: f for t, f in antes.items() if isinstance(f, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", f)}, {}
    for d in E:
        e, s = bolsa(d)
        M.setdefault(PAIS.get(e, ("america",))[0], {})[f"{e}:{s}"] = d["t"]
    for m, T in M.items():
        try:
            for x in pide(f"https://scanner.tradingview.com/{m}/scan", {"symbols": {"tickers": list(T)}, "columns": ["earnings_release_next_date"], "range": [0, len(T)]}, 40)["data"]:
                v = x["d"][0]
                f = datetime.fromtimestamp(v, timezone.utc).date() if isinstance(v, (int, float)) and v > 1e9 else None
                if f and x["s"] in T and hoy <= f <= hoy + timedelta(days=200):
                    b[T[x["s"]]] = f.isoformat()
        except Exception as e:
            print(f"::warning::No se pudieron leer las fechas de los balances ({m}): {type(e).__name__}. Quedan las de antes")
    return {t: b[t] for t in sorted(b) if t in {d["t"] for d in E} and b[t] >= (hoy - timedelta(days=10)).isoformat()}


def abrir(ruta, clave=None):
    try:
        j = json.load(open(ruta, encoding="utf-8"))
        j = j[clave] if clave else j
        return j if isinstance(j, dict) else {}
    except Exception:
        return {}


def guardar(ruta, ahora, **n):
    open(ruta, "w", encoding="utf-8", newline="\n").write(json.dumps({"f": ahora.isoformat(timespec="minutes"), **n}, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace('"],"', '"],\n"').replace('}],"', '}],\n"') + "\n")


def main():
    E, ahora = empresas() + MONEDAS, datetime.now(timezone.utc)
    antes = sanas(abrir(SALIDA, "n"))

    def una(d):
        try:
            return d["t"], bajar(d)
        except Exception:
            return d["t"], None
    with ThreadPoolExecutor(6) as ex:
        R = dict(ex.map(una, E))
    fallas = sum(v is None for v in R.values())
    if fallas > len(E) / 2:
        print(f"::warning::La fuente de noticias no respondió ({fallas} de {len(E)}): quedan las anteriores")
        return
    n = juntar(antes, {k: v for k, v in R.items() if v}, E, ahora)
    E2, G = empresas(), abrir(ANIO)
    antes2 = [sanas(x) for x in (G.get("n"), G.get("m")) if isinstance(x, dict)]
    anio, meses = guardadas(antes2, {t: unir(n.get(t, []), R.get(t) or []) for t in R}, abrir(A_MANO), E2, ahora)
    pend = {}  # una noticia puede estar en dos empresas o en dos listas: se traduce una vez. Primero lo que usa el bot
    for x in (x for J in (n, anio, meses) for L in J.values() for x in L if not x.get("o") and not x.get("m")):
        pend.setdefault(x["t"], []).append(x)

    def tr(t):
        try:
            return t, traducir(t)
        except Exception:
            return t, None
    with ThreadPoolExecutor(4) as ex:
        listas = 0
        for t, es in ex.map(tr, list(pend)[:60]):
            if es:
                listas += 1
                for x in pend[t]:
                    x["o"], x["t"] = t, es
    guardar(SALIDA, ahora, n=n)
    b = fechas(E2, G.get("b") if isinstance(G.get("b"), dict) else {}, ahora.date())
    guardar(ANIO, ahora, n=anio, m=meses, b=b)
    print(f"destacadas.json: del año, {sum(map(len, anio.values()))} de {len(anio)} empresas · de 3 meses, {sum(map(len, meses.values()))} de {len(meses)} · fechas de balance, {len(b)} de {len(E2)}")
    print(f"noticias.json: {sum(map(len, n.values()))} de {len(n)} empresas · {listas} de {len(pend)} traducidas · {fallas} sin respuesta")


if __name__ == "__main__":
    main()
