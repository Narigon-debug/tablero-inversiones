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
                            "fecha": parse_date(it.findtext("pubDate")),
                            "importante": bool(HOT.search(title))})
                if len(out) >= 15:
                    break
            return out
        return safe(read, errors, f"rss {name}") or []

    # Todas las fuentes a la vez, para no esperar a la más lenta varias veces.
    with ThreadPoolExecutor(max_workers=len(FEEDS)) as ex:
        for got in ex.map(one, FEEDS):
            items.extend(got)
    seen, uniq = set(), []
    for i in items:
        key = re.sub(r"\W+", "", i["titulo"].lower())[:80]
        if key in seen:
            continue
        seen.add(key)
        uniq.append(i)
    uniq.sort(key=lambda i: i["fecha"] or "", reverse=True)
    return uniq[:60]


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
        L.append("Noticias importantes:")
        for i in noticias[-6:][::-1]:
            L.append(f"• {i['titulo']} ({i['fuente']})\n  {i['link']}")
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
        if telegram(f"✅ Tablero de inversiones conectado. Te aviso al instante si un precio se mueve ±{ALERT_PCT:g}%, y te mando un resumen a las 9, 13 y 16 h (fines de semana, 8:30 h).", errors):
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
            if i["importante"] and not first_run:
                pend.append({"titulo": i["titulo"], "fuente": i["fuente"], "link": i["link"]})
    state["news_seen"] = list(seen)[-800:]
    state["news_pend"] = pend[-30:]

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
