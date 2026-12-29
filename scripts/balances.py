"""Calidad de la ganancia de cada empresa, con los balances anuales oficiales (SEC, EE.UU.).
Lo corre GitHub todos los lunes (.github/workflows/analisis.yml). A mano, desde la carpeta del proyecto:  python scripts/balances.py
Reescribe en empresas.html la lista CA (datos) y el límite CREC (crecimiento): el 20% que más creció entre las 158 de base (las que no tienen w). Tarda alrededor de un minuto.
También reescribe PL, para la frase del precio: [cuánto creció por año la ganancia por acción %, años mirados, desde qué año, cambio de acciones por año %, qué parte de la ganancia reparte en dividendos %, de cada 100 que ganó en 3 años cuánta plata libre le quedó, cuánto creció por año la plata libre por acción %]
Plata libre = lo que entró por la operación menos equipos y edificios. Crecimiento: el promedio de los primeros 3 años contra el de los últimos 3 (2 y 2 si hay menos de 7).
CA = [plata que entró, ganancia (miles de millones), cambio en la cantidad de acciones %, cambio en los activos %, balance, rinde, moneda si no es dólar]
Las de afuera de EE.UU. presentan otro formulario (20-F o 40-F) y muchas usan las normas internacionales (ifrs-full), con otros nombres.
rinde = plata que entró / todo lo que tiene la empresa, en %. Se acerca a la rentabilidad en efectivo de Ball y otros (2016), que además no resta impuestos, intereses ni investigación"""
import gzip, json, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

