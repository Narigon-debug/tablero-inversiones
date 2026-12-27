// Precio en su bolsa de cada empresa de empresas.html. Lo usan precio.js y foto.js.
// Primero data912. Las que ahí no están (casi todas de afuera de EE.UU.) salen de TradingView. Devuelve {sigla: precio}
const UA = {'User-Agent': 'tablero-inversiones'};
module.exports = async D => {
  const r = await fetch('https://data912.com/live/usa_stocks', {headers: UA, signal: AbortSignal.timeout(30000)});
  if (!r.ok) throw Error('data912 respondió ' + r.status);
  const px = Object.fromEntries((await r.json()).filter(x => x.c > 0).map(x => [x.symbol, x.c]));
  const falta = D.filter(d => d.w && !(px[d.t.replace('.', '-')] ?? px[d.t])), M = {};
  // En Brasil y Alemania una sigla puede repetir la de otra empresa en EE.UU.: esas van siempre por su bolsa
  for (const d of [...falta, ...D.filter(d => /^(BMFBOVESPA|XETR)-/.test(d.e) && !falta.includes(d))]) (M[/^BMF/.test(d.e) ? 'brazil' : /^XETR/.test(d.e) ? 'germany' : 'america'] ??= {})[d.e.replace('-', ':')] = d.t;
  await Promise.all(Object.entries(M).map(async ([m, s]) => {
    try {
      const r = await fetch(`https://scanner.tradingview.com/${m}/scan`, {method: 'POST', headers: {...UA, 'Content-Type': 'application/json'}, body: JSON.stringify({symbols: {tickers: Object.keys(s)}, columns: ['close']}), signal: AbortSignal.timeout(30000)});
      if (!r.ok) throw Error(r.status);
      for (const x of (await r.json()).data) if (x.d[0] > 0) px[s[x.s]] = x.d[0];
    } catch (e) { console.log('::warning::Sin precios de TradingView (' + m + '): ' + e.message); }
  }));
  return px;
};
