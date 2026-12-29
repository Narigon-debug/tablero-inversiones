"""Ficha a 5 años de cada empresa: cuatro preguntas iguales para todas, con los balances anuales oficiales (SEC, EE.UU.).
  python scripts/fichas.py              baja los balances y escribe fichas.json (alrededor de un minuto)
  python scripts/fichas.py textos       no baja nada: revisa scripts/fichas_texto.json y lo pone en fichas.json
  python scripts/fichas.py pedido KO    muestra el pedido para hacer con IA el texto de una empresa, con sus números y el formato exacto
No toca el Puntaje ni los niveles: es información aparte. Los números salen del mismo lugar que scripts/balances.py.
fichas.json, por empresa (n):
  c cierre del balance · p día en que lo presentó · a número de la presentación en la SEC · m moneda si no se pudo pasar a dólares · w 1 si ese año tuvo una semana más
  v ventas de los últimos años en miles de millones, de la más vieja a la última (en dólares: al cambio promedio de cada año, Banco Mundial)
  g [crecimiento de las ventas por año, el del último año, 1 si compara de a dos años] · k 1 si los años viejos no son comparables (separó, vendió o reordenó algo) · r [firmado y por entregar, % de un año de ventas, cuánto cambió en un año]
  b [margen hoy, margen antes, 'b' bruto u 'o' operativo, años entre los dos]
  e [de cada 100 de ganancia de 3 años, cuánta plata entró; % de esa plata que son sueldos en acciones; cuánta quedó después de equipos y edificios] (null si en 3 años perdió) · f plata que entró en 3 años
  u [equipos y edificios, compras de empresas, dividendos, recompras], cada una en % de la plata que entró en los últimos años; el que falta es la cantidad de años
  i investigación en % de las ventas · s [cambio en la cantidad de acciones, años]"""
import json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from balances import ANUAL, CAP, CFO, DIV, NI, acciones, balances, dias, junta, norma, pares, serie

VTA = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'SalesRevenueGoodsNet', 'RevenuesNetOfInterestExpense', 'Revenue', 'RevenueFromContractsWithCustomers', 'RevenueFromSaleOfGoods', 'RevenueAndOperatingIncome', 'RevenueFromRenderingOfTelecommunicationServices']
VTA2 = ['RevenueFromContractWithCustomerIncludingAssessedTax']  # con impuestos adentro: solo si no hay otra
COSTO = ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold', 'CostOfSales']
COSTO2 = ['CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization']  # en tiendas es el costo de la mercadería; en otros rubros, solo una parte
OPER = ['OperatingIncomeLoss', 'ProfitLossFromOperatingActivities']
EQUIPO = CAP + ['PaymentsToAcquireOtherProductiveAssets', 'PaymentsToAcquireMachineryAndEquipment', 'PaymentsForCapitalImprovements', 'PaymentsToAcquireMiningAssets']
COMPRAS = ['PaymentsToAcquireBusinessesNetOfCashAcquired', 'PaymentsToAcquireBusinessesAndInterestInAffiliates', 'PaymentsToAcquireBusinessesGross', 'CashFlowsUsedInObtainingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities']
RECOMPRA = ['PaymentsForRepurchaseOfCommonStock', 'PaymentsForRepurchaseOfEquity', 'PaymentsToAcquireOrRedeemEntitysShares', 'PurchaseOfTreasuryShares']
INVEST = ['ResearchAndDevelopmentExpense', 'ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost', 'ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost']
SUELDO = ['ShareBasedCompensation', 'AdjustmentsForSharebasedPayments', 'AllocatedShareBasedCompensationExpense']
FIRMADO = ['RevenueRemainingPerformanceObligation', 'TransactionPriceAllocatedToRemainingPerformanceObligations']
PAIS = {'BRL': 'BRA', 'CAD': 'CAN', 'CNY': 'CHN', 'DKK': 'DNK', 'JPY': 'JPN', 'KRW': 'KOR', 'MXN': 'MEX', 'SEK': 'SWE', 'ZAR': 'ZAF', 'EUR': 'EMU', 'GBP': 'GBR', 'INR': 'IND', 'CLP': 'CHL'}
UA = {'User-Agent': 'tablero-inversiones', 'content-type': 'application/json'}

def pide(url, cuerpo=None):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data=cuerpo and json.dumps(cuerpo).encode(), headers=UA), timeout=40))

