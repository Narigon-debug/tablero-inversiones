"""Qué noticias valen la pena. Sin IA: suma puntos por tres cosas que se pueden medir leyendo títulos.
1. Es un hecho que mueve el mercado (las REGLAS de update.py: 2 puntos por nivel).
2. Quién lo dice: un medio de mercados pesa más que un sitio de opinión o de "qué comprar".
3. Cuántos medios distintos cuentan lo mismo en las últimas 24 h. Es la señal que más pesa: hasta 6 puntos.
Al resumen de Telegram van solo las que llegan a MINIMO y son de después del resumen anterior. Si hay dos buenas, van dos: no se rellena.
Al instante va solo lo que salió hace menos de AL_FILO horas: un aviso de algo de ayer no sirve."""
import re
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from functools import lru_cache

MINIMO, MAXIMO, AL_FILO = 6, 6, 4  # puntos para entrar al resumen, cuántas entran como mucho y horas que tiene como mucho un aviso al instante
PESO = {"Bloomberg": 1.9, "CoinDesk": 2, "CNBC": 2, "CNBC Economía": 2, "MarketWatch": 2, "Investing (EE.UU.)": 2}  # Bloomberg, apenas menos: a igual noticia, va el link que se lee gratis
MISMO = {"CNBC Economía": "CNBC", "Investing (EE.UU.)": "Investing"}  # para contar medios distintos
# Sitios de opinión, de "qué comprar" o de titulares que exageran. Eran casi la mitad de lo que llegaba por Yahoo.
FLOJOS = re.compile(r"fool\.com|247wallst|tikr\.com|trefis|stocktwits|moby\.co|zacks|insidermonkey|gurufocus|simplywall|barchart|benzinga|thestreet|finbold|beincrypto|/video/", re.I)
SERIOS = re.compile(r" - (Infobae|La Naci[oó]n|Bloomberg.*|[AÁ]mbito|Clar[ií]n.*|El Cronista|CNN.*|EL PA[IÍ]S|Euronews.*|DW.*|Reuters.*|Forbes.*|CoinDesk|France 24|BBC.*|Perfil|TN|iProfesional)$", re.I)  # de Google News, que mezcla de todo
MERCADO = re.compile(r"wall st|stocks?\b|acciones|bolsas?\b|futur(os|es)|nasdaq|s&p|\bdow\b|bitcoin|petr[oó]leo|\boil\b|crude|d[oó]lar|dollar|yields?|treasur|bonos|markets?\b|mercados?\b", re.I)
CONFLICTO = re.compile(r"\bwar\b|guerra|strikes?\b|ataques?\b|attacks?\b|missiles?|misil|\bmines?\b|invasi|ceasefire|alto el fuego|tanker|petrolero", re.I)  # sin efecto en los mercados y contado por uno solo, no entra
# No cuentan qué pasó: suponen qué va a pasar con un precio o explican algo que ya se contó. Pierden 2 puntos.
SUPONE = re.compile(r"\b(could|might|may)\b.{0,40}\b(bottom|hit|reach|fall|drop|rise|double|crash|soar|rally|surge|top|test|retest|rebound|slide)|\b(poised|playbook|predicts?|forecasts?|prediction|myth|bull run|roadmap|technical|support|resistance|retest\w*)\b|testing lows"
                    r"|podr[ií]an? (caer|subir|tocar|llegar|volver|rebotar|bajar|desplomarse|dispararse)|probar m[ií]nimos|pron[oó]stic|^\W*(why|how|what|analysis|here'?s|por qu[eé]|c[oó]mo|qu[eé]|an[aá]lisis)\b|here'?s (why|how|what)|what to (watch|expect|know)|latest .* news and analysis|[uú]ltimas noticias y an[aá]lisis|what (it|this) means|qu[eé] significa", re.I)
TODOS_HABLAN = "Varios medios lo cuentan a la vez: es el tema del momento."

# La misma idea en inglés y en castellano, para reconocer que dos títulos hablan de lo mismo.
IGUALES = [(re.compile("^(?:" + a + ")$"), b) for a, b in (
    (r"strikes?|attacks?|ataques?|bomb\w*|airstrikes?|military|militar", "ataque"), (r"chips?|semiconductor\w*", "chip"), (r"export\w*", "export"),
    (r"curbs?|controls?|controles|restric\w+|bans?|prohib\w+|limit\w*", "control"), (r"bill|law|ley|proyecto", "ley"), (r"rates?|tasas?|tipos", "tasa"),
    (r"hikes?|raises?|suben?|subas?|subio", "sube"), (r"cuts?|bajan?|recort\w+|lowers?", "baja"), (r"inflacion|inflation|cpi|pce", "inflacion"), (r"records?", "record"),
    (r"senate|senado|congress|congreso|house|camara", "congreso"), (r"hack\w*|exploit", "hack"), (r"oil|crude|petroleo|brent", "petroleo"), (r"gold|oro", "oro"),
    (r"yields?|rendimientos?|treasur\w+|bonos?|bonds?", "bonos"), (r"falls?|fell|drops?|slides?|sinks?|tumbles?|cae|caen|cayo|slips?|lower|down", "cae"),
    (r"jumps?|surges?|soars?|rall\w+|dispara\w?|salta|trepa|rebota", "salta"), (r"probe|investig\w+|charge[sd]?|acus\w+|imputad\w|indict\w*", "causa"),
    (r"deal|acuerdo|agreement", "acuerdo"), (r"buy|buys|compra|compran|acquir\w+|adquier\w+", "compra"))]
