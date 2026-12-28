"""Avisos que cada persona pide escribiéndole al bot de Telegram ("BTC 52000", "BTC 5%").

Los avisos, y quiénes usan el bot, son privados: el repositorio es público, así que se guardan cifrados en state.json
con una clave que sale del token del bot (un secreto que no está en el código). Nunca se imprimen.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import unicodedata

MAX = 30
MAX_PCT = 500
EJEMPLOS = ("• BTC 5% → cada vez que suba o baje 5%\n• Google baja 3% → solo si baja\n• Ethereum 1400 → cuando llegue a ese precio")
BOTON = "⚙️ Elegir avisos y noticias"
AYUDA = ("Lo más rápido: tocá el botón \"" + BOTON + "\", abajo de todo. Se abre al instante.\n\n"
         "También podés escribirme, uno por renglón (contesto cada 30 a 60 minutos):\n" + EJEMPLOS + "\n\n"
         "\"mis avisos\" para verlos y \"borrar BTC\" para sacar uno.\n\n"
         "Noticias: \"noticias tesla\", \"noticias SOL\" o \"noticias cripto\", y \"no más noticias tesla\" para sacarlas. \"ver noticias\" te muestra cuáles recibís.")

# Cómo se puede nombrar cada cosa -> clave
NOMBRES = {
    "bitcoin": "BTC", "btc": "BTC", "brc": "BTC", "ethereum": "cripto:ETH", "eth": "cripto:ETH", "solana": "cripto:SOL", "sol": "cripto:SOL",
    "google": "GOOGL", "googl": "GOOGL", "alphabet": "GOOGL", "nvidia": "NVDA", "nvda": "NVDA", "anthropic": "ANT", "ant": "ANT",
    "s&p 500": "SPY", "s&p500": "SPY", "sp500": "SPY", "sp 500": "SPY", "s&p": "SPY", "spy": "SPY",
    "southern copper": "cedear:SCCO", "scco": "cedear:SCCO", "rio tinto": "cedear:RIO", "rio": "cedear:RIO", "vig": "cedear:VIG",
    "cobre": "cot:HG", "hierro": "cot:TIO", "oro": "cot:GC", "plata": "cot:SI", "petroleo": "cot:CL", "soja": "cot:ZS", "nasdaq": "cot:NDX",
    "vix": "cot:VIX", "euro": "cot:EURUSD", "dolar mep": "fx:mep", "mep": "fx:mep", "dolar oficial": "fx:oficial", "oficial": "fx:oficial",
    "dolar blue": "fx:blue", "blue": "fx:blue", "ccl": "fx:ccl", "dolar ccl": "fx:ccl", "rnvda": "cripto:RNVDA",
    "galicia": "accion:GGAL", "ypf": "accion:YPFD", "macro": "accion:BMA", "pampa": "accion:PAMP", "supervielle": "accion:SUPV", "central puerto": "accion:CEPU",
    "edenor": "accion:EDN", "aluar": "accion:ALUA", "ternium": "accion:TXAR", "transener": "accion:TRAN", "loma negra": "accion:LOMA",
    "ripple": "cripto:XRP", "dogecoin": "cripto:DOGE", "cardano": "cripto:ADA", "litecoin": "cripto:LTC", "chainlink": "cripto:LINK", "avalanche": "cripto:AVAX",
}
TITULO = {"BTC": "Bitcoin", "GOOGL": "Google", "NVDA": "Nvidia", "ANT": "Anthropic", "SPY": "S&P 500 (SPY)", "cripto:ETH": "Ethereum", "cripto:SOL": "Solana",
          "cedear:SCCO": "Southern Copper", "cedear:RIO": "Rio Tinto", "cedear:VIG": "Dividendos (VIG)", "cot:HG": "Cobre", "cot:TIO": "Hierro", "cot:GC": "Oro",
          "cot:SI": "Plata", "cot:CL": "Petróleo", "cot:ZS": "Soja", "cot:NDX": "Nasdaq 100", "cot:VIX": "Índice del miedo (VIX)", "cot:TNX": "Bono EE.UU. 10 años",
          "cot:EURUSD": "Euro", "cot:BRL": "Real brasileño", "fx:mep": "Dólar MEP", "fx:oficial": "Dólar oficial", "fx:blue": "Dólar blue", "fx:ccl": "Dólar CCL", "cripto:RNVDA": "Token rNVDA"}
# Palabras de un pedido que no son la sigla de nada
COMUNES = set("a al avisa avisame avisen aviso baja bajar baje bajo borra borrar cada cae caiga cuando de del el en eso hasta la las llega llegue lo los me mil mueva o para poneme por "
              "precio que quiero saca sacar se si sube subir suba suma supera supere un una vez y ya".split())
CLAVE_RX = re.compile(r"\b(cedear|ced|cripto|accion|cot|fx|on):([A-Za-z0-9.]{1,15})")


def _llave(token):
    return hashlib.sha256(b"avisos|" + token.encode()).digest()


def _flujo(llave, nonce, n):
    out = b""
    i = 0
    while len(out) < n:
        out += hmac.new(llave, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
        i += 1
    return out[:n]


def cifrar(lista, token, bloque=512):
    k, nonce = _llave(token), os.urandom(16)
    txt = json.dumps(lista, ensure_ascii=False).encode()
    txt += b" " * (-len(txt) % bloque)  # relleno: el largo no delata cuántos avisos hay
    c = bytes(a ^ b for a, b in zip(txt, _flujo(k, nonce, len(txt))))
    return base64.b64encode(nonce + hmac.new(k, b"mac" + nonce + c, hashlib.sha256).digest() + c).decode()


def descifrar(blob, token):
    """La lista de avisos, o None si no se puede leer (por ejemplo, si cambió el token del bot)."""
    if not blob:
        return []
    try:
        k, raw = _llave(token), base64.b64decode(blob)
        nonce, mac, c = raw[:16], raw[16:48], raw[48:]
        if not hmac.compare_digest(mac, hmac.new(k, b"mac" + nonce + c, hashlib.sha256).digest()):
            return None
        return json.loads(bytes(a ^ b for a, b in zip(c, _flujo(k, nonce, len(c)))).decode())
    except Exception:
        return None


def numero(s):
    """52.000 -> 52000 · 1.527,40 -> 1527.4 · 5,51 -> 5.51 · 0.123 -> 0.123"""
    s = s.strip(".,")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if s.count(",") > 1 else s.replace(",", ".")
    elif re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def porcentajes(low):
    """[(5.0, None)] de "5%" · [(5.0, "+"), (3.0, "-")] de "sube 5% o baja 3%" · None si no hay ninguno · [] si no se entiende."""
    P, low = [], re.sub(r"\+\s?/?\s?-", " ", low)
    for m in re.finditer(r"([^%]*?)([+-]?)\s*(\d[\d.,]*)\s*%(?:\s*(?:para |hacia )?(arriba|abajo))?", low):
        v = numero(m.group(3))
        sube = m.group(2) == "+" or m.group(4) == "arriba" or bool(re.search(r"\b(sub\w+|arriba)\b", m.group(1)))
        baja = m.group(2) == "-" or m.group(4) == "abajo" or bool(re.search(r"\b(baj\w+|cae|caiga|abajo)\b", m.group(1)))
        P.append((v, None if sube == baja else "+" if sube else "-"))
    if not P:
        return None
    return P if all(v is not None for v, _ in P) and (len(P) == 1 or len(P) == 2 and {s for _, s in P} == {"+", "-"}) else []


def partir(texto, entiende):
    """Varios pedidos en un mensaje: uno por renglón, o "BTC 5%, ETH 8%". Un renglón se corta solo si al menos dos partes se entienden solas."""
    L = []
    for r in re.split(r"[\n;]+", texto):
        P = [x for x in re.split(r",\s+|\s+y\s+|(?<=%)\s+(?=[A-Za-z])", r) if x.strip()]
        L += P if len(P) > 1 and sum(entiende(x)[0] in ("nuevo", "pct") for x in P) > 1 else [r]
    return [x.strip() for x in L if x.strip()][:20]


def entender(texto, existe, empresa=None):
    """("lista",) · ("borrar", clave o None) · ("nuevo", clave, precio, sentido) · ("pct", clave, [(porcentaje, sentido)]) · ("noticias", True, False o None) · ("ayuda",).

    `existe(clave)` dice si hay precio; `empresa(texto)`, la clave de la empresa que nombra ("tesla")."""
    t = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    low = t.lower().strip()
    borrar = re.search(r"\b(borra\w*|saca\w*|quita\w*|elimina\w*)\b", low)
    if re.search(r"\bnoticias?\b", low):  # de qué empresa lo resuelve update.py; None: ver la lista
        if re.fullmatch(r"\W*(?:(?:quiero |quisiera )?(?:ver|elegir) )?(?:(?:mis|las|que|cuales) )*noticias?(?: recibo| tengo)?\W*", low):
            return ("noticias", None)
        return ("noticias", not (borrar or re.search(r"\b(no|sin|deja\w*|basta|menos)\b", low)))
    if not borrar and re.search(r"\b(mis avisos|avisos|lista)\b", low) and not re.search(r"\d", low):
        return ("lista",)
    t, low = (re.sub(r"\s*(\bpor\s?ciento\b|\bpct\b)", "%", x, flags=re.I) for x in (t, low))
    clave, resto = None, low
    m = CLAVE_RX.search(t)
    if m:
        clave = f"{m.group(1).lower()}:{m.group(2).lower() if m.group(1).lower() == 'fx' else m.group(2).upper()}"
        resto = (t[:m.start()] + " " + t[m.end():]).lower()
    else:
        for n in sorted(NOMBRES, key=len, reverse=True):
            x = re.search(r"(?<![\w&])" + re.escape(n) + r"(?![\w&])", low)
            if x:
                clave, resto = NOMBRES[n], low[:x.start()] + " " + low[x.end():]
                break
    if not clave:  # una sigla suelta: KO, TSLA, DOGE…
        W = [w for w in re.findall(r"(?<![\w.])[A-Za-z][A-Za-z0-9.]{0,9}(?![\w])", t) if w.lower() not in COMUNES]
        for w in W:
            for pre in ("cedear:", "cripto:", "accion:", "on:"):
                if (w.isupper() or len(W) == 1) and existe(pre + w.upper()):
                    clave = pre + w.upper()
                    break
            if clave:
                break
    if not clave and empresa:
        clave = empresa(texto)
    if borrar:
        return ("borrar", clave) if clave or re.search(r"\btod[oa]s?\b", low) else ("ayuda",)
    pcts = porcentajes(resto)
    if pcts is not None:
        return ("pct", clave, pcts) if clave and pcts else ("ayuda",)
    nums = re.findall(r"(?<![\w.,])(\d[\d.,]*)\s*(k|mil)?(?!\w)", resto)
    v = numero(nums[-1][0]) if nums else None
    if not clave or not v or v <= 0:
        return ("ayuda",)
    if nums[-1][1]:
        v *= 1000
    sentido = "+" if re.search(r"\b(sub\w+|supera\w*|arriba)\b", low) else "-" if re.search(r"\b(baj\w+|cae|caiga|abajo)\b", low) else None
    return ("nuevo", clave, v, sentido)
