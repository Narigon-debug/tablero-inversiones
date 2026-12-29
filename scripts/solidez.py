"""Deuda, caja y rinde de cada empresa, y en qué escalón queda. Lo corre GitHub todos los lunes (.github/workflows/analisis.yml).
  python scripts/solidez.py            pide los números de hoy y reescribe la lista D de empresas.html
  python scripts/solidez.py probar     hace la cuenta y muestra qué cambiaría, sin tocar nada
Misma receta y mismas fuentes que la primera vez (26 y 27/12/2026): así, si una empresa cambia de color es porque cambiaron sus números, no la forma de medir.
  Deuda (d, D): deuda menos caja del último trimestre / ganancia operativa de 12 meses, EBITDA (TradingView). dn = no gana plata
  Caja (f, F): en cuántos de los últimos 5 años le quedó plata después de equipos y edificios (TradingView)
  Rinde (r, R): ganancia operativa sin impuestos / capital que usa, promedio de hasta 5 años y mínimo 4 (Yahoo Finance)
Se probó sacarlos del balance oficial y se descartó: es anual y llega más tarde, y la deuda figura con nombres distintos en cada empresa.
No toca cuánto se opera, la historia del precio ni las competidoras. El grupo del escalón 3 (bueno, intermedio, caro) lo pone después precio.js."""
import json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

UA = {'User-Agent': 'tablero-inversiones', 'Content-Type': 'application/json'}
COL = ['net_debt_fq', 'net_debt_fy', 'ebitda_ttm', 'free_cash_flow_fy_h']
YAHOO = ['annualOperatingIncome', 'annualTaxRateForCalcs', 'annualInvestedCapital']
PAIS = {'BMFBOVESPA': ('brazil', '.SA'), 'XETR': ('germany', '.DE'), 'FWB': ('germany', '.DE')}  # el resto cotiza en EE.UU.
PLAZO = 240  # segundos para Yahoo: lo que no llegó queda con el dato anterior
HASTA = .15  # si cambian de color más que esto en una semana, cambió la fuente y no las empresas

def pide(url, cuerpo=None, t=12):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, data=cuerpo and json.dumps(cuerpo).encode(), headers=UA), timeout=t))

def bolsa(d): return d['e'].split('-', 1)

def tradingview(L):  # {sigla: {columna: valor}}
    r, M = {}, {}
    for d in L: b, s = bolsa(d); M.setdefault(PAIS.get(b, ('america',))[0], {})[f'{b}:{s}'] = d['t']
    for m, T in M.items():
        for x in pide(f'https://scanner.tradingview.com/{m}/scan', {'symbols': {'tickers': list(T)}, 'columns': COL, 'range': [0, len(T)]}, 40)['data']: r[T[x['s']]] = dict(zip(COL, x['d']))
    return r

def yahoo(d, fin):  # {cierre: {dato: valor}}, o None si no contestó
    b, s = bolsa(d); s = s.replace('.', '-') + PAIS.get(b, ('', ''))[1]
    for i in range(2):
        if time.time() > fin: return None
        try: J = pide(f'https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{s}?symbol={s}&type={",".join(YAHOO)}&period1=1451606400&period2={int(time.time())}')
        except Exception: time.sleep(1.5); continue
        r = {}
        for x in J['timeseries']['result']:
            k = x['meta']['type'][0]
            for e in x.get(k) or []:
                if e: r.setdefault(e['asOfDate'], {})[k] = e['reportedValue']['raw']
        return r
    return None

def deuda(q, m):  # (veces, color); 99 = no gana plata
    n = q['net_debt_fq'] if q['net_debt_fq'] is not None else q['net_debt_fy']; e = q['ebitda_ttm']
    if n is None or e is None: return None
    v = n / e if e > 0 else 99
    return v, 'V' if v <= m else 'A' if v <= 3 else 'R'

def caja(q):
    f = [x for x in q['free_cash_flow_fy_h'] or [] if x is not None][:5]
    if len(f) < 5: return None
    p = sum(x > 0 for x in f); return p, 'V' if p == 5 else 'A' if p == 4 else 'R'

def rinde(y):
    v = [x['annualOperatingIncome'] * (1 - x['annualTaxRateForCalcs']) / x['annualInvestedCapital'] * 100 if x['annualInvestedCapital'] > 0 else None for _, x in sorted(y.items()) if all(k in x for k in YAHOO)][-5:]
    if len(v) < 4 or None in v: return None
    r = sum(v) / len(v); baja = all(a > b for a, b in zip(v, v[1:]))
    return r, 'R' if r < 8 else 'A' if r <= 12 or baja else 'V'