# Nombres que salen todos los días: que se repitan no dice nada. Cuentan solo junto con otra palabra (Nvidia + Congreso).
DIARIAS = set("""nvda googl goog msft aapl amzn tsla nvidia google alphabet bitcoin btc trump china chinese fed reserva federal wall street eeuu estados unidos argentina bcra banco central milei caputo gobierno musk spacex tesla anthropic
openai micron broadcom amazon apple microsoft meta america american americans big tech japan nasdaq dow bloomberg goldman sachs yahoo investing dolar mep merval bonos jensen huang ceo ipo etf etfs strategy
ethereum crypto cripto usd new york ether europa europe international global nyse corp inc plc ltd group bank capital investment buenos aires caba nacion infobae ambito tradingview qualcomm intel amd
tsmc netflix disney citi jpmorgan morgan stanley ubs energy digital gemini claude navidad christmas enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre january february
march april june july august september october november december lunes martes miercoles jueves viernes warren buffett cathie wood ark michael burry motley fool magnificent seven hoy""".split())
VACIAS = set("""the and for with from that this after amid says los las del con por para que una tras como sus mas new its his her their are was will has have not but than into over about more what how why when who
your you our out off les fue ser son hay sin muy sobre entre desde hasta esta este estos cuando porque donde stock stocks shares accion acciones market markets mercado mercados year years ano anos today week
semana day dias could would may just now""".split())

V, PROPIAS = [], set()  # lo que se publicó en las últimas 24 h: [(medio, palabras)] y los nombres propios que aparecen


