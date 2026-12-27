// Lo que comparten empresas.html y obligaciones.html: tabla por escalón, test y candidatas.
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
// Un No en una pregunta clave, o tres No, la descarta. Si no queda nada pendiente, está lista para decidir
const estado=(d,t)=>t.e==='no'||t.r.filter(x=>x===0).length>2||o.preg.some((p,i)=>p.k&&t.r[i]===0)?'R':faltan(d,t)?'A':t.e==='comprar'&&t.f&&P.compreDesde(k=>o.es(k,d),t.f)?'tengo':t.e||'V';
const baja=d=>{const t=test(d);return!!t&&estado(d,t)==='R'};
const marca=d=>{const t=test(d);if(!t)return'';const v=estado(d,t);return`<em style="color:${C[EST[v][1]]}" title="${EST[v][0]}">${({V:'✓',A:'●',comprar:'✓',tengo:'✓',esperar:'◷',R:'✕'})[v]}</em>`};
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
 el.innerHTML=`<summary class="top"><div><h2>🧭 Mis candidatas</h2><span>${vivas?[g.V.length&&g.V.length+' para decidir',g.A.length&&g.A.length+' con algo pendiente',g.comprar.length&&g.comprar.length+' para comprar',g.esperar.length&&g.esperar.length+' esperando precio',g.tengo.length&&g.tengo.length+' ya comprada'+(g.tengo.length>1?'s':'')].filter(Boolean).join(' · '):'Abrí una empresa y tocá Hacer el test'}</span></div><b>${vivas||''}</b></summary><div data-ps="can">${a.length?K.filter(v=>v!=='R'&&g[v].length).map(v=>h(v)+tabla(g[v],o.comp,e)).join('')+(vivas?`<p class="nt"><b>${o.cols[e.c].t}:</b> ${o.cols[e.c].d}</p>`:'')+(g.R.length?`<details class="g ds" style="--c:${C.R}"><summary><span>Descartadas</span><b>${g.R.length}</b></summary>${tabla(g.R,o.comp,e)}</details>`:'')+diario(a):`<p class="nt">El test son ${o.preg.length} preguntas cortas. Al final la app te ayuda a resolver lo que no sabías y a decidir: comprar, esperar mejor precio o descartarla.</p>`}</div>`;el.open=ab;if(vb&&el.querySelector('.ds'))el.querySelector('.ds').open=true;if(vd&&el.querySelector('.ds2'))el.querySelector('.ds2').open=true};
const clic=ev=>{const w=ev.target.closest('[data-ps]');if(!w)return;const s=w.dataset.ps,e=est[s],b=ev.target.closest('button');if(!b||!e)return;
 if(b.dataset.t){o.setVis(e.vis);return} // la ficha la abre la página; Anterior y Siguiente siguen este orden
 if(b.dataset.or){e.rev=e.c===b.dataset.or?!e.rev:false;e.c=b.dataset.or}
 else if(b.dataset.so){e.f.has(b.dataset.so)?e.f.delete(b.dataset.so):e.f.add(b.dataset.so)}
 else if('ve'in b.dataset)e.todas=true;else return;
 s==='can'?cand():w.innerHTML=adentro(s)};
