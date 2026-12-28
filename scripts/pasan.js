// Qué empresas pasan TODOS los filtros con números -> scripts/pasan.json. Lo lee update.py para avisar por Telegram cuando entra una nueva.
// Corre los lunes, después de precio.js. Usa la misma regla que "Para mirar" (todo, en empresas.html): hay una sola versión.
const fs = require('fs');
const lista = (h = fs.readFileSync('empresas.html', 'utf8')) => {
  const L = h.replace(/\r/g, '').split('\n'), una = i => { const a = L.filter(x => x.startsWith(i)); if (a.length !== 1) throw Error('No encuentro una sola vez: ' + i); return a[0]; };
  const a = L.findIndex(x => x.startsWith('const CA=')), b = L.findIndex(x => x.startsWith('AN=Analisis('));
  if (a < 0 || b < a) throw Error('No encuentro las reglas en empresas.html');
  const base = "const nf=(x,k=1)=>x.toLocaleString('es-AR',{maximumFractionDigits:k}),esc=x=>x,M=()=>'',mios=[],C={};const opera=d=>d.l>=20000&&d.lm==null;let AN;\n";
  if (!una('const I={').includes('opera=d=>d.l>=20000&&d.lm==null')) throw Error('Cambió la regla de liquidez: actualizar pasan.js');
  return Function(base + una('const D=') + '\n' + L.slice(a, b).join('\n') + '\nreturn D.filter(todo).sort((x,y)=>(puntaje(y)??-1)-(puntaje(x)??-1)).map(d=>({t:d.t,n:d.n,i:d.i}))')();
};
if (require.main === module) {
  const P = lista();
  if (P.length > 40) throw Error('Pasan ' + P.length + ': algo está mal, no se guarda');
  fs.writeFileSync('scripts/pasan.json', JSON.stringify({f: new Date().toISOString().slice(0, 10), pasan: P}).replace(/\{"t"/g, '\n{"t"') + '\n');
  console.log('Pasan todo:', P.map(x => x.n).join(', ') || 'ninguna');
}
module.exports = lista;
