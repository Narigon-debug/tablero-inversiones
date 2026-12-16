# Tablero de inversiones

Página: https://narigon-debug.github.io/tablero-inversiones/

Un tablero simple para ver cuánto tenés, cómo viene, y probar qué pasaría si cambian los precios.
En este repositorio solo hay **precios públicos y noticias**. Las cantidades de cada persona se guardan
únicamente en su navegador (celu o compu), nunca acá.

## Qué muestra

1. **Cuánto tengo**: el total en dólares o en pesos, lo que cambió hoy, en el último mes y la ganancia contra lo que pagaste.
2. **Cómo cambió mi plata**: gráfico de lo que valdría lo que tenés hoy en cada fecha (7 días a ~1 año) y qué parte lo movió.
3. **Dónde está mi plata**: cómo se reparte entre Nvidia, Google, Bitcoin y efectivo, y cuánto te afecta un 10% de cada uno.
4. **Simulador**
   - *¿Y si cambian los precios?*: barras para subir o bajar cada precio y el dólar, con casos armados.
   - *¿Y si reparto distinto?*: elegís porcentajes y te dice cuánto comprar o vender, y cómo te habría ido con ese reparto.
   - *¿Cuánto podría tener?*: proyección a varios años con tus supuestos y lo que sumás por mes.
5. **Noticias**: Ámbito, Infobae, Yahoo Finance, Investing y Google News. Las importantes se marcan.
6. **Mis tenencias**: cargás cantidades y precio de compra. Botón para copiar un link y usarlo en otro dispositivo.

## Cómo funciona

- `scripts/update.py` corre solo en GitHub Actions cada ~5 minutos (GitHub a veces lo demora hasta 15).
  Trae precios (data912, Bitget, CoinGecko, dolarapi, argentinadatos), noticias por RSS, guarda `data.json`
  y `history.json`, avisa por Telegram y publica la página.
- Si una fuente se cae, se conserva el último dato conocido y la página lo marca como "sin actualizar".

## Avisos por Telegram

1. En Telegram, hablale a **@BotFather**, mandá `/newbot` y guardá el **token**.
2. Mandale cualquier mensaje a tu bot nuevo.
3. Hablale a **@userinfobot** para saber tu **Id**.
4. En GitHub: *Settings → Secrets and variables → Actions → New repository secret*:
   - `TELEGRAM_TOKEN` = el token
   - `TELEGRAM_CHAT_ID` = tu Id
5. En 5 a 15 minutos llega un mensaje de "conectado".

Por defecto avisa cuando un precio se mueve ±3% desde el último aviso. Para cambiarlo:
*Settings → Secrets and variables → Actions → Variables → New repository variable* `ALERT_PCT` (por ejemplo `5`).

## Usarlo como app en el celu

Abrí la página en el celu y elegí **"Agregar a pantalla de inicio"** (Chrome: menú ⋮; iPhone/Safari: botón compartir).
Queda con ícono propio, como una app.

Esto no es una recomendación de inversión.