/* ---------- Estudio a fondo: después del test, solo donde la página lo define (acciones) ---------- */
let ei;
const ES={2:['✓','V'],1:['?','A'],0:['✕','R']},vacio=()=>({r:o.est.map(()=>null),n:o.est.map(()=>''),f:''}),estu=t=>t.i&&t.i.r.length===o.est.length?t.i:vacio();
const cuenta=t=>{const r=estu(t).r,c=x=>r.filter(y=>y===x).length;return{si:c(2),ns:c(1),no:c(0),falta:c(null),n:r.length}};
const resu=t=>{const c=cuenta(t);return c.falta===c.n?'Sin empezar':[c.si&&c.si+' a favor',c.no&&c.no+' en contra',c.ns&&c.ns+' sin saber',c.falta&&(c.falta>1?'faltan ':'falta ')+c.falta].filter(Boolean).join(' · ')};
// q: qué formulario presenta la que no usa el 10-K (20-F, 40-F de Canadá) o 'no' si no presenta en EE.UU.
const sec=d=>d.q==='no'?`https://es.tradingview.com/symbols/${encodeURIComponent(d.e)}/financials-overview/`:`https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(d.t.replace('.','-'))}&type=${d.q||'10-K'}`;
const afuera=d=>({'40-F':'Es de Canadá: su balance se llama 40-F y las partes tienen otros números. Guiate por los títulos.',no:'No presenta en EE.UU.: buscá "annual report" en la página de la empresa, en relación con inversores. Las partes tienen otros números: guiate por los títulos.'})[d.q]||'';
const indice=()=>{const t=test(td),E=estu(t),c=cuenta(t),claves=o.est.filter((p,i)=>p.k&&E.r[i]===0);
 const fin=c.falta?'':claves.length?['R','No convence: '+claves.map(p=>p.t.toLowerCase()).join(' y ')+' en contra. Con eso solo ya conviene esperar o descartarla.']:c.no>2?['R',`Hay ${c.no} cosas en contra. Pensalo dos veces.`]:c.ns?['A','Terminaste, pero queda algo sin saber. Averigualo antes de poner plata.']:c.no?['A','Terminaste. Mirá si lo que quedó en contra lo compensa el precio.']:['V','Terminaste y no quedó nada en contra. Falta decidir cuánto y a qué precio.'];
 $('card').innerHTML=cab('Investigarla a fondo').replace('data-te="ficha"','data-te="abrir" data-d="'+esc(td.t)+'"')+(fin?`<div class="vr" style="--c:${C[fin[0]]}"><b style="font-size:18px">${resu(t)}</b>${fin[1]}</div>`:`<p class="nt">${c.falta===c.n?`Son ${c.n} pasos. Leé, contestá y anotá qué encontraste. No hace falta hacerlo de una vez: queda guardado.`:resu(t)+'.'}</p>`)+
 o.est.map((p,i)=>{const e=ES[E.r[i]];return`<button class="ep" data-te="e${i}" style="--c:${e?C[e[1]]:C['?']}"><i>${e?e[0]:i+1}</i><span>${p.t}${E.n[i]?`<small>${esc(E.n[i])}</small>`:''}</span>›</button>`}).join('')+
 `<div class="lk" style="margin-top:12px"><a href="${sec(td)}" target="_blank" rel="noopener">📄 ${td.q==='no'?'Sus cuentas en TradingView':`Balance oficial (${td.q||'10-K'})`} ↗<small style="display:block;color:var(--soft);font-size:13.5px">${afuera(td)||'Abrí el último y tocá Traducir en el navegador.'}</small></a></div><div class="ac"><button class="sg te full" data-te="ecop">📋 Copiar todo para estudiarla con Claude</button></div><p class="nt">Los pasos salen de Buffett, Graham y estudios. Ayudan a no saltearse nada, pero no aseguran que gane.</p>`;$('dl').scrollTop=0};
