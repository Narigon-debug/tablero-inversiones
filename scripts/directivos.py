"""Cuántos directivos de cada empresa compraron y cuántos vendieron sus acciones en el último año -> directivos.json. Corre una vez por mes.

Sale de los formularios que presentan (Form 4 en EE.UU.), leídos por Finnhub con la clave gratis FINNHUB_KEY. Cuenta también a quien tiene más de 10% de la empresa.
Solo cuentan las compras (código P) y las ventas (código S) en el mercado: ni lo que reciben como sueldo ni lo que les retienen por impuestos.
Se piden las de TODAS las empresas: el repositorio es público, y así no se sabe cuáles sigue el usuario.
{"f": día, "p": [las que quedaron para la próxima: sin tiempo o sin respuesta], "n": {sigla: [cuántos compraron, cuántos vendieron, millones de dólares comprados, vendidos]}}
Si se acaba el tiempo guarda lo que juntó. La corrida siguiente pide solo las de "p"; si no hay ninguna y ya se hizo este mes, no pide nada.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

from noticias import RAIZ, UA, empresas

SALIDA, CLAVE = os.path.join(RAIZ, "directivos.json"), os.environ.get("FINNHUB_KEY", "").strip()
PAUSA, TOPE = 2.0, 100  # segundos entre pedidos (la misma clave la usa update.py) y cuántas trae como mucho cada pedido
MINUTOS = 80  # menos que el límite de directivos.yml


class SinPermiso(Exception):
    pass


def pedir(sigla, desde, hasta):
    """La clave va en un encabezado, nunca en la dirección."""
    q = urllib.parse.urlencode({"symbol": sigla, "from": desde, "to": hasta})
    for intento in range(3):
        time.sleep(PAUSA)
        try:
            with urllib.request.urlopen(urllib.request.Request("https://finnhub.io/api/v1/stock/insider-transactions?" + q, headers={**UA, "X-Finnhub-Token": CLAVE}), timeout=25) as r:
                return json.loads(r.read().decode("utf-8")).get("data") or []
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SinPermiso(str(e.code))
            if e.code != 429 or intento == 2:
                raise
            time.sleep(30)


def todas(sigla, desde, hasta, pedir=pedir):
    """Si llegan 100 puede haber más: se parte el período en dos hasta que entren."""
    L = pedir(sigla, desde, hasta)
    if len(L) < TOPE or hasta <= desde:
        return L
    medio = desde + (hasta - desde) // 2
    return todas(sigla, desde, medio, pedir) + todas(sigla, medio + timedelta(days=1), hasta, pedir)


def contar(L, desde):
    """Personas distintas y plata. Un formulario corregido repite la misma operación: cuenta una vez."""
    quien, plata, ya = {"P": set(), "S": set()}, {"P": 0.0, "S": 0.0}, set()
    for x in L:
        c, n = x.get("transactionCode"), " ".join(sorted(str(x.get("name") or "").upper().replace(".", "").replace(",", " ").split()))
        k = (n, x.get("transactionDate"), c, x.get("change"), x.get("transactionPrice"))
        if c not in quien or not n or k in ya or str(x.get("transactionDate") or "") < desde.isoformat() or (x.get("change") or 0) * (1 if c == "P" else -1) <= 0:
            continue
        ya.add(k)
        quien[c].add(n)
        if x.get("currency") in (None, "", "USD"):
            plata[c] += abs(x["change"]) * (x.get("transactionPrice") or 0) / 1e6
    return [len(quien["P"]), len(quien["S"]), round(plata["P"], 1), round(plata["S"], 1)]


def main():
    if not CLAVE:
        return print("::warning::Falta FINNHUB_KEY: quedan los datos anteriores")
    hoy = date.today()
    desde, n, fallas = hoy - timedelta(days=365), {}, 0
    try:
        A = json.load(open(SALIDA, encoding="utf-8"))
        antes, pend, del_mes = A["n"], set(A.get("p") or []), str(A["f"])[:7] == hoy.isoformat()[:7]
    except Exception:
        antes, pend, del_mes = {}, set(), False
    E = [d["t"] for d in empresas() if d["e"].split("-")[0] in ("NYSE", "NASDAQ", "AMEX")]
    if del_mes and "todas" not in sys.argv:
        n = {t: v for t, v in antes.items() if t not in pend}
        E = [t for t in E if t in pend]
        if not E:
            return print("Las de este mes ya están")
    fin, quedan = time.monotonic() + MINUTOS * 60, []
    for i, t in enumerate(E):
        if time.monotonic() > fin:
            quedan += E[i:]
            n.update({t: antes[t] for t in E[i:] if t in antes})
            print(f"::warning::Se acabó el tiempo: quedan {len(E) - i} para la próxima")
            break
        if i % 25 == 0:
            print(f"{i} de {len(E)}", flush=True)
        try:
            L = todas(t, desde, hoy)
            if L:
                n[t] = contar(L, desde)
        except SinPermiso as e:
            return print(f"::warning::Finnhub no deja usar este dato con la clave gratis ({e}): quedan los anteriores")
        except Exception as e:
            fallas += 1
            quedan.append(t)
            if t in antes:
                n[t] = antes[t]
            print(t, type(e).__name__)
        if fallas > 25 and fallas > i / 2:
            return print("::warning::Finnhub no responde: quedan los datos anteriores")
    if len(n) < 100:
        return print(f"::warning::Vinieron solo {len(n)} empresas: algo cambió, quedan los datos anteriores")
    open(SALIDA, "w", encoding="utf-8", newline="\n").write('{"f":"%s","p":%s,"n":{\n%s\n}}\n' % (hoy, json.dumps(quedan), ",\n".join(f"{json.dumps(k)}:{json.dumps(v, separators=(',', ':'))}" for k, v in n.items())))
    print(f"directivos.json: {len(n)} de {len(E)} empresas, {fallas} sin respuesta. En {sum(v[0] >= 3 and v[0] > v[1] for v in n.values())} compraron más de los que vendieron")


if __name__ == "__main__":
    sys.exit(main())
