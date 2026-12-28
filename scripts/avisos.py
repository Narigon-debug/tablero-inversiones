"""Avisos de precio que se piden escribiéndole al bot de Telegram ("BTC 52000").

Los avisos son privados: el repositorio es público, así que se guardan cifrados en state.json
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
AYUDA = ("Escribime qué precio querés que mire y te aviso cuando llegue. Por ejemplo:\n"
         "• BTC 52000\n• Google 300\n• Ethereum baja a 1400\n\n"
         "También: \"mis avisos\" para verlos y \"borrar BTC\" para sacar uno.\n\n"
         "Noticias de una empresa: \"noticias KO\", \"no más noticias KO\" y \"mis noticias\".")

# Cómo se puede nombrar cada cosa -> clave
NOMBRES = {
    "bitcoin": "BTC", "btc": "BTC", "brc": "BTC", "ethereum": "cripto:ETH", "eth": "cripto:ETH", "solana": "cripto:SOL", "sol": "cripto:SOL",
    "google": "GOOGL", "googl": "GOOGL", "alphabet": "GOOGL", "nvidia": "NVDA", "nvda": "NVDA", "anthropic": "ANT", "ant": "ANT",
    "s&p 500": "SPY", "s&p500": "SPY", "sp500": "SPY", "sp 500": "SPY", "s&p": "SPY", "spy": "SPY",
    "southern copper": "cedear:SCCO", "scco": "cedear:SCCO", "rio tinto": "cedear:RIO", "rio": "cedear:RIO", "vig": "cedear:VIG",
    "cobre": "cot:HG", "hierro": "cot:TIO", "oro": "cot:GC", "plata": "cot:SI", "petroleo": "cot:CL", "soja": "cot:ZS", "nasdaq": "cot:NDX",
    "vix": "cot:VIX", "euro": "cot:EURUSD", "dolar mep": "fx:mep", "mep": "fx:mep", "dolar oficial": "fx:oficial", "oficial": "fx:oficial",
    "dolar blue": "fx:blue", "blue": "fx:blue", "ccl": "fx:ccl",
}
TITULO = {"BTC": "Bitcoin", "GOOGL": "Google", "NVDA": "Nvidia", "ANT": "Anthropic", "SPY": "S&P 500 (SPY)", "cripto:ETH": "Ethereum", "cripto:SOL": "Solana",
          "cedear:SCCO": "Southern Copper", "cedear:RIO": "Rio Tinto", "cedear:VIG": "Dividendos (VIG)", "cot:HG": "Cobre", "cot:TIO": "Hierro", "cot:GC": "Oro",
          "cot:SI": "Plata", "cot:CL": "Petróleo", "cot:ZS": "Soja", "cot:NDX": "Nasdaq 100", "cot:VIX": "Índice del miedo (VIX)", "cot:TNX": "Bono EE.UU. 10 años",
          "cot:EURUSD": "Euro", "cot:BRL": "Real brasileño", "fx:mep": "Dólar MEP", "fx:oficial": "Dólar oficial", "fx:blue": "Dólar blue", "fx:ccl": "Dólar CCL"}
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


def entender(texto, existe):
    """("lista",) · ("borrar", clave o None) · ("nuevo", clave, precio, sentido) · ("noticias", True, False o None) · ("ayuda",). `existe(clave)` dice si hay precio."""
    t = "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")
    low = t.lower().strip()
    borrar = re.search(r"\b(borra\w*|saca\w*|quita\w*|elimina\w*)\b", low)
    if re.search(r"\bnoticias?\b", low):  # de qué empresa lo resuelve update.py; None: ver la lista
        if re.search(r"\bmis noticias\b", low) or low in ("noticias", "noticia"):
            return ("noticias", None)
        return ("noticias", not (borrar or re.search(r"\b(no|sin|deja\w*|basta|menos)\b", low)))
    if not borrar and re.search(r"\b(mis avisos|avisos|lista)\b", low) and not re.search(r"\d", low):
        return ("lista",)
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
        for w in re.findall(r"(?<![\w.])[A-Za-z][A-Za-z0-9.]{1,9}", t):
            for pre in ("cedear:", "cripto:", "accion:", "on:"):
                if (w.isupper() or len(low.split()) <= 2) and existe(pre + w.upper()):
                    clave = pre + w.upper()
                    break
            if clave:
                break
    if borrar:
        return ("borrar", clave) if clave or re.search(r"\btod[oa]s?\b", low) else ("ayuda",)
    nums = re.findall(r"(?<![\w.,])(\d[\d.,]*)\s*(k|mil)?(?!\w)", resto)
    v = numero(nums[-1][0]) if nums else None
    if not clave or not v or v <= 0:
        return ("ayuda",)
    if nums[-1][1]:
        v *= 1000
    sentido = "+" if re.search(r"\b(sub\w+|supera\w*|arriba)\b", low) else "-" if re.search(r"\b(baj\w+|cae|caiga|abajo)\b", low) else None
    return ("nuevo", clave, v, sentido)