const pasoE=()=>{const p=o.est[ei],E=estu(test(td)),dt=p.h(td),B=(v,t,c)=>`<button data-te="v${v}" class="${E.r[ei]===v?'el':''}" style="--c:${C[c]}">${t}</button>`;
 $('card').innerHTML=cab(`Paso ${ei+1} de ${o.est.length} · ${p.t}`).replace('data-te="ficha"','data-te="estudio"')+`<div class="pr"><s style="width:${(ei+1)/o.est.length*100}%"></s></div><h3 class="qq">${p.q}</h3>${dt?`<div class="dt">${dt}</div>`:''}<div class="do"><p style="--c:var(--ink)"><b>Dónde mirar:</b> ${td.q&&p.wa?p.wa.replace('Balance oficial (20-F)',td.q==='no'?'Balance anual':`Balance oficial (${td.q})`).replace('20-F',td.q==='no'?'Balance anual':td.q)+(afuera(td)?' '+afuera(td):''):p.w}</p><p style="--c:${C.V}"><b>Buena señal:</b> ${p.b}</p><p style="--c:${C.R}"><b>Mala señal:</b> ${p.m}</p></div>${p.no&&td.g==='sector'?'<p class="nt">⚠ En bancos y seguros este paso no se mide así: contestá No sé y buscá su capital regulatorio.</p>':''}
 <textarea id="en" maxlength="240" aria-label="Qué encontraste" placeholder="Qué encontraste, con el número">${esc(E.n[ei])}</textarea><div class="rs">${B(2,'Sí','V')}${B(1,'No sé','A')}${B(0,'No','R')}</div>
 <div class="ac" style="margin-top:14px"><a class="sg" style="display:grid;place-items:center;text-decoration:none" href="${sec(td)}" target="_blank" rel="noopener">📄 ${td.q==='no'?'Cuentas':'Balance'} ↗</a><button class="sg te" data-te="ecop1">📋 Preguntarle a Claude</button></div><p class="nt or">${p.o}</p>${ei?'<div class="nx"><button data-te="eatras">← Anterior</button></div>':''}`;
 $('en').onchange=()=>notaE();$('dl').scrollTop=0};
const notaE=r=>{const E=estu(test(td)),R=[...E.r],n=[...E.n];n[ei]=$('en').value.trim().slice(0,240);if(r!=null)R[ei]=r;guardar({i:{r:R,n,f:new Date(Date.now()-108e5).toISOString().slice(0,10)}})};
const pedE=l=>`Ayudame a estudiar a ${o.pide(td)}. Usá su último balance anual (${td.q==='no'?'el de su página, no presenta en EE.UU.':td.q||'10-K'}) y los oficiales anteriores. Decime de qué parte sale cada dato, separá hechos de opiniones y avisame si algo no lo encontrás.\n\nQuiero saber:\n${l.map((p,i)=>`${i+1}. ${p.t}: ${p.a}.`).join('\n')}\n\nExplicámelo simple y corto. No me digas si comprarla.`;
/* ---------- Diario: qué pasó desde cada decisión. Los precios los guarda y los compara index.html ---------- */
const DEC={comprar:'Comprar',esperar:'Esperar',no:'Descartar'},fe=f=>f.split('-').reverse().map(Number).join('/'),pc=x=>x==null?'—':`<span style="color:${C[x>=0?'V':'R']}">${x>0?'+':''}${x.toLocaleString('es-AR',{maximumFractionDigits:1})}%</span>`;
const diarioDe=d=>P.decision?P.decision(o.h+':'+d.t):null;
const bloqueD=()=>{const x=diarioDe(td);if(!x||x.dias<1)return'';const t=`El ${fe(x.f)} decidiste <b>${DEC[x.e].toLowerCase()}</b>. Desde entonces cambió ${pc(x.v)} en dólares${x.sp==null?'':`; el S&P 500, ${pc(x.sp)}`}.${x.raro?' El salto es muy grande: fijate si cambió la proporción del CEDEAR.':''}`;
 return x.toca?`<div class="dt" style="margin-top:14px"><b>📓 Pasaron ${x.toca} meses: revisá tu decisión</b><br>${t}${test(td).n?`<br>Habías anotado: ${esc(test(td).n)}`:''}<br><br><b>¿Con lo que sabés hoy, decidirías lo mismo?</b> Juzgá el motivo, no solo el precio.<div class="ac" style="margin:10px 0 0"><button class="sg" data-te="dv1">Sí, lo mismo</button><button class="sg" data-te="dv0">No, cambió</button></div></div>`:`<details class="m"><summary><span>📓 Desde que decidiste</span><u>${pc(x.v)}</u></summary><small>${t}${x.rv.map(r=>`<br>A los ${r.m} meses: ${r.ok?'decidirías lo mismo':'decidirías otra cosa'}.`).join('')}</small></details>`};