NI = ['NetIncomeLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic', 'ProfitLossAttributableToOwnersOfParent', 'ProfitLoss']
CFO = ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations', 'CashFlowsFromUsedInOperatingActivities', 'CashFlowsFromUsedInOperatingActivitiesContinuingOperations']
ACC = ['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'AdjustedWeightedAverageShares', 'WeightedAverageShares']

CAP = ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets', 'PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities', 'PurchaseOfPropertyPlantAndEquipmentIntangibleAssetsOtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets']
DIV = ['PaymentsOfDividendsCommonStock', 'PaymentsOfDividends', 'PaymentsOfOrdinaryDividends', 'DividendsPaidClassifiedAsFinancingActivities', 'DividendsPaidToEquityHoldersOfParentClassifiedAsFinancingActivities', 'DividendsCommonStockCash', 'DividendsCommonStock']
EPS = ['EarningsPerShareDiluted', 'DilutedEarningsLossPerShare', 'EarningsPerShareBasicAndDiluted']

ANUAL = ('10-K', '20-F', '40-F')

def balances(cik):
    r = urllib.request.Request(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json', headers={'User-Agent': 'tablero-inversiones', 'Accept-Encoding': 'gzip'})
    b = urllib.request.urlopen(r, timeout=50).read()
    time.sleep(.3)  # la SEC pide no pasar de 10 pedidos por segundo
    return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)['facts']

dias = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days

def norma(f):  # la norma contable y la moneda del último balance anual: si presenta en dos monedas, la que tiene más años
    v = []
    for n in ('us-gaap', 'ifrs-full'):
        for m, u in f.get(n, {}).get('Assets', {}).get('units', {}).items():
            e = {x['end'] for x in u if x['form'].startswith(ANUAL)}
            if e: v.append((max(e)[:4], len(e), n, m))
    _, _, n, m = max(v)
    return f[n], m

def serie(g, tag, mon):  # {cierre: valor}, solo años completos; se queda con la última versión presentada
    s = {}
    for k, u in g.get(tag, {}).get('units', {}).items():
        if k not in (mon, 'shares'): continue
        for x in u:
            if not x['form'].startswith(ANUAL) or 'start' in x and not 340 <= dias(x['start'], x['end']) <= 385: continue
            if x['end'] not in s or x['filed'] >= s[x['end']][1]: s[x['end']] = (x['val'], x['filed'])
    return {k: v[0] for k, v in s.items()}

def junta(g, tags, mon):  # {cierre: valor} con varias etiquetas: si la empresa cambió de nombre con los años, completa; manda la primera de la lista
    r = {}
    for t in reversed(tags): r.update(serie(g, t, mon))
    return r

def pares(g, tag, unidad):  # de cada balance anual, sus valores {cierre: valor}, del más viejo al más nuevo
    B = {}
    for x in g.get(tag, {}).get('units', {}).get(unidad, []):
        if x['form'].startswith(ANUAL) and 'start' in x and 340 <= dias(x['start'], x['end']) <= 385: B.setdefault((x['filed'], x['accn']), {})[x['end']] = x['val']
    return sorted(B.items())

def acciones(g, mon):  # {cierre: (cierre anterior, cuánto cambiaron)}. Los dos números salen del mismo balance: así dividir las acciones no rompe la cuenta
    P = {}
    def suma(k, s):
        e = sorted(s)
        for a, b in zip(e, e[1:]):
            if 350 <= dias(a, b) <= 380 and s[a] and s[b] and (b not in P or P[b][2] == k): P[b] = (a, s[b] / s[a], k)
    for k in ACC:
        for _, s in pares(g, k, 'shares'): suma(k, s)
    gan = {}  # donde no está la cantidad (Google antes de 2022): ganancia / ganancia por acción
    for t in NI:
        for (_, n), s in pares(g, t, mon):
            for e, v in s.items(): gan.setdefault((n, e), v)
    for k in EPS:
        for (_, n), s in pares(g, k, mon + '/shares'): suma(k, {e: gan[n, e] / v for e, v in s.items() if v >= .3 and gan.get((n, e), 0) > 0})
    return P

def historia(g, mon, N=10):
    n, q, d = junta(g, NI, mon), acciones(g, mon), junta(g, DIV, mon)
    c, k = junta(g, CFO, mon), junta(g, CAP, mon)
    cerca = lambda s, e: next((x for x in s if abs(dias(x, e)) < 8), None)
    e, i = max(n), 1.0; E = [(e, i)]  # cierres hacia atrás, y cuántas acciones había contra las de hoy
    while len(E) < N:
        x = cerca(q, e); y = x and cerca(n, q[x][0])
        if not y: break
        i /= q[x][1]; e = y; E.append((e, i))
    libre = {x: c[x] - abs(k[y]) for x in c for y in [cerca(k, x)] if y}
    def crece(s):  # crecimiento por año, por acción: promedio de los primeros años contra el de los últimos
        p = []
        for e, i in E:
            x = cerca(s, e)
            if x is None: break
            p.append(s[x] / i)
        if len(p) < 5: return None, len(p)
        p = p[::-1]; w = 3 if len(p) > 6 else 2; A, Z = sum(p[:w]) / w, sum(p[-w:]) / w
        return (round(((Z / A) ** (1 / (len(p) - w)) - 1) * 100, 1) if A > 0 and Z > 0 else None), len(p)
    if len(E) < 5: return None
    u = [e for e, _ in E[:3]]; gana = sum(n[x] for x in u); l = [cerca(libre, x) for x in u]
    rep = sum(abs(d[x]) for x in (cerca(d, y) for y in u) if x) / gana if gana > 0 else 0
    return [crece(n)[0], len(E), int(E[-1][0][:4]), round(((1 / E[-1][1]) ** (1 / (len(E) - 1)) - 1) * 100, 1), round(max(0, min(1, rep)) * 100),
            round(sum(libre[x] for x in l) / gana * 100) if gana > 0 and all(l) else None, crece(libre)[0]]

def medir(cik):
    g, mon = norma(balances(cik))
    ganancias = [s for s in (serie(g, t, mon) for t in NI) if s]
    fin = max(max(s) for s in ganancias)
    ant = max(e for s in ganancias for e in s if 350 <= dias(e, fin) <= 380)
    def par(tags, n=2):
        for t in tags:
            s = serie(g, t, mon); v = [next((s[e] for e in s if abs(dias(e, f)) < 8), None) for f in (fin, ant)[:n]]
            if None not in v: return v
    ni, cf, sh, a = par(NI, 1), par(CFO, 1), par(ACC), par(['Assets'])
    return [round(cf[0] / 1e9, 1), round(ni[0] / 1e9, 1), round((sh[0] / sh[1] - 1) * 100, 1) if sh else None, round((a[0] / a[1] - 1) * 100) if a else None, fin[:7], round(cf[0] / a[0] * 100, 1) if a else None] + ([] if mon == 'USD' else [mon]), historia(g, mon)

def uno(p):
    try: return p[0], medir(p[1])
    except Exception as e: return p[0], repr(e)

if __name__ == '__main__':
    cik = json.load(open('scripts/cik.json'))
    with ThreadPoolExecutor(4) as ex: r = dict(ex.map(uno, cik.items()))
    mal = {k: v for k, v in r.items() if isinstance(v, str)}
    ca = {k: v[0] for k, v in sorted(r.items()) if k not in mal}; pl = {k: v[1] for k, v in sorted(r.items()) if k not in mal and v[1]}
    print(len(ca), 'empresas; sin datos:', mal, '· con historia de plata libre:', len(pl))
    assert len(ca) > .9 * len(cik), 'Fallaron demasiadas: no se cambió nada'
    t = open('empresas.html', encoding='utf-8', newline='').read()
    # Si esta vez no se pudo leer una, queda lo de la semana anterior: que la SEC no conteste no es que la empresa se quede sin balance
    for nuevo, nom in ((ca, 'CA'), (pl, 'PL')):
        antes = json.loads(re.search(r'const %s=(\{.*?\});' % nom, t)[1])
        nuevo.update({k: antes[k] for k in mal if k in antes})
    ca, pl = dict(sorted(ca.items())), dict(sorted(pl.items()))
    base = {d['t'] for d in json.loads(re.search(r'^const D=(.*);\r?$', t, re.M)[1]) if 'w' not in d}  # la vara fija: las 158 de base
    crec = sorted(v[3] for k, v in ca.items() if k in base and v[3] is not None); lim = crec[int(len(crec) * .8)]
    t, n = re.subn(r'const CA=\{.*?\};', lambda m: 'const CA=' + json.dumps(ca, separators=(',', ':')) + ';', t, count=1)
    t, m = re.subn(r'const CREC=-?\d+;', f'const CREC={lim};', t, count=1)
    t, h = re.subn(r'const PL=\{.*?\};', lambda m: 'const PL=' + json.dumps(pl, separators=(',', ':')) + ';', t, count=1)
    assert n == m == h == 1
    open('empresas.html', 'w', encoding='utf-8', newline='').write(t)