def cambio():  # {moneda: {año: unidades por dólar}}, promedio de cada año
    r = {}
    for x in pide(f'https://api.worldbank.org/v2/country/{";".join(PAIS.values())}/indicator/PA.NUS.FCRF?format=json&date=2012:{date.today().year}&per_page=900')[1]:
        if x['value']: r.setdefault(next(m for m, p in PAIS.items() if p in (x['countryiso3code'], x['country']['id'])), {})[int(x['date'])] = x['value']
    return r

def inflacion():  # la de EE.UU. en 5 años, de diciembre a diciembre, en % por año
    h = date.today(); a = h.year - 1
    d = {(int(x['year']), x['period']): float(x['value']) for x in pide('https://api.bls.gov/publicAPI/v1/timeseries/data/', {'seriesid': ['CUUR0000SA0'], 'startyear': str(a - 6), 'endyear': str(a)})['Results']['series'][0]['data'] if x['value'] not in ('-', '')}
    if (a, 'M12') not in d: a -= 1  # en enero todavía no salió la de diciembre
    return [round(((d[a, 'M12'] / d[a - 5, 'M12']) ** .2 - 1) * 100, 1), a]

def ventas(g, mon, fin):
    """Del último cierre para atrás: [(cierre, ventas informadas, cuánto cambiaron contra el año anterior, los dos números del mismo balance)].
    Así, si la empresa vendió una parte del negocio o cambió cómo cuenta, el crecimiento compara cosas iguales. Sigue con la misma etiqueta mientras exista"""
    P = {t: pares(g, t, mon) for t in VTA + VTA2}; S = {t: serie(g, t, mon) for t in P}
    def elige(e, antes):
        o = [(t, S[t][x]) for t in P for x in [cerca(S[t], e)] if x and S[t][x] > 0 and (t in VTA or not any(cerca(S[u], e) for u in VTA))]
        if not o: return None
        return antes if antes in dict(o) else max(o, key=lambda x: x[1])[0]
    r, t, e = [], None, fin
    while len(r) < 7:
        t = elige(e, t)
        if not t: break
        x = cerca(S[t], e); q = None
        for u in [t] + [u for u in P if u != t]:
            for _, b in P[u]:  # el balance más nuevo que tenga los dos años
                z = cerca(b, x); a = z and next((y for y in b if 350 <= dias(y, z) <= 380), None)
                if a and b[a] > 0 and b[z] > 0 and (u == t or abs(b[z] / S[t][x] - 1) < .02): q = b[z] / b[a]
            if q: break
        r.append((x, S[t][x], q)); e = (date.fromisoformat(x) - timedelta(365)).isoformat()
        if not any(cerca(S[u], e, 10) for u in P): break
        e = next(cerca(S[u], e, 10) for u in P if cerca(S[u], e, 10))
    return r

def cerca(s, e, d=8): return next((x for x in s if abs(dias(x, e)) <= d), None)

def anos(s, fin, N):  # hasta N cierres seguidos hacia atrás, del más viejo al último
    r, e = [], cerca(s, fin)
    while e and len(r) < N:
        r.append(e); e = cerca(s, (date.fromisoformat(e) - timedelta(365)).isoformat(), 10)
    return r[::-1]