const diario=a=>{const l=a.map(d=>[d,diarioDe(d)]).filter(x=>x[1]).sort((x,y)=>(y[1].toca?1:0)-(x[1].toca?1:0)||(x[1].f<y[1].f?1:-1));if(!l.length)return'';
 const n=l.filter(x=>x[1].toca).length,c=l.filter(x=>x[1].e==='comprar'&&x[1].dias>=182&&x[1].sp!=null&&x[1].v!=null),g=c.filter(x=>x[1].v>x[1].sp).length;
 return`<details class="g ds2" style="--c:${n?C.A:C['?']}"><summary><span>📓 Diario de decisiones${n?` · ${n} para revisar`:''}</span><b>${l.length}</b></summary><div class="tb" style="--n:2"><div class="th"><span></span><button tabindex="-1">Cambió</button><button tabindex="-1">${o.h==='emp'?'S&P 500':''}</button></div>${l.map(([d,x])=>`<button class="fi" data-t="${esc(d.t)}"><span>${x.toca?'🔔 ':''}${esc(d.n)}<small style="display:block;color:var(--soft);font-size:12.5px">${DEC[x.e]} · ${fe(x.f)}</small></span><b style="--c:var(--ink)">${pc(x.v)}</b><b style="--c:var(--ink)">${x.sp==null?'':pc(x.sp)}</b></button>`).join('')}</div><p class="nt">${c.length?`De las que quisiste comprar hace 6 meses o más, <b>${g} de ${c.length}</b> van mejor que el S&P 500. `:''}En dólares, desde el día que decidiste y sin dividendos. A los 6 y 12 meses la app te pide revisarlas.</p></details>`};
/* ---------- Test ---------- */
let td,tr,ti;
const Q=p=>typeof p.q==='function'?p.q(td):p.q; // una pregunta puede cambiar si ya tenés la inversión
const cab=x=>`<div class="hd"><div><h2 id="dn">${esc(td.n)}</h2><p>${x}</p></div><button class="x" data-te="ficha">Volver</button></div>`;
const pregunta=()=>{const p=o.preg[ti],dt=p.h(td),B=(v,t,c)=>`<button data-te="r${v}" class="${tr[ti]===v?'el':''}" style="--c:${C[c]}">${t}</button>`;
 const au=o.auto(td),ok=au.filter(x=>x[1]==='V').length;
 $('card').innerHTML=cab(`Pregunta ${ti+1} de ${o.preg.length}`)+`<div class="pr"><s style="width:${(ti+1)/o.preg.length*100}%"></s></div>${ti===0&&au.length?`<p class="nt" style="padding-top:0">La app ya miró ${au.length} cosas y ${ok===au.length?'están todas bien':`${ok} ${ok===1?'está':'están'} bien`}: ${au.map(x=>`<span style="color:${C[x[1]]};white-space:nowrap">${x[0]}</span>`).join(' · ')}. Ahora va lo que solo podés contestar vos.</p>`:''}<h3 class="qq">${Q(p)}</h3>${dt?`<div class="dt">${dt}</div>`:''}<div class="rs">${B(2,'Sí','V')}${B(1,'No sé','A')}${B(0,'No','R')}</div><p class="nt or">${p.o}</p>${ti?'<div class="nx"><button data-te="atras">← Anterior</button></div>':''}`;$('dl').scrollTop=0};
const K=()=>o.h+':'+td.t;
const guardar=c=>{const t={...test(td),...c};P.guardarTest(K(),{...t,v:estado(td,t),k:o.k(td),p:2}); // p: versión de las preguntas; v y k: para el aviso de la pantalla principal
 cand();refrescar()};
