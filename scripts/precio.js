// Pone al día el precio (PER) de cada empresa en empresas.html. Lo corre GitHub todos los lunes (.github/workflows/analisis.yml).
//   node scripts/precio.js        actualiza PER, competidoras y grupo (bueno, intermedio, caro)
//   node scripts/precio.js base   después de rehacer el análisis a mano: toma los números de hoy como punto de partida
// Es una aproximación: mueve el PER con el precio y supone que la ganancia sigue igual, hasta que se rehace el análisis.
// El PER de las competidoras se mueve con lo que cambió la empresa del medio de su grupo.
const fs = require('fs'), B = 'scripts/base_precio.json';
(async () => {
  const r = await fetch('https://data912.com/live/usa_stocks', {headers: {'User-Agent': 'tablero-inversiones'}, signal: AbortSignal.timeout(30000)});
  if (!r.ok) throw Error('data912 respondió ' + r.status);
  const px = Object.fromEntries((await r.json()).filter(x => x.c > 0).map(x => [x.symbol, x.c])), P = t => px[t.replace('.', '-')] ?? px[t];
  let h = fs.readFileSync('empresas.html', 'utf8');
  const D = JSON.parse(h.match(/^const D=(.*);\r?$/m)[1]), hoy = new Date().toISOString().slice(0, 10);
  const con = D.filter(d => P(d.t));
  if (con.length < D.length * .8) throw Error('Faltan demasiados precios: no se cambió nada');
  if (process.argv[2] === 'base') {
    fs.writeFileSync(B, JSON.stringify({fecha: hoy, claves: 'sigla: [PER, PER de las competidoras, precio en la fecha, último precio visto]', e: Object.fromEntries(con.map(d => [d.t, [d.pe ?? null, d.k ?? null, P(d.t), P(d.t)]]))}).replace(/\],"/g, '],\n"') + '\n');
    return console.log('Base nueva:', con.length, 'empresas');
  }
  const base = JSON.parse(fs.readFileSync(B, 'utf8')), raro = [];
  const GR = Function(h.match(/^const GR=.*$/m)[0] + '\nreturn GR')();
  const mov = {};
  for (const d of con) {
    const b = base.e[d.t]; if (!b) continue;
    const salto = P(d.t) / b[3];
    if (salto < .6 || salto > 1.7) { raro.push(d.t); continue; } // puede ser una división de acciones: no se toca y se avisa
    mov[d.t] = P(d.t) / b[2]; b[3] = P(d.t);
  }
  const med = a => { a = [...a].sort((x, y) => x - y); const n = a.length >> 1; return a.length % 2 ? a[n] : (a[n - 1] + a[n]) / 2; };
  const todo = med(Object.values(mov)), g = {};
  for (const d of D) if (mov[d.t]) (g[GR(d)] ??= []).push(mov[d.t]);
  const r1 = x => Math.round(x * 10) / 10, camb = [];
  for (const d of D) {
    const b = base.e[d.t]; if (!b || !mov[d.t]) continue;
    if (b[0]) d.pe = r1(b[0] * mov[d.t]);
    if (b[1]) d.k = r1(b[1] * (g[GR(d)].length >= 5 ? med(g[GR(d)]) : todo));
    if (d.s === 3 && d.pe) {
      const v = [d.h, d.k].filter(Boolean), n = v.filter(x => d.pe < x).length, a = d.g;
      d.g = v.length < 2 ? 'sin' : ['cara', 'una', 'buen'][n];
      if (a !== d.g) camb.push(`${d.t}: ${a} → ${d.g}`);
    }
  }
  h = h.replace(/^const D=.*?;(\r?)$/m, (_, c) => 'const D=' + JSON.stringify(D) + ';' + c);
  const f = hoy.split('-').reverse().join('/');
  if (!/<span id="pf">[^<]*<\/span>/.test(h)) throw Error('No encuentro la fecha de los precios');
  h = h.replace(/<span id="pf">[^<]*<\/span>/, `<span id="pf">${f}</span>`);
  fs.writeFileSync('empresas.html', h);
  fs.writeFileSync(B, JSON.stringify(base).replace(/\],"/g, '],\n"') + '\n');
  console.log(Object.keys(mov).length, 'precios al', f, '· cambiaron de grupo:', camb.join(', ') || 'ninguna');
  if (raro.length) console.log('::warning::Saltos raros de precio, revisar si dividieron acciones: ' + raro.join(', '));
})().catch(e => { console.error(e.message); process.exit(1); });