def ficha(F, fx, sector=''):
    g, mon = norma(F)
    fin = max(junta(g, NI, mon)); P = [x for t in NI for x in g.get(t, {}).get('units', {}).get(mon, []) if x['end'] == fin and x['form'].startswith(ANUAL) and 'start' in x and dias(x['start'], fin) >= 340]
    pr = min(P, key=lambda x: x['filed']); f = {'c': fin, 'p': pr['filed'], 'a': pr['accn']}
    if dias(pr['start'], fin) > 367: f['w'] = 1
    S = lambda t: junta(g, t, mon)
    W = ventas(g, mon, fin); v = {e: x for e, x, _ in W}; E = [e for e, _, _ in W][::-1]; usd = 1
    tasa = lambda e: 1 if mon == 'USD' else fx.get(mon, {}).get(int(e[:4]))
    if not all(tasa(e) for e in E): usd = 0; f['m'] = mon
    V = [v[e] / (tasa(e) if usd else 1) / 1e9 for e in E]
    corto = lambda x: round(x, 1 if x >= 100 else 2 if x >= 1 else 3)
    if V: f['v'] = [corto(x) for x in V[-6:]]
    # Crecimiento en dólares, encadenando año contra año del mismo balance
    I, C = [1.0], []
    for (e, x, q), (a, y, _) in zip(W, W[1:]):
        if not q: break
        I.append(I[-1] / (q * (tasa(a) / tasa(e) if usd else 1))); C.append(abs(q / (x / y) - 1) > .1)
    I = I[::-1]
    if len(I) == 7: f['g'] = [round(((I[5] + I[6]) / (I[0] + I[1])) ** .2 * 100 - 100, 1), round(I[6] / I[5] * 100 - 100, 1), 1]
    elif len(I) >= 4: f['g'] = [round((I[-1] / I[0]) ** (1 / (len(I) - 1)) * 100 - 100, 1), round(I[-1] / I[-2] * 100 - 100, 1), 0]
    if f.get('g') and f['g'][0] > 200: del f['g']  # empezó a vender hace nada: el porcentaje no dice nada
    if f.get('g') and any(C): f['k'] = 1
    # Firmado y por entregar: solo si pesa, porque muchas informan nada más que una parte
    for t in FIRMADO:
        q = {}
        for x in sorted((x for x in g.get(t, {}).get('units', {}).get(mon, []) if x['form'].startswith(ANUAL)), key=lambda x: x['filed']): q[x['end']] = x['val']
        e = cerca(q, fin)
        if e and E and q[e] >= .1 * v[E[-1]]:
            a = cerca(q, (date.fromisoformat(e) - timedelta(365)).isoformat(), 10); T = tasa(e) if usd else 1
            f['r'] = [corto(q[e] / T / 1e9), round(q[e] / v[E[-1]] * 100), round(q[e] / q[a] * 100 - 100) if a and q[a] > 0 else None]; break
    # Margen: bruto si lo informa (o ventas menos costo, con la misma etiqueta en las dos puntas); si no, operativo
    def margen(num, tipo):
        A = [e for e in anos(num, fin, 6) if cerca(v, e)]
        if len(A) < 4: return None
        m = [num[e] / v[cerca(v, e)] * 100 for e in A]
        if tipo == 'b' and not all(-30 <= x <= 100 for x in m) or abs(m[0]) > 200 or abs(m[-1]) > 200: return None
        return [round(m[-1], 1), round(m[0], 1), tipo, len(A) - 1]
    # En energía el costo que informan es solo una parte: ahí, el operativo
    f['b'] = margen(serie(g, 'GrossProfit', mon), 'b') if sector != 'Energía' else None
    for t in COSTO + (COSTO2 if sector == 'Consumo' else []):
        if f['b'] or sector == 'Energía': break
        c = serie(g, t, mon); f['b'] = margen({e: v[cerca(v, e)] - c[e] for e in c if cerca(v, e)}, 'b')
    f['b'] = f['b'] or margen(S(OPER), 'o')
    if not f['b']: del f['b']
    # Plata de verdad: 3 años de plata que entró contra 3 años de ganancia
    n, c, s, k = S(NI), S(CFO), S(SUELDO), S(EQUIPO); A = anos(c, fin, 3)
    if len(A) == 3 and all(cerca(n, e) for e in A):
        ga, en = sum(n[cerca(n, e)] for e in A), sum(c[e] for e in A); so = [abs(s[cerca(s, e)]) for e in A if cerca(s, e)]
        T = tasa(fin) if usd else 1; f['f'] = corto(en / T / 1e9) if en > 0 else round(en / T / 1e9, 2)
        f['e'] = [round(en / ga * 100), round(sum(so) / en * 100) if len(so) == 3 and en > 0 else None, round((en - sum(abs(k[cerca(k, e)]) for e in A)) / ga * 100) if all(cerca(k, e) for e in A) else None] if ga > 0 else None
    # En qué la usó, últimos 5 años
    A = anos(c, fin, 5); en = sum(c[e] for e in A); d, r, q = S(DIV), S(RECOMPRA), S(COMPRAS)
    if len(A) >= 3 and en > 0 and all(cerca(k, e) for e in A):
        suma = lambda z: round(sum(abs(z[cerca(z, e)]) for e in A if cerca(z, e)) / en * 100)
        u = [suma(k), suma(q), suma(d), suma(r)]
        if sum(u) < 1000: f['u'] = u + ([len(A)] if len(A) < 5 else [])
    i = S(INVEST)
    if cerca(i, fin) and E: f['i'] = round(i[cerca(i, fin)] / v[E[-1]] * 100, 1)
    w, e, x, j = acciones(g, mon), fin, 1.0, 0
    while j < 5 and cerca(w, e): a, z, _ = w[cerca(w, e)]; x *= z; e = a; j += 1
    if j >= 3: f['s'] = [round(x * 100 - 100, 1), j]
    return f

def uno(p, fx, sector):
    try: return p[0], ficha(balances(p[1]), fx, sector.get(p[0], ''))
    except Exception as e: return p[0], repr(e)