const resultado=()=>{const t=test(td);if(!t)return;const v=estado(td,t),R=rojas(td),nos=o.preg.map((p,i)=>i).filter(i=>t.r[i]===0),dud=o.preg.map((p,i)=>i).filter(i=>t.r[i]===1),si=o.preg.filter((p,i)=>t.r[i]===2);
 const contra=[...nos.map(i=>Q(o.preg[i])+' <b>No</b>'),...R.map(x=>/^(Falta|Frenó)/.test(x)?x:x+': la app la ve en rojo')],B=(x,n,c='')=>`<button class="sg ${c}" data-te="${x}">${n}</button>`,li=l=>`<ul class="li">${l.map(z=>`<li>${z}</li>`).join('')}</ul>`;
 const vender=t=>`<input id="no" maxlength="200" aria-label="Qué te haría venderla" placeholder="Ej: si pierde clientes o sube mucho su deuda" value="${esc(t.n||'')}">`,arriba=['V','comprar','tengo'].includes(v);
 const pe=P.pesoDe&&P.pesoDe(k=>o.es(k,td)),peso=pe?`<p class="nt">⚖️ ${pe.p>=.5?`Hoy es el <b>${Math.round(pe.p)}%</b> de lo que tenés invertido.`:`Hoy no la tenés. Lo que más pesa en lo tuyo es <b>${esc(pe.n)}</b>: ${Math.round(pe.m)}% de lo invertido.`}</p>`:'';
 let q='';
 if(v==='A'){
  if(dud.length)q+=`<p class="lt" style="--c:${C.A}">Te falta averiguar</p>${dud.map(i=>{const p=o.preg[i];return`<div class="pd"><b>${Q(p)}</b><small>${p.m}</small><div class="ac">${B('p2'+i,'Sí')}${B('p0'+i,'No')}</div></div>`}).join('')}<div class="ac">${B('copiar','📋 Copiar las dudas para preguntarle a Claude','te full')}</div>`;
  if(contra.length&&!t.ok)q+=`<p class="lt" style="--c:${C.R}">En contra</p>${li(contra)}<div class="ac">${B('acepto','Lo acepto igual')}${B('no','La descarto')}</div>`}
 else if(v==='R')q=`<p class="lt" style="--c:${C.R}">Por qué</p>${li(contra.length?contra:['La descartaste vos después de mirarla.'])}`;
 else if(v==='tengo')q=`<div class="ac">${B('precio','📈 Ver su precio','te full')}</div>${peso}`;
 else{q=v==='V'?`<p class="lt" style="--c:var(--ink)">1. Estudiala a fondo</p>${o.est?`<p class="nt">${o.est.length} pasos para leer sus balances como un inversor. ${resu(t)}.</p><div class="ac">${B('estudio','🔎 Investigarla a fondo','te full')}</div>`:`<p class="nt">Copiá el pedido y pegalo en el chat con Claude: ya lleva lo que contestaste.</p><div class="ac">${B('copiar','📋 Copiar el pedido','te full')}</div>`}<p class="lt" style="--c:var(--ink)">2. ¿Qué te haría venderla?</p><p class="nt">Escribilo ahora, con la cabeza fría. Después cuesta más.</p>${vender(t)}<p class="lt" style="--c:var(--ink)">3. Decidí</p>${peso}`:'';
  q+=v==='comprar'?`<div class="ac">${B('simular','🧪 Simular cuánto comprar','te full')}</div>${peso}<p class="nt">Ahí la sumás a tus compras planeadas. Cuando compres de verdad, tocá "Ya la compré".</p>`:v==='esperar'?`<div class="ac">${B('precio','🎯 Poner a qué precio la querés','te full')}</div><p class="nt">Ya está en tus seguimientos. Cuantas más dudas te queden, más barata conviene pedirla. Poné un objetivo, y si querés pedí el aviso por Telegram.</p>`:'';
  q+=`<div class="ac">${v==='comprar'?'':B('comprar','🧪 La quiero comprar','full')}${v==='esperar'?'':B('esperar','🎯 Espero mejor precio','full')}${B('no','✕ La descarto','full')}</div>`}
 if(v==='comprar'||v==='tengo')q+=`<p class="lt" style="--c:var(--ink)">¿Qué te haría venderla?</p>${vender(t)}`;
 const T=({V:'No quedó nada pendiente. Faltan tres pasos cortos.',A:`${faltan(td,t)===1?'Queda 1 cosa':'Quedan '+faltan(td,t)+' cosas'} por resolver. Podés volver cuando quieras: queda guardada.`,comprar:'Falta ver cuánto y cómo te queda repartida la plata.',tengo:'La seguís en Mis inversiones. Si algo de lo que contestaste cambia, repetí el test.',esperar:'La app te muestra 🎯 cuando llegue al precio que pongas.',R:'Queda al final de las listas, en gris, para no volver a perder tiempo.'})[v];
 const au=o.auto(td),cn=c=>au.filter(x=>x[1]===c).length,num=au.length?`<details class="m"><summary><span>Los números</span><u style="--c:${cn('R')?C.R:cn('A')?C.A:C.V}">${cn('V')} de ${au.length} bien</u></summary><small>${au.map(x=>`<span style="color:${C[x[1]]}">●</span> ${x[0]}`).join('<br>')}<br><br>Los mide la app con los balances. El detalle está en la ficha.</small></details>`:'';
 const prox=sig(),inv=o.est&&v!=='V'&&v!=='R'?`<div class="ac">${B('estudio','🔎 Investigarla a fondo · '+resu(t),'full')}</div>`:'';
 $('card').innerHTML=cab(t.f?'Test del '+t.f.split('-').reverse().map(Number).join('/'):'Resultado del test')+`<div class="vr" style="--c:${C[EST[v][1]]}"><b>${EST[v][0]}</b>${T}</div>${bloqueD()}${q}${inv}
 ${t.ok&&contra.length?`<details class="m"><summary><span>Lo que aceptaste</span><u style="--c:${C.A}">${contra.length}</u></summary>${li([...contra,...(t.w?['<b>Tu motivo:</b> '+esc(t.w)]:[])])}</details>`:''}${num}${si.length?`<details class="m"><summary><span>A favor</span><u style="--c:${C.V}">${si.length}</u></summary>${li(si.map(p=>p.c))}</details>`:''}${arriba?'':`<details class="m" ${t.n?'open':''}><summary><span>Mi nota</span></summary><input id="no" maxlength="200" aria-label="Mi nota" placeholder="Ej: si sube mucho su deuda, la vendo" value="${esc(t.n||'')}"></details>`}
 <div class="nx">${B2('otra',v==='R'?'Cambié de idea':'Repetir el test')}${prox?B2('sig','Test a '+esc(prox.n)+' →'):''}</div>`;
 $('no').onchange=e=>guardar({n:e.target.value.trim()});$('dl').scrollTop=0};