def limpia(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def original(i):
    return i.get("titulo_en") or i.get("titulo") or ""


@lru_cache(8000)
def claves(t):
    r = set()
    for w in re.findall(r"[a-z0-9&]{2,}", limpia(t).lower()):
        w = next((b for rx, b in IGUALES if rx.match(w)), w)
        if len(w) >= 3 and not w.isdigit():
            r.add(w)
    return frozenset(r - VACIAS)


def nombres_propios(titulos):
    """Lo que va con mayúscula en medio de un título escrito normal: países, personas, empresas. Los títulos Con Todo En Mayúsculas no sirven para esto."""
    r = Counter()
    for t in titulos:
        W = re.findall(r"[^\W_]+", t)
        if len(W) < 5 or sum(w[0].isupper() for w in W) > len(W) * .55:
            continue
        for w in W[1:]:
            if w.islower():
                r[limpia(w)] -= 1
            elif w[0].isupper() and len(w) > 2:
                r[limpia(w).lower()] += 1
    return {w for w, n in r.items() if n > 0}


def ventana(items):
    """Se arma una vez por corrida, con todo lo que trajeron las fuentes y no solo con lo que se publica."""
    hace_un_dia = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    X = {i["link"]: i for i in items if (i.get("fecha") or "9") > hace_un_dia}.values()
    V[:] = [(MISMO.get(i["fuente"], i["fuente"]), claves(original(i))) for i in X]
    PROPIAS.clear()
    PROPIAS.update(nombres_propios(original(i) for i in X))


def cobertura(i):
    """(cuántos medios distintos cuentan lo mismo, de qué hablan). El tema es un nombre propio (Cuba) o, si es de todos los días, un par (chip+congreso)."""
    T, mejor = claves(original(i)), (1, "")
    for p in sorted(T & PROPIAS):
        if p not in DIARIAS:
            mejor = max(mejor, (len({f for f, W in V if p in W and len(W & T) >= 2}), p))
            continue
        for q in sorted(T - {p} - DIARIAS):
            mejor = max(mejor, (len({f for f, W in V if p in W and q in W and len(W & T) >= 3}), "+".join(sorted((p, q)))))
    return mejor


def flojo(i):
    return bool(FLOJOS.search(i.get("link") or "")) or i.get("fuente") == "Google News" and not SERIOS.search(original(i))


def horas(i, ahora=None):
    """Cuántas horas tiene la noticia. Si no trae fecha, se cuenta desde que se la vio por primera vez."""
    try:
        return ((ahora or datetime.now(timezone.utc)) - datetime.fromisoformat(i.get("fecha") or i["ts"])).total_seconds() / 3600
    except (KeyError, TypeError, ValueError):
        return 0


def fresca(i, ahora=None):
    return horas(i, ahora) <= AL_FILO


def con_respaldo(i):
    """La cuenta más de un medio, o la da uno de mercados, o es de la Argentina (Ámbito e Infobae), o es de las más graves."""
    return (i.get("cob") or 2) >= 2 or PESO.get(i.get("fuente"), 1) > 1 or i.get("grupo") == "Argentina" or i.get("n0") == 3


def puntuar(i):
    """Le pone a una noticia ya clasificada sus puntos (pt), cuántos medios la cuentan (cob), el tema (ev) y el nivel que ve la gente."""
    n = i.setdefault("n0", i.get("nivel") or 0)  # el nivel de las reglas; el que se muestra puede cambiar si más medios la levantan
    if V:
        c, ev = cobertura(i)
        i["cob"], i["ev"] = max(c, i.get("cob") or 1), ev if c > 1 else i.get("ev") or ""
    c, malo, peso, plata = i.get("cob") or 1, flojo(i), PESO.get(i.get("fuente"), 1), bool(MERCADO.search(original(i)))
    i["pt"] = round(n * 2 + (-3 if malo else peso) + min(c - 1, 4) * 1.5 + (0 if not plata else .5 if i.get("grupo") == "Argentina" else 1) - (1.5 if c < 2 and not plata and CONFLICTO.search(original(i)) else 0) - (2 if SUPONE.search(original(i)) else 0), 1)
    if malo:
        i["nivel"] = min(n, 2 if c >= 3 else 1)
    elif n == 3:
        i["nivel"] = 3 if c >= 2 or peso > 1 else 2
    elif n:
        i["nivel"] = 3 if n == 2 and c >= 4 and not SUPONE.search(original(i)) and (plata or "+" not in i.get("ev", "")) else 2 if n == 2 or c >= 4 else 1
    else:
        i["nivel"] = 2 if c >= 5 else 1 if c >= 3 else 0
    if i["nivel"] and not i.get("grupo"):
        i["grupo"], i["por_que"], i["impacto"] = "Cripto" if re.search(r"bitcoin|cr[iy]pto|ethereum", original(i), re.I) else "Mundo", TODOS_HABLAN, "?"
    return i


def del_tema(ev, i):
    """Si una noticia habla de ese tema."""
    return bool(ev) and set(ev.split("+")) <= claves(original(i))


def una_roja_por_tema(L, ya=(), ahora=None):
    """Si diez títulos hablan del mismo ataque, 🔴 es solo el mejor de los recién salidos; los demás quedan 🟠. `ya`: temas de los que ya se avisó hace poco."""
    ya = list(ya)
    for i in sorted(L, key=lambda i: (not fresca(i, ahora), -puntos(i))):
        if i.get("nivel") == 3:
            if any(del_tema(ev, i) for ev in ya):
                i["nivel"] = 2
            elif i.get("ev"):
                ya.append(i["ev"])


def puntos(i):
    return i["pt"] if isinstance(i.get("pt"), (int, float)) else (i.get("nivel") or 1) * 2 + 2  # las anotadas antes de este cambio no traen puntos


def fiel(o, es):
    """El traductor a veces cambia cifras ("Third Quarter 2026" -> "tercer trimestre de 2023"). Corrige el año si es uno solo; si no puede, o si aparece un porcentaje que no estaba, devuelve None y queda el título original."""
    anos = lambda s: re.findall(r"(?<![\d.,$])(?:19|20)\d\d(?![\d%]|[.,]\d|\s*(?:mil(?:es|lones)|dólares))", s)
    pct = lambda s: {float(x.replace(",", ".")) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s?%", s)}
    a, b = anos(o), anos(es)
    if len(a) == len(b) == 1:
        es = es.replace(b[0], a[0])
    elif set(b) - set(a):
        return None
    return es if pct(es) <= pct(o) else None


def elegir(noticias, misma, ahora=None, desde=None):
    """Las del resumen. Primera vuelta: una por tema y una de Argentina. Segunda, si queda lugar: hasta dos de cada una. Nunca una que no llegue al mínimo.
    `desde`: cuándo salió el resumen anterior. Lo de antes ya es viejo (con 3 horas de margen, por si la fuente tardó). A igual importancia va lo más nuevo: cada 4 horas pierde un punto en el orden."""
    try:
        tope_h = horas({"fecha": desde}, ahora) + 3 if desde else 48
    except TypeError:
        tope_h = 48
    buenas = sorted((i for i in noticias if puntos(i) >= MINIMO and con_respaldo(i) and horas(i, ahora) <= tope_h), key=lambda i: puntos(i) - max(0, horas(i, ahora)) / 4, reverse=True)
    solo_ar, el = all(i.get("grupo") == "Argentina" for i in buenas), []
    for tope in (1, 2):
        for i in buenas:
            if len(el) >= MAXIMO:
                break
            if i in el or any(misma(i, x) or len(claves(original(i)) & claves(original(x))) >= 4 for x in el):
                continue
            if sum(del_tema(i.get("ev"), x) or del_tema(x.get("ev"), i) for x in el) >= tope or i.get("grupo") == "Argentina" and not solo_ar and sum(x.get("grupo") == "Argentina" for x in el) >= tope:
                continue
            el.append(i)
    return sorted(el, key=lambda i: -puntos(i))


def guardar(L, n):
    """Las que esperan turno: si no entran todas, se van las de menos puntos y no las más viejas. Antes, lo importante de la madrugada se perdía."""
    mejores = sorted(range(len(L)), key=lambda k: (puntos(L[k]), k), reverse=True)[:n]
    return [L[k] for k in sorted(mejores)]