# ---------- Textos: los escribe una persona o una IA con el pedido de abajo; acá se revisa que tengan el mismo formato ----------
CAMINO = {'v': 70, 'd': 190, 'e': 200, 'r': 75, 'j': 70, 'q': 200}  # lo corto de cada parada del camino: de qué vive, su riesgo, un ejemplo, qué la rompe, quién la maneja y el detalle. Además puede llevar 'a': algo abierto sobre la conducción, que la deja en amarillo
ESPERAR = (45, 50, 110, 100, 80)  # qué esperar en el próximo balance: qué, cómo figura en inglés, cuánto es hoy, qué sería bueno y qué sería malo
PRECIO = re.compile(r'(?i)precio objetivo|va a valer|llegar[áa] a US\$|garantiza|segur[oa] que sube|compr[aá](la|r)? (ya|ahora)|recomend')
def revisar(T, n):
    mal = []
    for t, x in T.items():
        ve = lambda ok, q: ok or mal.append(f'{t}: {q}')
        ve(t in n, 'no está en la lista'); ve(set(x) == {'hace', 'seg', 'segde', 'si', 'no', 'mirar', 'esp', 'c', 'fuentes', 'cierre', 'visto'}, f'campos {sorted(x)}')
        ve(1 <= len(x.get('esp', [])) <= 2 and all(len(z) == 5 and all(isinstance(y, str) and 1 < len(y) <= m for y, m in zip(z, ESPERAR)) for z in x['esp']), f'esp: 1 o 2 de [qué, en inglés, hoy, bien si, mal si], hasta {ESPERAR} letras')
        ve(20 < len(x['hace']) <= 170, 'hace: hasta 170 letras'); ve(2 <= len(x['seg']) <= 5 and all(len(a) <= 34 and 0 < b <= 100 for a, b in x['seg']) and 98 <= sum(b for _, b in x['seg']) <= 102, 'seg: de 2 a 5 partes que sumen 100')
        for c in ('si', 'no', 'mirar'): ve(1 <= len(x[c]) <= 2 and all(15 < len(z) <= 190 for z in x[c]), f'{c}: 1 o 2 frases de hasta 190 letras')
        k = dict(x.get('c') or {}); ve(15 < len(k.pop('a', 'x' * 20)) <= 120, 'c.a: el aviso sobre la conducción, hasta 120 letras'); ve(set(k) == set(CAMINO) and all(8 < len(k[z]) <= m for z, m in CAMINO.items()), f'c: {[(z, len(v), CAMINO.get(z)) for z, v in k.items() if not 8 < len(v) <= CAMINO.get(z, 0)] or sorted(k)}')
        ve(all(len(a) <= 60 and re.match(r'https://[^\s"<>]+$', b) for a, b in x['fuentes']) and 1 <= len(x['fuentes']) <= 5, 'fuentes'); ve(re.fullmatch(r'\d{4}-\d\d-\d\d', x['cierre']) and re.fullmatch(r'\d{4}-\d\d-\d\d', x['visto']), 'fechas')
        ve(not PRECIO.search(json.dumps(x, ensure_ascii=False)), 'promete un precio o recomienda')
    return mal

nf = lambda x: f'{x:,}'.replace(',', '_').replace('.', ',').replace('_', '.')
def numeros(f):  # los números de la ficha, en palabras, para el pedido
    M = 'US$' if not f.get('m') else f['m']; l = [f'Balance cerrado el {f["c"]}, presentado el {f["p"]}.']
    if 'v' in f: l.append(f'Ventas de los últimos {len(f["v"])} años, en miles de millones de {M}: {" · ".join(nf(x) for x in f["v"])}.')
    if 'g' in f: l.append(f'Crecieron {nf(f["g"][0])}% por año; el último, {nf(f["g"][1])}%.')
    if 'r' in f: l.append(f'Firmado y por entregar: {M} {nf(f["r"][0])} mil millones, {f["r"][1]}% de un año de ventas.')
    if 'b' in f: l.append(f'Margen {"bruto" if f["b"][2] == "b" else "operativo"}: {nf(f["b"][0])}%; hace {f["b"][3]} años, {nf(f["b"][1])}%.')
    if f.get('e'): l.append(f'De cada 100 que declaró ganar en 3 años, le entraron {f["e"][0]}.')
    if 'u' in f: l.append('De cada 100 que le entraron en 5 años: {} a equipos y edificios, {} a comprar empresas, {} a dividendos y {} a recomprar acciones.'.format(*f['u'][:4]))
    if 's' in f: l.append(f'La cantidad de acciones cambió {nf(f["s"][0])}% en {f["s"][1]} años.')
    return '\n'.join('- ' + x for x in l)