const B2=(x,n)=>`<button data-te="${x}">${n}</button>`;
const sig=()=>{const l=o.vis(),i=l.indexOf(td);return i<0?null:[...l.slice(i+1),...l.slice(0,i)].find(d=>!test(d))};
const pedido=()=>{const t=test(td),l=x=>o.preg.filter((p,i)=>t.r[i]===x).map(p=>'- '+Q(p)).join('\n'),dudas=estado(td,t)==='A';
 return`${dudas?'Ayudame a resolver mis dudas sobre':'Estudiá a fondo a'} ${o.pide(td)}.\n${l(1)?`\nNo sé:\n${l(1)}\n`:''}${l(0)||rojas(td).length?`\nEn contra:\n${[l(0),...rojas(td).map(x=>'- '+x)].filter(Boolean).join('\n')}\n`:''}${t.ok&&t.w?`\nLo acepté porque: ${t.w}\n`:''}${t.n?`\nMi nota (qué me haría venderla): ${t.n}\n`:''}\n${dudas?'Contestame cada una con un sí o un no, el motivo en una frase y de dónde sale.':o.guia}`};
$('card').addEventListener('click',async ev=>{const b=ev.target.closest('[data-te]');if(!b)return;const x=b.dataset.te;
 if(x==='abrir'){td=D.find(d=>d.t===b.dataset.d);if(test(td))return resultado();x0()}
 else if(x==='estudio')indice();
 else if(/^e\d$/.test(x)){ei=+x[1];pasoE()}
 else if(x==='eatras'){notaE();ei--;pasoE()}
 else if(/^v\d$/.test(x)){const v=+x[1];if(v!==1&&!$('en').value.trim()){$('en').placeholder='Escribí qué encontraste: en 6 meses vas a querer saber por qué contestaste esto';$('en').focus();return}notaE(v);if(ei<o.est.length-1){ei++;pasoE()}else indice()}
 else if(x==='dv1'||x==='dv0'){P.revisar(K(),x==='dv1');cand();resultado();if(x==='dv0')$('card').querySelector('.nx').insertAdjacentHTML('beforebegin','<p class="nt">Entonces repetí el test: puede cambiar lo que conviene hacer.</p>')}
 else if(x==='otra'){const t=test(td);if(t.e==='no'){guardar({e:''});resultado()}else x0()}
 else if(x==='sig'){td=sig();x0()}
 else if(x==='atras'){ti--;pregunta()}
 else if(/^r\d$/.test(x)){tr[ti]=+x[1];if(ti<o.preg.length-1){ti++;pregunta()}else{guardar({r:tr,ok:0,w:'',e:'',f:new Date(Date.now()-108e5).toISOString().slice(0,10)});resultado()}}
 else if(/^p\d\d$/.test(x)){const r=[...test(td).r];r[+x[2]]=+x[1];guardar({r,...(x[1]==='0'?{ok:0,w:''}:{})});resultado()}
 else if(x==='acepto'){b.closest('.ac').outerHTML=`<p class="lt" style="--c:var(--ink)">¿Por qué lo aceptás?</p><input id="mo" maxlength="160" style="width:100%;margin:6px 0 10px" aria-label="Por qué lo aceptás" placeholder="En una frase"><div class="ac"><button class="sg te full" data-te="motivo">Guardar</button></div>`;$('mo').focus()}
 else if(x==='motivo'){const w=$('mo').value.trim();if(!w){$('mo').placeholder='Si no encontrás un motivo, mejor descartala';$('mo').focus();return}guardar({ok:1,w});resultado()}
 else if(x==='no'||x==='comprar'||x==='esperar'){if(x==='esperar'&&!P.seguirDesde(o.k(td),o.nom(td))){b.textContent='Ya seguís 40: sacá alguno';return}guardar({e:x});resultado()}
 else if(x==='precio'){P.seguirDesde(o.k(td),o.nom(td));$('dl').close();P.verPrecio(o.k(td))}
 else if(x==='simular'){if(!P.simularDesde(o.k(td),o.nom(td),o.ir,o.inf&&o.inf(td)))b.textContent='Primero cargá tus inversiones'}
 else if(x==='ficha')o.open(td.t);
 else if(x==='copiar'||x==='ecop'||x==='ecop1'){if(x==='ecop1')notaE();const s=x==='copiar'?pedido():pedE(x==='ecop'?o.est:[o.est[ei]]);try{await navigator.clipboard.writeText(s);b.textContent='✓ Copiado: pegalo en el chat con Claude'}catch(e){b.outerHTML=`<textarea readonly style="width:100%;height:150px;background:var(--in);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:10px">${esc(s)}</textarea>`}}});
