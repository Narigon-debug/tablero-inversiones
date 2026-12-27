// Foto del Puntaje, para comprobar hacia adelante si sirve. Se corre a mano desde la carpeta del proyecto:
//   node scripts/foto.js            guarda fotos/AAAA-MM-DD.json con el puntaje, la calidad y el precio de hoy de cada empresa
//   node scripts/foto.js comparar   dice cómo le fue a cada tercio del Puntaje desde cada foto y lo escribe al pie de empresas.html
// Solo datos públicos: nunca lo que tiene el usuario. Los precios no cuentan dividendos y hay que revisar si hubo división de acciones (split).
const fs = require('fs');
const precios = async () => {
  const r = await fetch('https://data912.com/live/usa_stocks', {headers: {'User-Agent': 'tablero-inversiones'}, signal: AbortSignal.timeout(30000)});
  if (!r.ok) throw Error('data912 respondió ' + r.status);
  return Object.fromEntries((await r.json()).filter(x => x.c > 0).map(x => [x.symbol, x.c]));
};
const medir = () => { // usa las mismas cuentas de empresas.html, así no hay dos versiones de la regla
  const h = fs.readFileSync('empresas.html', 'utf8').replace(/\r/g, '');
  const linea = i => { const l = h.split('\n').filter(x => x.startsWith(i)); if (l.length !== 1) throw Error('No encuentro una sola vez: ' + i); return l[0]; };
  const cod = ['const D=', 'const CA=', 'const CREC=', 'const GR=', 'const medio=', 'conR.forEach', 'const cal=', 'const caro=', 'const puesto=', 'const PJ=', 'D.forEach(d=>{const x=CA', 'const puntaje='].map(linea).join('\n');
  return Function(cod + '\nreturn D.map(d=>({t:d.t,p:puntaje(d),q:cal(d)&&cal(d).si,n:cal(d)&&cal(d).n,e:d.s,pr:caro(d)}))')();
};
(async () => {
  const px = await precios(), hoy = new Date().toISOString().slice(0, 10);
  if (process.argv[2] !== 'comparar') {
    const L = medir().map(x => ({...x, usd: px[x.t.replace('.', '-')] ?? px[x.t] ?? null}));
    if (L.filter(x => x.usd).length < L.length * .8) throw Error('Faltan demasiados precios: no se guardó nada');
    fs.mkdirSync('fotos', {recursive: true});
    if (fs.existsSync(`fotos/${hoy}.json`)) throw Error('Ya hay una foto de hoy: no se pisa');
    fs.writeFileSync(`fotos/${hoy}.json`, JSON.stringify({fecha: hoy, sp500: px.VOO ?? null, claves: 't sigla, p puntaje, q señales de calidad a favor de n, e escalón, pr precio contra su historia y competidoras %, usd precio', empresas: L}).replace(/\{"t"/g, '\n{"t"') + '\n');
    return console.log(`fotos/${hoy}.json:`, L.length, 'empresas,', L.filter(x => x.p != null).length, 'con puntaje,', L.filter(x => x.usd).length, 'con precio');
  }
  const med = a => { a = [...a].sort((x, y) => x - y); const n = a.length >> 1; return a.length % 2 ? a[n] : (a[n - 1] + a[n]) / 2; };
  let primera = null;
  for (const f of fs.readdirSync('fotos').sort()) {
    const J = JSON.parse(fs.readFileSync('fotos/' + f, 'utf8')), L = J.empresas.filter(x => x.p != null && x.usd && px[x.t]).sort((a, b) => b.p - a.p).map(x => (px[x.t] / x.usd - 1) * 100);
    const k = Math.floor(L.length / 3), g = [L.slice(0, k), L.slice(k, -k), L.slice(-k)];
    console.log(f, ['puntaje alto', 'medio', 'bajo'].map((n, i) => `${n}: ${med(g[i]).toFixed(1)}% (${g[i].length})`).join(' · '));
    primera ??= {f: J.fecha, v: g.map(med), sp: J.sp500 && px.VOO ? (px.VOO / J.sp500 - 1) * 100 : null};
  }
  const dias = primera && Math.floor((Date.now() - new Date(primera.f)) / 864e5);
  if (!primera || dias < 30) return;
  const p = x => (x > 0 ? '+' : '') + x.toLocaleString('es-AR', {maximumFractionDigits: 1}) + '%';
  const txt = `Prueba del Puntaje, desde el ${primera.f.split('-').reverse().join('/')} (${Math.floor(dias / 30)} ${dias < 60 ? 'mes' : 'meses'}): las de puntaje alto ${p(primera.v[0])}, las del medio ${p(primera.v[1])}, las de puntaje bajo ${p(primera.v[2])}` + (primera.sp == null ? '' : `, el S&amp;P 500 ${p(primera.sp)}`) + '. Es la empresa del medio de cada grupo, sin dividendos. Con menos de 3 años puede ser suerte.';
  const h = fs.readFileSync('empresas.html', 'utf8');
  if (!/<p id="prueba">.*?<\/p>/.test(h)) throw Error('No encuentro dónde escribir la prueba');
  fs.writeFileSync('empresas.html', h.replace(/<p id="prueba">.*?<\/p>/, () => `<p id="prueba">${txt}</p>`));
})().catch(e => { console.error(e.message); process.exit(1); });