def escalon(d, nd, r):  # nd y r sin redondear. Devuelve (escalón, grupo)
    c = [d['D'], d['F'], d['R']]; roj, ama = c.count('R'), c.count('A')
    if d['g'] == 'vol': return d['s'], d['g']  # no se sabe cuánto se opera
    if d['l'] < 20000 or d.get('lm') is not None:
        if 16000 <= d['l'] < 20000: return 1, 'cerca'
        return 1, 'solida' if not roj and ama < 2 and '?' not in c and not d['y'] else 'resto'
    if d['y'] and d['D'] != 'R': return 0, 'cic'  # materias primas: 4 años no alcanzan
    if roj or ama > 1:
        casi = not roj or roj == 1 and ama <= 1 and (d['R'] == 'R' and r is not None and r >= 6.4 or d['D'] == 'R' and nd is not None and nd <= 3.6 or d['F'] == 'R' and d['f'] == 3)
        return 2, 'cerca' if casi else 'resto'
    if '?' in c: return 0, 'dato'
    if d['s'] == 3: return 3, d['g']
    v = [d.get('h'), d.get('k')]  # recién llega: si no se comparó su precio, la ficha lo dice
    return 3, ['cara', 'una', 'buen'][sum(d['pe'] < x for x in v)] if d.get('pe') and all(v) else 'sin'

def aplicar(d, q, y):  # cambia d; lo que no llegó queda como estaba. Devuelve qué cambió
    antes = (d['D'], d['F'], d['R']), d['s'], d['g']; r1 = lambda x: int(x) if (x := round(x, 1)) == int(x) else x
    a = q and deuda(q, d['m']); b = q and caja(q); c = y and rinde(y)
    nd, r = (99 if d['dn'] else d['d']), d['r']
    if a: nd = a[0]; d.update(d=None if nd == 99 else r1(nd), dn=nd == 99, D=a[1])
    if b: d.update(f=b[0], F=b[1])
    if c: r = c[0]; d.update(r=r1(r), R=c[1])
    d['s'], d['g'] = escalon(d, nd, r)
    return antes, ((d['D'], d['F'], d['R']), d['s'], d['g'])

def correr(t, TV, Y):  # (página nueva, líneas para el registro). Falla sin cambiar nada si algo no cierra
    D = json.loads(re.search(r'^const D=(.*);\r?$', t, re.M)[1]); L = [d for d in D if d.get('D')]
    assert sum(d['t'] in TV for d in L) > .9 * len(L), 'TradingView devolvió pocas empresas: no se cambió nada'
    sin = [d['t'] for d in L if not Y.get(d['t'])]; R = {d['t']: aplicar(d, TV.get(d['t']), Y.get(d['t'])) for d in L}
    color = {k: v for k, v in R.items() if v[0][0] != v[1][0]}; sube = {k: v for k, v in R.items() if v[0][1] != v[1][1]}
    assert len(color) <= HASTA * len(L), f'Cambiarían de color {len(color)} de {len(L)}: parece un cambio de la fuente, no se cambió nada. {sorted(color)}'
    N = {1: 'Liquidez', 2: 'Solidez', 3: 'Negocio', 0: 'Esperan un dato'}
    dice = [f'{len(L)} empresas; Yahoo no contestó por {len(sin)}: {sin[:12]}'] + [f'{k}: deuda, caja y rinde {"".join(a[0])} → {"".join(b[0])}' for k, (a, b) in color.items()] + [f'{k}: de {N[a[1]]} a {N[b[1]]}' for k, (a, b) in sube.items()]
    if not color and not sube: dice.append('Ninguna cambió de color ni de escalón')
    t = re.sub(r'^const D=.*?;(\r?)$', lambda m: 'const D=' + json.dumps(D, ensure_ascii=False, separators=(',', ':')) + ';' + m[1], t, count=1, flags=re.M)
    if len(sin) <= .2 * len(L):  # la fecha del pie se mueve solo si llegó casi todo: si esto se rompe, a los 30 días la página avisa
        t, n = re.subn(r'Datos del \d\d/\d\d/\d{4}', f'Datos del {date.today():%d/%m/%Y}', t, count=1); assert n == 1
    else: dice.append(f'::warning::Yahoo no contestó por {len(sin)} de {len(L)}: su rinde queda como estaba y no se mueve la fecha')
    return t, dice

if __name__ == '__main__':
    t = open('empresas.html', encoding='utf-8', newline='').read(); L = [d for d in json.loads(re.search(r'^const D=(.*);\r?$', t, re.M)[1]) if d.get('D')]
    i = time.time(); TV = tradingview(L)
    with ThreadPoolExecutor(8) as ex: Y = dict(zip([d['t'] for d in L], ex.map(lambda d: yahoo(d, i + PLAZO), L)))
    n, dice = correr(t, TV, Y); print('\n'.join(dice), f'\n{time.time() - i:.0f} segundos')
    if sys.argv[1:] != ['probar']: open('empresas.html', 'w', encoding='utf-8', newline='').write(n)
