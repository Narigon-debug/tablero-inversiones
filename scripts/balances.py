"""Calidad de la ganancia de cada empresa, con los balances anuales oficiales (SEC, EE.UU.).
Se corre a mano desde la carpeta del proyecto:  python scripts/balances.py
Reescribe en empresas.html la lista CA (datos) y los límites CREC (crecimiento) y RESP (respaldo): el 20% peor de la lista. Tarda alrededor de un minuto.
CA = [plata que entró, ganancia (miles de millones de US$), cambio en la cantidad de acciones %, cambio en los activos %, balance, respaldo]
respaldo = (plata que entró − ganancia) / todo lo que tiene la empresa, en %"""
import gzip, json, re, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

NI = ['NetIncomeLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic', 'ProfitLoss']
CFO = ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations']
ACC = ['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted']

def balances(cik):
    r = urllib.request.Request(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json', headers={'User-Agent': 'tablero-inversiones', 'Accept-Encoding': 'gzip'})
    b = urllib.request.urlopen(r, timeout=50).read()
    time.sleep(.3)  # la SEC pide no pasar de 10 pedidos por segundo
    return json.loads(gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b)['facts']['us-gaap']

dias = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days

def serie(g, tag):  # {cierre: valor}, solo años completos; se queda con la última versión presentada
    s = {}
    for u in g.get(tag, {}).get('units', {}).values():
        for x in u:
            if not x['form'].startswith('10-K') or 'start' in x and not 340 <= dias(x['start'], x['end']) <= 385: continue
            if x['end'] not in s or x['filed'] >= s[x['end']][1]: s[x['end']] = (x['val'], x['filed'])
    return {k: v[0] for k, v in s.items()}

def medir(cik):
    g = balances(cik)
    ganancias = [s for s in (serie(g, t) for t in NI) if s]
    fin = max(max(s) for s in ganancias)
    ant = max(e for s in ganancias for e in s if 350 <= dias(e, fin) <= 380)
    def par(tags, n=2):
        for t in tags:
            s = serie(g, t); v = [next((s[e] for e in s if abs(dias(e, f)) < 8), None) for f in (fin, ant)[:n]]
            if None not in v: return v
    ni, cf, sh, a = par(NI, 1), par(CFO, 1), par(ACC), par(['Assets'])
    return [round(cf[0] / 1e9, 1), round(ni[0] / 1e9, 1), round((sh[0] / sh[1] - 1) * 100, 1) if sh else None, round((a[0] / a[1] - 1) * 100) if a else None, fin[:7], round((cf[0] - ni[0]) / a[0] * 100, 1) if a else None]

def uno(p):
    try: return p[0], medir(p[1])
    except Exception as e: return p[0], repr(e)

if __name__ == '__main__':
    cik = json.load(open('scripts/cik.json'))
    with ThreadPoolExecutor(4) as ex: r = dict(ex.map(uno, cik.items()))
    mal = {k: v for k, v in r.items() if isinstance(v, str)}
    ca = {k: v for k, v in sorted(r.items()) if k not in mal}
    print(len(ca), 'empresas; sin datos:', mal)
    assert len(ca) > .9 * len(cik), 'Fallaron demasiadas: no se cambió nada'
    crec = sorted(v[3] for v in ca.values() if v[3] is not None); lim = crec[int(len(crec) * .8)]
    resp = sorted(v[5] for v in ca.values() if v[5] is not None); piso = resp[int(len(resp) * .2)]
    t = open('empresas.html', encoding='utf-8', newline='').read()
    t, n = re.subn(r'const CA=\{.*?\};', lambda m: 'const CA=' + json.dumps(ca, separators=(',', ':')) + ';', t, count=1)
    t, m = re.subn(r'const CREC=-?\d+;', f'const CREC={lim};', t, count=1)
    t, p = re.subn(r'const RESP=-?[\d.]+;', f'const RESP={piso};', t, count=1)
    assert n == m == p == 1
    open('empresas.html', 'w', encoding='utf-8', newline='').write(t)
