// Lo que comparten empresas.html y obligaciones.html: tabla por escalón, los tres pasos (elegir, conocerla, decidir) y candidatas.
// Está una sola vez para que las dos partes se vean y se usen igual. Cada página pasa sus columnas y sus preguntas.
function Analisis(o){
const {D,$,esc,C,P}=o,VAR='?AVR';
document.head.insertAdjacentHTML('beforeend',`<style>
.sol{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:10px 0;border-top:1px solid var(--line);color:var(--soft);font-size:13.5px}
.sol button{min-height:36px;border:1px solid var(--line);border-radius:18px;background:var(--in);padding:0 12px;cursor:pointer;color:var(--ink);font-size:14px}
.sol button[aria-pressed=true]{border-color:var(--v);color:var(--v)}
.tb{display:grid;margin:0 -6px}
.tb>*{display:grid;grid-template-columns:minmax(0,1fr) repeat(var(--n),minmax(60px,19%));align-items:center;text-align:right}
.tb .th button{border:0;background:none;color:var(--soft);font-size:13px;min-height:38px;padding:0 4px;text-align:right;cursor:pointer;white-space:nowrap}
.tb .th button.on{color:var(--ac);font-weight:600}
.tb .fi{border:0;border-top:1px solid var(--line);background:none;min-height:44px;padding:0;cursor:pointer;width:100%}
.tb .fi:hover{background:var(--in)}
.tb .fi>*{padding:0 6px;font-size:14.5px;white-space:nowrap}
.tb .fi>:first-child{text-align:left;overflow:hidden;text-overflow:ellipsis;font-size:15px}
.tb .fi b{font-weight:500;color:var(--c)}.tb .fi b.on{align-self:stretch;display:grid;align-items:center;background:rgba(240,176,74,.07);font-weight:700}
.tb .fi.no{opacity:.45}.tb em{font-style:normal;font-weight:700;margin-left:6px}
.nt{color:var(--soft);font-size:13.5px;margin:0;padding:8px 0 12px}
.ver{width:100%;min-height:42px;border:0;border-top:1px solid var(--line);background:none;color:var(--ac);cursor:pointer}
#can{margin-left:0}#can h3{font-size:14px;margin:10px 0 0;color:var(--c)}
.ac .sg.te{border-color:rgba(240,176,74,.4);color:var(--ac)}
.pr{height:5px;border-radius:3px;background:var(--in);margin:16px 0 20px;overflow:hidden}.pr s{display:block;height:100%;background:var(--ac)}
.qq{font-size:21px;line-height:1.3;margin:0 0 12px;font-weight:650}
.dt{background:var(--in);border-radius:12px;padding:11px 13px;margin:0 0 18px;color:var(--soft);font-size:14.5px}.dt b{color:var(--ink)}
.rs{display:grid;gap:8px}.rs button{min-height:54px;border:1px solid var(--line);border-radius:12px;background:var(--in);cursor:pointer;font-size:16.5px;font-weight:600;color:var(--c)}
.rs button.el{border-color:var(--c)}
.or{font-size:12.5px;padding:12px 0 0}.pd{border-top:1px solid var(--line);padding:10px 0 0}.pd small{display:block;color:var(--soft);font-size:13.5px;margin:2px 0 9px}.vr{border-left:4px solid var(--c);padding:2px 0 2px 13px;margin:16px 0}.vr b{display:block;font-size:21px;color:var(--c)}
.li{margin:0 0 14px;padding:0;list-style:none}.li li{padding:7px 0;border-top:1px solid var(--line)}
.lt{font-weight:600;margin:0 0 4px;color:var(--c)}
#no,#en{width:100%;margin:6px 0 14px}#en{height:auto;min-height:84px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--in);color:var(--ink);font:inherit;font-size:16px;resize:vertical;box-sizing:border-box}
.ep{display:flex;align-items:center;gap:10px;width:100%;min-height:48px;border:0;border-top:1px solid var(--line);background:none;text-align:left;cursor:pointer;padding:8px 0;font-size:16px}.ep i{font-style:normal;font-weight:700;color:var(--c);width:20px;text-align:center}.ep span{flex:1}.ep small{display:block;color:var(--soft);font-size:13.5px}
.ps{display:flex;gap:12px;align-items:flex-start;width:100%;border:0;border-top:1px solid var(--line);background:none;text-align:left;padding:12px 0;cursor:pointer;font:inherit;color:inherit}
.ps i{flex:none;display:grid;place-items:center;width:26px;height:26px;border-radius:50%;border:2px solid var(--c);color:var(--c);font-style:normal;font-weight:700;font-size:13px}
.ps span{flex:1}.ps b{display:block;font-size:16px}.ps small{display:block;font-size:14.5px;line-height:1.4;color:var(--c)}.ps small.oj{color:var(--a)}
.sg.go{background:rgba(240,176,74,.14);min-height:50px;font-size:16.5px}.ac.p3{margin-top:12px}
.do p{margin:0 0 10px;font-size:14.5px;color:var(--soft)}.do b{color:var(--c)}
</style>`);
const est={}; // por escalón: columna que ordena, al revés, filtros 🟢 y si muestra todas
const tests=()=>P&&P.leerTests?P.leerTests():{};
const test=d=>tests()[o.h+':'+d.t];
// Cómo termina cada una: V lista para decidir, A falta resolver algo, comprar y esperar son decisiones tuyas, R descartada
const EST={V:['🟢 Lista para decidir','V'],A:['🟡 Falta resolver algo','A'],comprar:['🧪 La querés comprar','V'],esperar:['🎯 Esperás mejor precio','A'],tengo:['💼 Ya la compraste','V'],R:['✕ Descartada','R']};
const rojas=d=>o.auto(d).filter(x=>x[1]==='R').map(x=>x[0]);
// Lo que queda sin resolver: cada "No sé", y lo que está en contra mientras no lo aceptes
const faltan=(d,t)=>t.r.filter(x=>x===1).length+(t.ok?0:t.r.filter(x=>x===0).length+rojas(d).length);
// Un No en una pregunta clave, o tres No, la descarta. Lo que decidiste vale aunque quede algo sin resolver: el ⚠ lo sigue mostrando
const estado=(d,t)=>t.e==='no'||t.r.filter(x=>x===0).length>2||o.preg.some((p,i)=>p.k&&t.r[i]===0)?'R':t.e?t.e==='comprar'&&t.f&&P.compreDesde(k=>o.es(k,d),t.f)?'tengo':t.e:faltan(d,t)?'A':'V';
const baja=d=>{const t=test(d);return!!t&&estado(d,t)==='R'};
const marca=d=>{const t=test(d);if(!t)return'';const v=estado(d,t);return`<em style="color:${C[EST[v][1]]}" title="${EST[v][0]}">${({V:'✓',A:'●',comprar:'✓',tengo:'✓',esperar:'◷',R:'✕'})[v]}${t.e&&v!=='R'&&faltan(d,t)?' ⚠':''}</em>`};
const orden=(a,c,rev)=>{const f=o.cols[c],k=d=>f.v(d);return[...a].sort((x,y)=>{const p=k(x),q=k(y);if(p==null||q==null)return(p==null)-(q==null);return(p<q?-1:p>q?1:0)*(f.up?-1:1)*(rev?-1:1)})};
const tabla=(a,cs,e)=>`<div class="tb" style="--n:${cs.length}"><div class="th"><span></span>${cs.map(c=>`<button data-or="${c}" class="${e.c===c?'on':''}" aria-pressed="${e.c===c}">${o.cols[c].t}${e.c===c?(e.rev?' ▲':' ▼'):''}</button>`).join('')}</div>${a.map(d=>`<button class="fi${e.can||!baja(d)?'':' no'}" data-t="${esc(d.t)}"><span>${esc(d.n)}${marca(d)}</span>${cs.map(c=>{const f=o.cols[c];return`<b class="${e.c===c?'on':''}" style="--c:${f.n?'var(--ink)':C[f.c(d)]}">${f.v(d)==null&&!f.s0?'—':f.s(d)}</b>`}).join('')}</button>`).join('')}</div>`;
const listas={};
// Contenido de un escalón: filtros, tabla ordenada y qué significa la columna elegida
const adentro=s=>{const {a,cs}=listas[s],e=est[s],fs=[...cs.filter(c=>!o.cols[c].n),...((o.extra||{})[s]||[])],b=orden(a.filter(d=>[...e.f].every(c=>o.cols[c].c(d)==='V')),e.c,e.rev).sort((x,y)=>baja(x)-baja(y)),n=e.todas||b.length<=10?b.length:8,f=o.cols[e.c];
 e.vis=b;
 return`${fs.length&&(a.length>3||e.f.size)?`<div class="sol"><span>Dejar solo</span>${fs.map(c=>`<button data-so="${c}" aria-pressed="${e.f.has(c)}">${o.cols[c].v?'🟢 ':''}${o.cols[c].t}</button>`).join('')}${e.f.size?`<span>Quedan <b>${b.length}</b></span>`:''}</div>`:''}${b.length?tabla(b.slice(0,n),cs,e):'<p class="nt">Ninguna cumple todo eso. Sacá un filtro.</p>'}${n<b.length?`<button class="ver" data-ve>Ver las ${b.length-n} que faltan</button>`:''}${b.length?`<p class="nt"><b>${f.t}:</b> ${f.d} ${e.rev?'':f.o||'Mejor primero.'}</p>`:''}`};
const paso=(s,a,q)=>{const cs=o.pasos[s];if(!cs||!a.length)return null;listas[s]={a,cs};est[s]=est[s]||{c:cs[0],rev:false,f:new Set(),todas:false};if(q)est[s].f.clear();return`<div data-ps="${s}">${adentro(s)}</div>`};
// Candidatas: las que pasaste por el test, agrupadas por lo que falta hacer con cada una
const cand=()=>{const el=$('can');if(!el)return;const T=tests(),a=D.filter(d=>T[o.h+':'+d.t]),g={V:[],A:[],comprar:[],esperar:[],tengo:[],R:[]};a.forEach(d=>g[estado(d,T[o.h+':'+d.t])].push(d));
 est.can=est.can||{c:o.comp[0],rev:false,f:new Set(),can:1};const e=est.can,K=Object.keys(g);e.vis=K.flatMap(v=>g[v]=orden(g[v],e.c,e.rev));
 const ab=el.open,vb=el.querySelector('.ds')?.open,vd=el.querySelector('.ds2')?.open,h=v=>`<h3 style="--c:${C[EST[v][1]]}">${EST[v][0]}</h3>`,vivas=a.length-g.R.length;
 el.innerHTML=`<summary class="top"><div><h2>🧭 Mis candidatas</h2><span>${vivas?[g.V.length&&g.V.length+' para decidir',g.A.length&&g.A.length+' con algo pendiente',g.comprar.length&&g.comprar.length+' para comprar',g.esperar.length&&g.esperar.length+' esperando precio',g.tengo.length&&g.tengo.length+' ya comprada'+(g.tengo.length>1?'s':'')].filter(Boolean).join(' · '):'Abrí una empresa y tocá Seguir'}</span></div><b>${vivas||''}</b></summary><div data-ps="can">${a.length?K.filter(v=>v!=='R'&&g[v].length).map(v=>h(v)+tabla(g[v],o.comp,e)).join('')+(vivas?`<p class="nt"><b>${o.cols[e.c].t}:</b> ${o.cols[e.c].d}</p>`:'')+(g.R.length?`<details class="g ds" style="--c:${C.R}"><summary><span>Descartadas</span><b>${g.R.length}</b></summary>${tabla(g.R,o.comp,e)}</details>`:'')+diario(a):`<p class="nt">Son tres pasos: elegir (lo hace la app), conocerla (${o.preg.length} preguntas cortas) y decidir: comprar, esperar mejor precio o descartarla.</p>`}</div>`;el.open=ab;if(vb&&el.querySelector('.ds'))el.querySelector('.ds').open=true;if(vd&&el.querySelector('.ds2'))el.querySelector('.ds2').open=true};
const clic=ev=>{const w=ev.target.closest('[data-ps]');if(!w)return;const s=w.dataset.ps,e=est[s],b=ev.target.closest('button');if(!b||!e)return;
 if(b.dataset.t){o.setVis(e.vis);return} // la ficha la abre la página; Anterior y Siguiente siguen este orden
 if(b.dataset.or){e.rev=e.c===b.dataset.or?!e.rev:false;e.c=b.dataset.or}
 else if(b.dataset.so){e.f.has(b.dataset.so)?e.f.delete(b.dataset.so):e.f.add(b.dataset.so)}
 else if('ve'in b.dataset)e.todas=true;else return;
 s==='can'?cand():w.innerHTML=adentro(s)};
/* ---------- Quiero saber más: el estudio de 9 puntos, solo donde la página lo define (acciones) ---------- */
let ei;
const ES={2:['✓','V'],1:['?','A'],0:['✕','R']},vacio=()=>({r:o.est.map(()=>null),n:o.est.map(()=>''),f:''}),estu=t=>t.i&&t.i.r.length===o.est.length?t.i:vacio();
const cuenta=t=>{const r=estu(t).r,c=x=>r.filter(y=>y===x).length;return{si:c(2),ns:c(1),no:c(0),falta:c(null),n:r.length}};
const resu=t=>{const c=cuenta(t);return c.falta===c.n?'Sin empezar':[c.si&&c.si+' a favor',c.no&&c.no+' en contra',c.ns&&c.ns+' sin saber',c.falta&&(c.falta>1?'faltan ':'falta ')+c.falta].filter(Boolean).join(' · ')};
// q: qué formulario presenta la que no usa el 10-K (20-F, 40-F de Canadá) o 'no' si no presenta en EE.UU.
const sec=d=>d.q==='no'?`https://es.tradingview.com/symbols/${encodeURIComponent(d.e)}/financials-overview/`:`https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(d.t.replace('.','-'))}&type=${d.q||'10-K'}`;
const afuera=d=>({'40-F':'Es de Canadá: su balance se llama 40-F y las partes tienen otros números. Guiate por los títulos.',no:'No presenta en EE.UU.: buscá "annual report" en la página de la empresa, en relación con inversores. Las partes tienen otros números: guiate por los títulos.'})[d.q]||'';
const indice=()=>{const t=tv(td),E=estu(t),c=cuenta(t),claves=o.est.filter((p,i)=>p.k&&E.r[i]===0);
 const fin=c.falta?'':claves.length?['R','No convence: '+claves.map(p=>p.t.toLowerCase()).join(' y ')+' en contra. Con eso solo ya conviene esperar o descartarla.']:c.no>2?['R',`Hay ${c.no} cosas en contra. Pensalo dos veces.`]:c.ns?['A','Terminaste, pero queda algo sin saber. Averigualo antes de poner plata.']:c.no?['A','Terminaste. Mirá si lo que quedó en contra lo compensa el precio.']:['V','Terminaste y no quedó nada en contra. Falta decidir cuánto y a qué precio.'];
 $('card').innerHTML=cab('Quiero saber más').replace('data-te="ficha"','data-te="p3"')+(fin?`<div class="vr" style="--c:${C[fin[0]]}"><b style="font-size:18px">${resu(t)}</b>${fin[1]}</div>`:`<p class="nt">${c.falta===c.n?`Son ${c.n} puntos. Leé, contestá y anotá qué encontraste. No hace falta hacerlo de una vez: queda guardado.`:resu(t)+'.'}</p>`)+
 o.est.map((p,i)=>{const e=ES[E.r[i]];return`<button class="ep" data-te="e${i}" style="--c:${e?C[e[1]]:C['?']}"><i>${e?e[0]:i+1}</i><span>${p.t}${E.n[i]?`<small>${esc(E.n[i])}</small>`:''}</span>›</button>`}).join('')+
 `<div class="lk" style="margin-top:12px"><a href="${sec(td)}" target="_blank" rel="noopener">📄 ${td.q==='no'?'Sus cuentas en TradingView':`Balance oficial (${td.q||'10-K'})`} ↗<small style="display:block;color:var(--soft);font-size:13.5px">${afuera(td)||'Abrí el último y tocá Traducir en el navegador.'}</small></a></div><div class="ac"><button class="sg te full" data-te="ecop">📋 Copiar todo para estudiarla con Claude</button></div><p class="nt">Los puntos salen de Buffett, Graham y estudios. Ayudan a no saltearse nada, pero no aseguran que gane.</p>`;$('dl').scrollTop=0};
const pasoE=()=>{const p=o.est[ei],E=estu(tv(td)),dt=p.h(td),B=(v,t,c)=>`<button data-te="v${v}" class="${E.r[ei]===v?'el':''}" style="--c:${C[c]}">${t}</button>`;
 $('card').innerHTML=cab(`Punto ${ei+1} de ${o.est.length} · ${p.t}`).replace('data-te="ficha"','data-te="estudio"')+`<div class="pr"><s style="width:${(ei+1)/o.est.length*100}%"></s></div><h3 class="qq">${p.q}</h3>${dt?`<div class="dt">${dt}</div>`:''}<div class="do"><p style="--c:var(--ink)"><b>Dónde mirar:</b> ${td.q&&p.wa?p.wa.replace('Balance oficial (20-F)',td.q==='no'?'Balance anual':`Balance oficial (${td.q})`).replace('20-F',td.q==='no'?'Balance anual':td.q)+(afuera(td)?' '+afuera(td):''):p.w}</p><p style="--c:${C.V}"><b>Buena señal:</b> ${p.b}</p><p style="--c:${C.R}"><b>Mala señal:</b> ${p.m}</p></div>${p.no&&td.g==='sector'?'<p class="nt">⚠ En bancos y seguros este punto no se mide así: contestá No sé y buscá su capital regulatorio.</p>':''}
 <textarea id="en" maxlength="240" aria-label="Qué encontraste" placeholder="Qué encontraste, con el número">${esc(E.n[ei])}</textarea><div class="rs">${B(2,'Sí','V')}${B(1,'No sé','A')}${B(0,'No','R')}</div>
 <div class="ac" style="margin-top:14px"><a class="sg" style="display:grid;place-items:center;text-decoration:none" href="${sec(td)}" target="_blank" rel="noopener">📄 ${td.q==='no'?'Cuentas':'Balance'} ↗</a><button class="sg te" data-te="ecop1">📋 Preguntarle a Claude</button></div><p class="nt or">${p.o}</p>${ei?'<div class="nx"><button data-te="eatras">← Anterior</button></div>':''}`;
 $('en').onchange=()=>notaE();$('dl').scrollTop=0};
const notaE=r=>{const E=estu(tv(td)),R=[...E.r],n=[...E.n];n[ei]=$('en').value.trim().slice(0,240);if(r!=null)R[ei]=r;guardar({i:{r:R,n,f:new Date(Date.now()-108e5).toISOString().slice(0,10)}})};
const pedE=l=>`Ayudame a estudiar a ${o.pide(td)}. Usá su último balance anual (${td.q==='no'?'el de su página, no presenta en EE.UU.':td.q||'10-K'}) y los oficiales anteriores. Decime de qué parte sale cada dato, separá hechos de opiniones y avisame si algo no lo encontrás.\n\nQuiero saber:\n${l.map((p,i)=>`${i+1}. ${p.t}: ${p.a}.`).join('\n')}\n\nExplicámelo simple y corto. No me digas si comprarla.`;
/* ---------- Diario: qué pasó desde cada decisión. Los precios los guarda y los compara index.html ---------- */
const DEC={comprar:'Comprar',esperar:'Esperar',no:'Descartar'},fe=f=>f.split('-').reverse().map(Number).join('/'),pc=x=>x==null?'—':`<span style="color:${C[x>=0?'V':'R']}">${x>0?'+':''}${x.toLocaleString('es-AR',{maximumFractionDigits:1})}%</span>`;
const diarioDe=d=>P.decision?P.decision(o.h+':'+d.t):null;
const bloqueD=()=>{const x=diarioDe(td);if(!x||x.dias<1)return'';const t=`El ${fe(x.f)} decidiste <b>${DEC[x.e].toLowerCase()}</b>. Desde entonces cambió ${pc(x.v)} en dólares${x.sp==null?'':`; el S&P 500, ${pc(x.sp)}`}.${x.raro?' El salto es muy grande: fijate si cambió la proporción del CEDEAR.':''}`;
 return x.toca?`<div class="dt" style="margin-top:14px"><b>📓 Pasaron ${x.toca} meses: revisá tu decisión</b><br>${t}${test(td).n?`<br>Habías anotado: ${esc(test(td).n)}`:''}<br><br><b>¿Con lo que sabés hoy, decidirías lo mismo?</b> Juzgá el motivo, no solo el precio.<div class="ac" style="margin:10px 0 0"><button class="sg" data-te="dv1">Sí, lo mismo</button><button class="sg" data-te="dv0">No, cambió</button></div></div>`:`<details class="m"><summary><span>📓 Desde que decidiste</span><u>${pc(x.v)}</u></summary><small>${t}${x.rv.map(r=>`<br>A los ${r.m} meses: ${r.ok?'decidirías lo mismo':'decidirías otra cosa'}.`).join('')}</small></details>`};
const diario=a=>{const l=a.map(d=>[d,diarioDe(d)]).filter(x=>x[1]).sort((x,y)=>(y[1].toca?1:0)-(x[1].toca?1:0)||(x[1].f<y[1].f?1:-1));if(!l.length)return'';
 const n=l.filter(x=>x[1].toca).length,c=l.filter(x=>x[1].e==='comprar'&&x[1].dias>=182&&x[1].sp!=null&&x[1].v!=null),g=c.filter(x=>x[1].v>x[1].sp).length;
 return`<details class="g ds2" style="--c:${n?C.A:C['?']}"><summary><span>📓 Diario de decisiones${n?` · ${n} para revisar`:''}</span><b>${l.length}</b></summary><div class="tb" style="--n:2"><div class="th"><span></span><button tabindex="-1">Cambió</button><button tabindex="-1">${o.h==='emp'?'S&P 500':''}</button></div>${l.map(([d,x])=>`<button class="fi" data-t="${esc(d.t)}"><span>${x.toca?'🔔 ':''}${esc(d.n)}<small style="display:block;color:var(--soft);font-size:12.5px">${DEC[x.e]} · ${fe(x.f)}</small></span><b style="--c:var(--ink)">${pc(x.v)}</b><b style="--c:var(--ink)">${x.sp==null?'':pc(x.sp)}</b></button>`).join('')}</div><p class="nt">${c.length?`De las que quisiste comprar hace 6 meses o más, <b>${g} de ${c.length}</b> van mejor que el S&P 500. `:''}En dólares, desde el día que decidiste y sin dividendos. A los 6 y 12 meses la app te pide revisarlas.</p></details>`};
/* ---------- Paso 2: conocerla (las preguntas) ---------- */
let td,tr,ti;
// Preguntas a medio contestar: se guardan aparte, solo en este dispositivo, para seguir donde quedaste
const borr=()=>{try{return JSON.parse(localStorage.getItem('borr5'))||{}}catch(e){return{}}},medio=d=>{const r=borr()[o.h+':'+d.t];return Array.isArray(r)&&r.length&&r.length<o.preg.length&&r.every(x=>x===0||x===1||x===2)?r:null};
const anotar=r=>{const b=borr();if(r)b[K()]=r;else if(K()in b)delete b[K()];else return;try{localStorage.setItem('borr5',JSON.stringify(b))}catch(e){}};
const hoyA=()=>new Date(Date.now()-108e5).toISOString().slice(0,10);
// Si pasa a decidir sin contestar, lo que falta vale "No sé": queda a la vista como pendiente
const tv=d=>test(d)||{r:o.preg.map((p,i)=>(medio(d)||[])[i]??1),n:'',ok:0,w:'',e:'',f:hoyA()};
const Q=p=>typeof p.q==='function'?p.q(td):p.q; // una pregunta puede cambiar si ya tenés la inversión
const cab=x=>`<div class="hd"><div><h2 id="dn">${esc(td.n)}</h2><p>${x}</p></div><button class="x" data-te="ficha">Volver</button></div>`;
const pregunta=()=>{const p=o.preg[ti],dt=p.h(td),B=(v,t,c)=>`<button data-te="r${v}" class="${tr[ti]===v?'el':''}" style="--c:${C[c]}">${t}</button>`;
 $('card').innerHTML=cab(`Paso 2 de 3 · Pregunta ${ti+1} de ${o.preg.length}`)+`<div class="pr"><s style="width:${(ti+1)/o.preg.length*100}%"></s></div><h3 class="qq">${Q(p)}</h3>${dt?`<div class="dt">${dt}</div>`:''}<div class="rs">${B(2,'Sí','V')}${B(1,'No sé','A')}${B(0,'No','R')}</div><p class="nt or">${p.o}</p>${ti?'<div class="nx"><button data-te="atras">← Anterior</button></div>':''}`;$('dl').scrollTop=0};
const K=()=>o.h+':'+td.t;
const guardar=c=>{const t={...tv(td),...c};anotar();P.guardarTest(K(),{...t,v:estado(td,t),k:o.k(td),p:2}); // p: versión de las preguntas; v y k: para el aviso de la pantalla principal
 cand();refrescar()};
const junta=l=>l.length<2?l.join(''):l.length<4?l.slice(0,-1).join(', ')+' y '+l.at(-1):l.slice(0,2).join(', ')+` y ${l.length-2} cosas más`;
const cortas=(t,v)=>o.preg.filter((p,i)=>t.r[i]===v).map(p=>p.b);
const bot=(x,n,c='')=>`<button class="sg ${c}" data-te="${x}">${n}</button>`,lis=l=>`<ul class="li">${l.map(z=>`<li>${z}</li>`).join('')}</ul>`;
const ir=()=>['R','A'].includes(estado(td,tv(td)))?paso2():paso3();
const pie=v=>{const s=sig();return`<div class="nx">${B2('otra',v==='R'?'Cambié de idea':'Repetir las preguntas')}${s?B2('sig','Sigue '+esc(s.n)+' →'):''}</div>`};
// Lo que quedó sin resolver y lo que está en contra
const paso2=()=>{const t=tv(td),v=estado(td,t),i=x=>o.preg.map((p,j)=>j).filter(j=>t.r[j]===x),dud=i(1),R=rojas(td),si=o.preg.filter((p,j)=>t.r[j]===2);
 const contra=[...i(0).map(j=>Q(o.preg[j])+' <b>No</b>'),...R.map(x=>/^(Falta|Frenó)/.test(x)?x:x+': la app la ve en rojo')],n=dud.length+(t.ok?0:contra.length);
 let q='';
 if(v==='R')q=`<p class="lt" style="--c:${C.R}">Por qué</p>${lis(contra.length?contra:['La descartaste vos después de mirarla.'])}`;
 else{
  if(dud.length)q+=`<p class="lt" style="--c:${C.A}">Te falta averiguar</p>${dud.map(j=>{const p=o.preg[j];return`<div class="pd"><b>${Q(p)}</b><small>${p.m}</small><div class="ac">${bot('p2'+j,'Sí')}${bot('p0'+j,'No')}</div></div>`}).join('')}<div class="ac">${bot('copiar','📋 Copiar las dudas para preguntarle a Claude','te full')}</div>`;
  if(contra.length&&!t.ok)q+=`<p class="lt" style="--c:${C.R}">En contra</p>${lis(contra)}<div class="ac">${bot('acepto','Lo acepto igual')}${bot('no','La descarto')}</div>`;
  q+=`<div class="ac">${bot('p3',n?'Decidir igual →':'Seguir: decidir →','te go full')}</div>`}
 const T=v==='R'?['✕ Descartada','Queda al final de las listas, en gris, para no volver a perder tiempo.','R']:n?[`🟡 ${n===1?'Queda 1 cosa':'Quedan '+n+' cosas'} por resolver`,'Podés volver cuando quieras: queda guardada.','A']:['🟢 Contestaste todo','Que no falte nada acá no quiere decir que ya esté todo analizado.','V'];
 $('card').innerHTML=cab('Paso 2 de 3 · Conocerla')+`<div class="vr" style="--c:${C[T[2]]}"><b>${T[0]}</b>${T[1]}</div>${v==='R'?bloqueD():''}${q}
 ${t.ok&&contra.length?`<details class="m"><summary><span>Lo que aceptaste</span><u style="--c:${C.A}">${contra.length}</u></summary>${lis([...contra,...(t.w?['<b>Tu motivo:</b> '+esc(t.w)]:[])])}</details>`:''}${si.length?`<details class="m"><summary><span>A favor</span><u style="--c:${C.V}">${si.length}</u></summary>${lis(si.map(p=>p.c))}</details>`:''}${t.n?`<details class="m"><summary><span>Tu nota</span></summary><small>${esc(t.n)}</small></details>`:''}${pie(v)}`;$('dl').scrollTop=0};
/* ---------- Paso 3: decidir ---------- */
const TOPE=10; // % de lo invertido desde el que conviene mirar más. Límite propio
const pesa=d=>P.pesoDe?P.pesoDe(k=>o.es(k,d)):null;
// Por qué conviene mirar más: siempre dice qué lo activó
const motivos=(d,t)=>{const e=o.eleg(d),j=o.ojo(d),f=o.falta(d,1),pe=pesa(d),l=[];
 if(e.c!=='V')l.push(e.t);else if(j.length)l.push('La app ve flojo: '+junta(j)+'.');
 if(f.length)l.push('Falta un dato: '+junta(f)+'.');
 if(cortas(t,1).length)l.push((test(d)?'Contestaste No sé: ':'Te falta contestar: ')+junta(cortas(t,1))+'.');
 if(cortas(t,0).length)l.push('Contestaste No: '+junta(cortas(t,0))+'.');
 if(o.mira&&o.mira(d))l.push(o.mira(d));
 if(pe&&Math.max(pe.p,pe.f||0)>=TOPE)l.push(pe.f>pe.p?`Con lo que planeaste comprar, pesaría ${Math.round(pe.f)}% de lo invertido.`:`Ya pesa ${Math.round(pe.p)}% de lo invertido.`);
 return l};
const paso3=()=>{const t=tv(td),v=estado(td,t);if(v==='R')return paso2();
 const l=motivos(td,t),pe=pesa(td),hecho=o.est&&cuenta(t).falta===0,emp=!!o.est;
 const T={comprar:'Falta ver cuánto y cómo te queda repartida la plata.',tengo:'La seguís en Mis inversiones. Si algo de lo que contestaste cambia, repetí las preguntas.',esperar:'La app te muestra 🎯 cuando llegue al precio que pongas.'}[v];
 const peso=`<details class="m" style="--c:${pe&&pe.p>=TOPE?C.A:'var(--ink)'}"><summary><span>Cuánto te pesa</span><u>${pe?(pe.p>=.5?Math.round(pe.p)+'% hoy':'Hoy no la tenés'):'Falta cargar'}</u></summary><small>${pe?(pe.p>=.5?'Es lo que ocupa en lo que tenés invertido.':`Lo que más pesa en lo tuyo es <b>${esc(pe.n)}</b>: ${Math.round(pe.m)}% de lo invertido.`)+' El simulador te muestra cómo queda si comprás.':'Cargá tus inversiones para verlo.'}</small><div class="ac">${bot('simular','🧪 Simular cuánto comprar','te full')}</div></details>`;
 const mas=emp?bot('estudio',(hecho?'🔎 Tu estudio · ':'🔎 Quiero saber más · ')+resu(t),'full'):bot('copiar3','📋 Quiero saber más: copiar pedido','full');
 $('card').innerHTML=cab('Paso 3 de 3 · Decidir')+(T?`<div class="vr" style="--c:${C[EST[v][1]]}"><b>${EST[v][0]}</b>${T}</div>`:'<div style="height:14px"></div>')+bloqueD()+
 (v==='comprar'?`<div class="ac">${bot('simular','🧪 Simular cuánto comprar','te go full')}</div><p class="nt">Ahí la sumás a tus compras planeadas. Cuando compres de verdad, tocá "Ya la compré".</p>`:v==='esperar'?`<div class="ac">${bot('precio','🎯 Poner a qué precio la querés','te go full')}</div><p class="nt">Ya está en tus seguimientos. Cuantas más dudas te queden, más barata conviene pedirla. Poné un objetivo, y si querés pedí el aviso por Telegram.</p>`:v==='tengo'?`<div class="ac">${bot('precio','📈 Ver su precio','te full')}</div>`:'')+
 o.dec(td,t)+peso+
 `<div class="dt" style="margin-top:14px">${l.length?`<b>${hecho?'⚠ Tené en cuenta':'🔎 Te conviene mirar más'}</b>${lis(l)}`:''}<div class="ac" style="margin:0">${mas}${cortas(t,1).length?bot('p2','Resolver lo que falta','full'):''}</div></div>
 <p class="lt" style="--c:var(--ink)">¿Qué te haría venderla?</p><p class="nt" style="padding:0">Escribilo ahora, con la cabeza fría.</p><input id="no" maxlength="200" aria-label="Qué te haría venderla" placeholder="Ej: si pierde clientes o sube mucho su deuda" value="${esc(t.n||'')}">
 ${v==='tengo'?'':`<div class="ac">${v==='comprar'?'':bot('comprar','🧪 La quiero comprar','full')}${v==='esperar'?'':bot('esperar',emp?'🎯 Espero mejor precio':'🎯 Espero','full')}${bot('no','✕ La descarto','full')}</div>`}${test(td)?pie(v):''}`;
 $('no').onchange=e=>guardar({n:e.target.value.trim()});if(o.tras)o.tras(td);$('dl').scrollTop=0};
const B2=(x,n)=>`<button data-te="${x}">${n}</button>`;
const sig=()=>{const l=o.vis(),i=l.indexOf(td);return i<0?null:[...l.slice(i+1),...l.slice(0,i)].find(d=>!test(d))};
const pedido=todo=>{const t=tv(td),l=x=>o.preg.filter((p,i)=>t.r[i]===x).map(p=>'- '+Q(p)).join('\n'),dudas=!todo&&t.r.includes(1);
 return`${dudas?'Ayudame a resolver mis dudas sobre':'Estudiá a fondo a'} ${o.pide(td)}.\n${l(1)?`\nNo sé:\n${l(1)}\n`:''}${l(0)||rojas(td).length?`\nEn contra:\n${[l(0),...rojas(td).map(x=>'- '+x)].filter(Boolean).join('\n')}\n`:''}${t.ok&&t.w?`\nLo acepté porque: ${t.w}\n`:''}${t.n?`\nMi nota (qué me haría venderla): ${t.n}\n`:''}\n${dudas?'Contestame cada una con un sí o un no, el motivo en una frase y de dónde sale.':o.guia}`};
$('card').addEventListener('click',async ev=>{const b=ev.target.closest('[data-te]');if(!b)return;const x=b.dataset.te;
 if(/^(otra|dv\d|p\d\d)$/.test(x)&&!test(td))return o.open(td.t); // se borró desde otra pestaña o se reemplazaron los datos: vuelve a la ficha
 if(x==='abrir'){td=D.find(d=>d.t===b.dataset.d);test(td)?ir():sigue()}
 else if(x==='p2'||x==='p3'){if(b.dataset.d)td=D.find(d=>d.t===b.dataset.d);x==='p3'?paso3():test(td)?paso2():sigue()}
 else if(x==='pasa'){const l=pasan(D.find(d=>d.t===b.dataset.d));o.setVis(l);o.open(l[0].t)}
 else if(x==='estudio')indice();
 else if(/^e\d$/.test(x)){ei=+x[1];pasoE()}
 else if(x==='eatras'){notaE();ei--;pasoE()}
 else if(/^v\d$/.test(x)){const v=+x[1];if(v!==1&&!$('en').value.trim()){$('en').placeholder='Escribí qué encontraste: en 6 meses vas a querer saber por qué contestaste esto';$('en').focus();return}notaE(v);if(ei<o.est.length-1){ei++;pasoE()}else indice()}
 else if(x==='dv1'||x==='dv0'){P.revisar(K(),x==='dv1');cand();ir();if(x==='dv0')$('card').querySelector('.nx').insertAdjacentHTML('beforebegin','<p class="nt">Entonces repetí las preguntas: puede cambiar lo que conviene hacer.</p>')}
 else if(x==='otra'){const t=test(td);if(t.e==='no'){guardar({e:''});ir()}else x0()}
 else if(x==='sig'){td=sig();sigue()}
 else if(x==='atras'){ti--;pregunta()}
 else if(/^r\d$/.test(x)){tr[ti]=+x[1];if(ti<o.preg.length-1){ti++;if(!test(td))anotar(tr.slice(0,Math.max(ti,Math.min(tr.length,o.preg.length-1))));pregunta()}else{guardar({r:tr,ok:0,w:'',e:'',f:hoyA()});ir()}}
 else if(/^p\d\d$/.test(x)){const r=[...test(td).r];r[+x[2]]=+x[1];guardar({r,...(x[1]==='0'?{ok:0,w:''}:{})});ir()}
 else if(x==='acepto'){b.closest('.ac').outerHTML=`<p class="lt" style="--c:var(--ink)">¿Por qué lo aceptás?</p><input id="mo" maxlength="160" style="width:100%;margin:6px 0 10px" aria-label="Por qué lo aceptás" placeholder="En una frase"><div class="ac"><button class="sg te full" data-te="motivo">Guardar</button></div>`;$('mo').focus()}
 else if(x==='motivo'){const w=$('mo').value.trim();if(!w){$('mo').placeholder='Si no encontrás un motivo, mejor descartala';$('mo').focus();return}guardar({ok:1,w});ir()}
 else if(x==='no'||x==='comprar'||x==='esperar'){if(x==='esperar'&&!P.seguirDesde(o.k(td),o.nom(td))){b.textContent='Ya seguís 40: sacá alguno';return}guardar({e:x});ir()}
 else if(x==='precio'){P.seguirDesde(o.k(td),o.nom(td));$('dl').close();P.verPrecio(o.k(td))}
 else if(x==='simular'){if(!P.simularDesde(o.k(td),o.nom(td),o.ir,o.inf&&o.inf(td)))b.textContent='Primero cargá tus inversiones'}
 else if(x==='ficha')o.open(td.t);
 else if(x==='copiar'||x==='copiar3'||x==='ecop'||x==='ecop1'){if(x==='ecop1')notaE();const s=/^copiar/.test(x)?pedido(x==='copiar3'):pedE(x==='ecop'?o.est:[o.est[ei]]);try{await navigator.clipboard.writeText(s);b.textContent='✓ Copiado: pegalo en el chat con Claude'}catch(e){b.outerHTML=`<textarea readonly style="width:100%;height:150px;background:var(--in);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:10px">${esc(s)}</textarea>`}}});
const verTest=t=>{o.open(t);td=D.find(d=>d.t===t);ir()};
window.verCandidatas=()=>{const el=$('can');if(!el)return;if($('dl').open)$('dl').close();cand();el.open=true;scrollTo(0,0)};
const x0=()=>{tr=[];ti=0;pregunta()},sigue=()=>{tr=[...(medio(td)||[])];ti=tr.length;pregunta()};
const refrescar=()=>document.querySelectorAll('#st [data-ps]').forEach(w=>w.innerHTML=adentro(w.dataset.ps));
// La ficha: tres renglones y un botón. Los números van dentro del primero
const pasan=d=>orden(D.filter(x=>x!==d&&o.pasa(x)&&!test(x)),o.mejor);
const ren=(n,c,s,t,oj)=>`<i style="--c:${C[c]}">${s||n}</i><span style="--c:${C[c]}"><b>${n}. ${['Elegir','Conocerla','Decidir'][n-1]}</b><small>${t}</small>${(oj||[]).map(x=>`<small class="oj">⚠ ${x}</small>`).join('')}</span>`;
const tres=(d,nums)=>{const e=o.eleg(d),pasa=e.c==='V',j=o.ojo(d),f=o.falta(d,P&&P.guardarTest&&test(d)),S={V:'✓',A:'!',R:'✕'};
 const uno=a=>`<details${a?' open':''}><summary class="ps">${ren(1,e.c,S[e.c],esc(e.t),pasa?[j.length&&'Ojo: '+junta(j),f.length&&'Falta saber: '+junta(f)].filter(Boolean):[])}</summary>${nums}</details>`;
 if(!P||!P.guardarTest)return uno(1);
 const t=test(d),v=t&&estado(d,t),m=medio(d),D0=esc(d.t),no=t?cortas(t,0):[],ns=t?cortas(t,1):[],N=o.preg.length,B=(x,n,c)=>`<button class="sg te full ${c||''}" data-te="${x}" data-d="${D0}">${n}</button>`;
 const corta=!t&&!m&&e.c==='R',dos=corta?['?','–','No hace falta']:!t?m?['A','',`Te ${N-m.length===1?'falta 1':'faltan '+(N-m.length)} de ${N} preguntas`]:['?','',`${N} preguntas cortas`]:v==='R'&&t.e!=='no'?['R','✕','No convence']:v==='A'&&!ns.length&&!no.length?['A','!','Falta ver si aceptás lo que está en rojo']:ns.length||(no.length&&!t.ok)?['A','!','Quedó algo sin resolver']:['V','✓','Contestaste todo'];
 const des=corta||(v==='R'&&t.e!=='no')?['?','–','No hace falta']:!t||v==='A'||v==='V'?['?','',o.p3]:[EST[v][1],v==='R'?'✕':'✓',esc(EST[v][0])];
 const q=!t&&!pasa&&e.c==='R'?pasan(d):[];
 const b=!t?m?B('abrir',`Seguir donde quedé · ${m.length+1} de ${N}`,'go'):e.c==='R'?(q.length?B('pasa','Ver una que sí pasó','go'):'')+B('abrir','Seguir igual con esta'):B('abrir',pasa?`Seguir: ${N} preguntas`:`Seguir igual: ${N} preguntas`,'go'):v==='R'?B('p2','Ver por qué la descartaste'):v==='A'?B('p2','Seguir: resolver lo que falta','go'):v==='V'?B('p3','Seguir: decidir','go'):B('p3','Ver tu decisión','go');
 return uno()+`<button class="ps" data-te="p2" data-d="${D0}">${ren(2,...dos,[ns.length&&'Falta saber: '+junta(ns),no.length&&'Contestaste No: '+junta(no)+(t.ok?' (lo aceptaste)':'')].filter(Boolean))}›</button><button class="ps" data-te="p3" data-d="${D0}">${ren(3,...des)}›</button><div class="ac p3">${b}</div>`};
if(P&&P.guardarTest){$('st').insertAdjacentHTML('beforebegin','<details class="step" id="can"></details>');cand();$('can').addEventListener('click',ev=>{clic(ev);const b=ev.target.closest('[data-t]');if(b)verTest(b.dataset.t)})}
$('st').addEventListener('click',clic,true);
if($('can'))new IntersectionObserver(e=>e[0].isIntersecting&&cand()).observe($('can')); // al volver de cargar una compra, se pone al día
return{paso,tres,cand};
}