PEDIDO = """Escribí el texto de la ficha a 5 años de {n} ({t}), acción con CEDEAR. Es para alguien que no sabe de finanzas: palabras simples, castellano de Argentina, frases cortas.

Usá solo fuentes oficiales: el último balance anual, la presentación de resultados y la página de relación con inversores de la empresa, o un organismo oficial. Ni diarios, ni foros, ni otra IA. Si algo no lo encontrás ahí, decilo y no lo completes.

Estos números ya están verificados en la SEC, no los repitas:
{d}

Devolvé solo esto, en este formato:
{{"{t}": {{
 "hace": "Qué vende, a quién y cómo cobra. Una frase, hasta 170 letras.",
 "seg": [["Nombre de la parte del negocio", 60], ["Otra", 40]],
 "segde": "De qué son los porcentajes y de qué año. Ej: Ventas del año fiscal 2025",
 "si": ["Qué tiene que pasar para que sea buena inversión en 5 años, con el número de hoy", "Otra"],
 "no": ["Qué la puede romper, algo concreto que ya se vea", "Otra"],
 "mirar": ["Qué número mirar en el próximo balance y qué valor sería mala señal"],
 "esp": [["Qué mirar en el próximo balance, en palabras simples", "Cómo figura en el balance, en inglés", "cuánto es hoy, con la fecha", "bien si… (con un número)", "mal si… (con un número)"]],
 "c": {{"v": "¿De qué vive? Hasta 70 letras.", "d": "El riesgo de vivir de eso, hasta 190.", "e": "Un ejemplo de todos los días que lo explique, hasta 200.", "r": "Qué la puede romper, hasta 75.", "j": "Quién la maneja, en corto y sin suponer su género: hasta 70.", "q": "Nombre, desde cuándo la dirige y algo que importe, hasta 200."}},
 "fuentes": [["Qué es y su fecha", "https://…"]],
 "cierre": "AAAA-MM-DD del balance que usaste", "visto": "{h}"}}}}

Reglas: de 2 a 5 partes que sumen 100. Hasta 2 frases por punto y 190 letras cada una; hasta 5 fuentes, y una que diga quién la dirige. En "esp", 1 o 2 renglones, en minúscula y sin punto final (hasta 45, 50, 110, 100 y 80 letras); si el límite lo da la empresa, poné "ella espera". En "mirar", la segunda mitad empieza con "Mala señal: ". No digas si conviene comprarla ni a qué precio va a llegar. Separá lo que informa la empresa de lo que es opinión."""

if __name__ == '__main__':
    que = sys.argv[1] if len(sys.argv) > 1 else ''
    L = json.loads(re.search(r'^const D=(.*);\r?$', open('empresas.html', encoding='utf-8').read(), re.M)[1]); nombres, sector = {d['t']: d['n'] for d in L}, {d['t']: d['c'] for d in L}
    try: J = json.load(open('fichas.json', encoding='utf-8'))
    except FileNotFoundError: J = {'n': {}}
    if que == 'pedido':
        t = sys.argv[2].upper(); print(PEDIDO.format(n=nombres[t], t=t, d=numeros(J['n'][t]) if t in J['n'] else '- No presenta en la SEC: buscá su balance anual en su página.', h=date.today())); sys.exit()
    if que != 'textos':
        cik = json.load(open('scripts/cik.json')); fx, inf = cambio(), inflacion()
        with ThreadPoolExecutor(4) as ex: r = dict(ex.map(lambda p: uno(p, fx, sector), cik.items()))
        mal = {k: v for k, v in r.items() if isinstance(v, str)}; print(len(r) - len(mal), 'fichas; sin datos:', mal)
        assert len(mal) < .1 * len(cik), 'Fallaron demasiadas: no se cambió nada'
        J = {'d': date.today().isoformat(), 'inf': inf, 'n': {k: r[k] if k not in mal else J['n'].get(k) for k in sorted(cik) if k not in mal or k in J['n']}}
    T = json.load(open('scripts/fichas_texto.json', encoding='utf-8')); mal = revisar(T, nombres)
    if mal: print('\n'.join(mal)); sys.exit('Textos con errores: no se cambió nada')
    J['x'] = T
    open('fichas.json', 'w', encoding='utf-8', newline='\n').write('{"d":%s,"inf":%s,\n"n":{\n%s\n},\n"x":{\n%s\n}}\n' % (json.dumps(J['d']), json.dumps(J['inf']), ',\n'.join(f'{json.dumps(k)}:{json.dumps(v, separators=(",", ":"))}' for k, v in J['n'].items()), ',\n'.join(f'{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(",", ":"))}' for k, v in T.items())))
    print('textos:', len(T))