const verTest=t=>{o.open(t);td=D.find(d=>d.t===t);resultado()};
window.verCandidatas=()=>{const el=$('can');if(!el)return;if($('dl').open)$('dl').close();cand();el.open=true;scrollTo(0,0)};
const x0=()=>{tr=[];ti=0;pregunta()};
const refrescar=()=>document.querySelectorAll('#st [data-ps]').forEach(w=>w.innerHTML=adentro(w.dataset.ps));
const boton=d=>{if(!P||!P.guardarTest)return'';const t=test(d),v=t&&estado(d,t);return`<button class="sg te" data-te="abrir" data-d="${esc(d.t)}"${v?` style="color:${C[EST[v][1]]}"`:''}>${v?EST[v][0]:'🧭 Hacer el test'}</button>`};
if(P&&P.guardarTest){$('st').insertAdjacentHTML('beforebegin','<details class="step" id="can"></details>');cand();$('can').addEventListener('click',ev=>{clic(ev);const b=ev.target.closest('[data-t]');if(b)verTest(b.dataset.t)})}
$('st').addEventListener('click',clic,true);
if($('can'))new IntersectionObserver(e=>e[0].isIntersecting&&cand()).observe($('can')); // al volver de cargar una compra, se pone al día
return{paso,boton,cand};
}
