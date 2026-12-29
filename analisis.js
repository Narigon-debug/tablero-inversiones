// Lo que comparten empresas.html y obligaciones.html: tabla por escalón, los tres pasos (los números, conocerla, decidir) y Siguiendo.
// Está una sola vez para que las dos partes se vean y se usen igual. Cada página pasa sus columnas y sus preguntas.
function Analisis(o){
const {D,$,esc,C,P}=o,VAR='?AVR';
document.head.insertAdjacentHTML('beforeend',`<style>
.sol{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:10px 0;border-top:1px solid var(--line);color:var(--soft);font-size:13.5px}
.sol button{min-height:36px;border:1px solid var(--line);border-radius:18px;background:var(--in);padding:0 12px;cursor:pointer;color:var(--ink);font-size:14px}
.sol button[aria-pressed=true]{border-color:var(--v);color:var(--v)}
.tb{display:grid;margin:0 -6px}
.tb .th,.tb .fi{display:grid;grid-template-columns:minmax(0,1fr) repeat(var(--n),minmax(60px,19%));align-items:center;text-align:right}
.tb .th button{border:0;background:none;color:var(--soft);font-size:13px;min-height:38px;padding:0 4px;text-align:right;cursor:pointer;white-space:nowrap}
.tb .th button.on{color:var(--ac);font-weight:600}
.tb .fr{display:flex;border-top:1px solid var(--line)}.tb .fr .fi{flex:1;min-width:0;border:0}.tb.ce .th{margin-left:34px}.tb.ce .fi>:first-child{padding-left:2px}
.es{flex:none;width:34px;min-height:44px;border:0;background:none;padding:0;cursor:pointer;font-size:18px;line-height:1;color:var(--c,var(--soft));font-weight:700}.es[aria-pressed=true]{color:var(--a)}.hd .es{font-size:21px;vertical-align:-3px}
.tb .fi{border:0;border-top:1px solid var(--line);background:none;min-height:44px;padding:0;cursor:pointer;width:100%}
.tb .fi:hover{background:var(--in)}
.tb .fi>*{padding:0 6px;font-size:14.5px;white-space:nowrap}
.tb .fi>:first-child{text-align:left;overflow:hidden;text-overflow:ellipsis;font-size:15px}
.tb .fi b{font-weight:500;color:var(--c)}.tb .fi b.on{align-self:stretch;display:grid;align-items:center;background:rgba(240,176,74,.07);font-weight:700}
.tb .fi .sb{grid-column:1/-1;display:block;font-size:12.5px;line-height:1.3;color:var(--c);white-space:normal;text-align:left;margin-top:-5px;padding-bottom:8px}.tb.ce .fi .sb{padding-left:2px}
.tb .fi.no{opacity:.45}.tb em{font-style:normal;font-weight:700;margin-left:6px}
.nt{color:var(--soft);font-size:13.5px;margin:0;padding:8px 0 12px}
.ver{width:100%;min-height:42px;border:0;border-top:1px solid var(--line);background:none;color:var(--ac);cursor:pointer}
#can,#mir{margin:0 0 8px}#card{overflow-wrap:anywhere}#can h3{font-size:14px;margin:10px 0 0;color:var(--c)}
.ac .sg.te{border-color:rgba(240,176,74,.4);color:var(--ac)}
.pi{display:flex;align-items:center;margin:14px 0 20px}.pi i{flex:none;display:grid;place-items:center;width:16px;height:16px;border-radius:50%;border:2px solid var(--line);box-sizing:border-box;font:700 9px/1 system-ui;color:var(--bg,#0b0f14)}.pi i.g{width:26px;height:26px;font-size:13px}
.pi i.ya{border-color:var(--c);background:var(--c)}.pi i.on{border-color:var(--ac);box-shadow:0 0 0 3px rgba(240,176,74,.25)}.pi i.on.ya{animation:pop .35s;border-color:var(--c);box-shadow:none}.pi u{flex:1;min-width:2px;max-width:22px;height:2px;background:var(--line)}
.pi s{text-decoration:none;font-size:15px;margin-left:2px;filter:grayscale(1);opacity:.45}.pi s.ya{filter:none;opacity:1}.pi em{font-style:normal;margin-left:auto;padding-left:8px;white-space:nowrap;font-size:15px}.pi em b{display:inline-block;font-weight:400}.pi em .no{filter:grayscale(1);opacity:.25}.pi em .sale{animation:sale .7s}
@keyframes pop{0%{transform:scale(.4)}60%{transform:scale(1.35)}}@keyframes sale{0%{filter:none;opacity:1;transform:none}35%{filter:none;opacity:1;transform:scale(1.7)}}@media(prefers-reduced-motion:reduce){.pi *{animation:none!important}}
.rs small{font-size:15px;font-weight:400;margin-left:8px;letter-spacing:1px}.m.an{border:0;margin:-8px 0 8px;color:var(--soft)}.m.an[open]{margin-bottom:2px}.rs button:disabled{opacity:.6}
.qq{font-size:21px;line-height:1.3;margin:0 0 12px;font-weight:650}
.dt{background:var(--in);border-radius:12px;padding:11px 13px;margin:0 0 18px;color:var(--soft);font-size:14.5px}.dt b{color:var(--ink)}
.rs{display:grid;gap:8px}.rs button{min-height:54px;border:1px solid var(--line);border-radius:12px;background:var(--in);cursor:pointer;font-size:16.5px;font-weight:600;color:var(--c)}
.rs button.el{border-color:var(--c)}
.or{font-size:12.5px;padding:12px 0 0}.pd{border-top:1px solid var(--line);padding:10px 0 0}.pd small{display:block;color:var(--soft);font-size:13.5px;margin:2px 0 9px}.vr{border-left:4px solid var(--c);padding:2px 0 2px 13px;margin:16px 0}.vr b{display:block;font-size:21px;color:var(--c)}
.li{margin:0 0 14px;padding:0;list-style:none}.li li{padding:7px 0;border-top:1px solid var(--line)}
.lt{font-weight:600;margin:0 0 4px;color:var(--c)}
#no,#en,#pn,#nh{width:100%;margin:6px 0 14px}#en,#pn,#nh{height:auto;min-height:84px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--in);color:var(--ink);font:inherit;font-size:16px;resize:vertical;box-sizing:border-box}
.ep{display:flex;align-items:center;gap:10px;width:100%;min-height:48px;border:0;border-top:1px solid var(--line);background:none;text-align:left;cursor:pointer;padding:8px 0;font-size:16px}.ep i{font-style:normal;font-weight:700;color:var(--c);width:20px;text-align:center}.ep span{flex:1}.ep small{display:block;color:var(--soft);font-size:13.5px}
.ps{display:flex;gap:12px;align-items:flex-start;width:100%;border:0;border-top:1px solid var(--line);background:none;text-align:left;padding:12px 0;cursor:pointer;font:inherit;color:inherit}
.ps i{flex:none;display:grid;place-items:center;width:26px;height:26px;border-radius:50%;border:2px solid var(--c);color:var(--c);font-style:normal;font-weight:700;font-size:13px}
.ps span{flex:1}.ps b{display:block;font-size:16px}.ps small{display:block;font-size:14.5px;line-height:1.4;color:var(--c)}.ps small.oj{color:var(--a)}
.sg.go{background:rgba(240,176,74,.14);min-height:50px;font-size:16.5px}.ac.p3{margin-top:12px}
.hi{padding:8px 0;border-top:1px solid var(--line);font-size:14.5px}.hi>summary{cursor:pointer}.hi p{margin:6px 0 0;color:var(--soft)}.hi b{font-weight:600}
.cq summary{display:flex;align-items:flex-start;gap:10px;padding:11px 0;min-height:0}.cq summary>i{flex:none;font-style:normal;font-weight:700;color:var(--c);width:18px;text-align:center}.cq summary span{flex:1;font-weight:600}.cq summary small{padding:1px 0 0;font-weight:400;color:var(--c);font-size:14.5px;line-height:1.4}.cq>div{padding:0 0 12px}
.do p{margin:0 0 10px;font-size:14.5px;color:var(--soft)}.do b{color:var(--c)}
</style>`);
const est={}; // por escalón: columna que ordena, al revés, filtros 🟢 y si muestra todas
const tests=()=>P&&P.leerTests?P.leerTests():{};
const test=d=>tests()[o.h+':'+d.t];
// Cómo termina cada una: V lista para decidir, A falta resolver algo, comprar y esperar son decisiones tuyas, R descartada
const EST={V:['🟢 Lista para decidir','V'],A:['🟡 Falta resolver algo','A'],comprar:['🧪 La querés comprar','V'],esperar:['🎯 Esperás mejor precio','A'],tengo:['💼 Ya la compraste','V'],R:['✕ Descartada','R'],P:['⚪ Sin estudiar','?']};
const rojas=d=>o.auto(d).filter(x=>x[1]==='R').map(x=>x[0]);
// Lo que queda sin resolver: cada "No sé", y lo que está en contra mientras no lo aceptes
const faltan=(d,t)=>t.r.filter(x=>x===1).length+(t.ok?0:t.r.filter(x=>x===0).length+rojas(d).length);
// Un No en una pregunta clave, o tres No, la descarta. Lo que decidiste vale aunque quede algo sin resolver: el ⚠ lo sigue mostrando
const estado=(d,t)=>t.e==='no'||t.r.filter(x=>x===0).length>2||o.preg.some((p,i)=>p.k&&t.r[i]===0)?'R':t.e?t.e==='comprar'&&t.f&&P.compreDesde(k=>o.es(k,d),t.f)?'tengo':t.e:faltan(d,t)?'A':'V';
const baja=d=>{const t=test(d);return!!t&&estado(d,t)==='R'};
const KD=d=>o.h+':'+d.t,empezada=d=>!test(d)&&KD(d)in borr(),sigo=d=>!!P&&P.leerSigo().some(k=>o.es(k,d));
// Una sola lista, Siguiendo: entra con ☆ o al contestar la primera pregunta, y sale al descartarla. La guarda index.html
const seguir=d=>sigo(d)||P.seguirDesde(o.k(d),o.nom(d)),dejar=d=>P.leerSigo().filter(k=>o.es(k,d)).forEach(k=>P.quitarSigo(k,1));
// El lugar de adelante del nombre: ☆ para seguirla, o cómo quedó si ya la estudiaste
const star=d=>{if(!P||!P.leerSigo)return'';const t=test(d),v=t&&estado(d,t);if(t||empezada(d))return`<button class="es" data-t="${esc(d.t)}" tabindex="-1" style="--c:${C[v?EST[v][1]:'A']}" title="${v?EST[v][0]:'● La empezaste'}">${v?({V:'✓',A:'●',comprar:'✓',tengo:'✓',esperar:'◷',R:'✕'})[v]:'●'}</button>`;
 const s=sigo(d);return`<button class="es" data-es="${esc(d.t)}" aria-pressed="${s}" aria-label="${esc(d.n)}: seguirla" title="Seguirla">${s?'★':'☆'}</button>`};
const ojito=d=>{const t=test(d);return t&&t.e&&estado(d,t)!=='R'&&faltan(d,t)?'<em style="color:var(--a)" title="Queda algo sin resolver">⚠</em>':''};
const orden=(a,c,rev)=>{const f=o.cols[c],k=d=>f.v(d);return[...a].sort((x,y)=>{const p=k(x),q=k(y);if(p==null||q==null)return(p==null)-(q==null);return(p<q?-1:p>q?1:0)*(f.up?-1:1)*(rev?-1:1)})};
// Renglón chico de cada una: una sola frase con lo que no está en las columnas. Los números están adentro de la ficha
const chico=(d,cs,e)=>{const t=e.can&&test(d),z=t&&!t.e&&estado(d,t)!=='R'&&conclu(d,t),x=z?[z.t,z.c]:o.frase&&o.frase(d,cs);return x?`<small class="sb" style="--c:${C[x[1]]}">${x[0]}</small>`:''};
const tabla=(a,cs,e)=>`<div class="tb${P&&P.leerSigo?' ce':''}" style="--n:${cs.length}"><div class="th"><span></span>${cs.map(c=>`<button data-or="${c}" class="${e.c===c?'on':''}" aria-pressed="${e.c===c}">${o.cols[c].t}${e.c===c?(e.rev?' ▲':' ▼'):''}</button>`).join('')}</div>${a.map(d=>`<div class="fr">${star(d)}<button class="fi${e.can||!baja(d)?'':' no'}" data-t="${esc(d.t)}"><span>${esc(d.n)}${ojito(d)}</span>${cs.map(c=>{const f=o.cols[c];return`<b class="${e.c===c?'on':''}" style="--c:${f.n?'var(--ink)':C[f.c(d)]}">${f.v(d)==null&&!f.s0?'—':f.s(d)}</b>`}).join('')}${chico(d,cs,e)}</button></div>`).join('')}</div>`;
const listas={};
// Contenido de un escalón: filtros, tabla ordenada y qué significa la columna elegida
const adentro=s=>{const {a,cs}=listas[s],e=est[s],fs=[...cs.filter(c=>!o.cols[c].n),...((o.extra||{})[s]||[])],b=orden(a.filter(d=>[...e.f].every(c=>o.cols[c].c(d)==='V')),e.c,e.rev).sort((x,y)=>baja(x)-baja(y)),n=e.todas||b.length<=10?b.length:8,f=o.cols[e.c];
 e.vis=b;
 return`${fs.length&&(a.length>3||e.f.size)?`<div class="sol"><span>Dejar solo</span>${fs.map(c=>`<button data-so="${c}" aria-pressed="${e.f.has(c)}">${o.cols[c].v?'🟢 ':''}${o.cols[c].t}</button>`).join('')}${e.f.size?`<span>Quedan <b>${b.length}</b></span>`:''}</div>`:''}${b.length?tabla(b.slice(0,n),cs,e):'<p class="nt">Ninguna cumple todo eso. Sacá un filtro.</p>'}${n<b.length?`<button class="ver" data-ve>Ver las ${b.length-n} que faltan</button>`:''}${b.length?`<p class="nt"><b>${f.t}:</b> ${f.d} ${e.rev?'':f.o||'Mejor primero.'}${o.subt?' '+o.subt[s]:''}</p>`:''}`};
const paso=(s,a,q)=>{const cs=o.pasos[s];if(!cs||!a.length)return null;listas[s]={a,cs};est[s]=est[s]||{c:cs[0],rev:false,f:new Set(),todas:false};if(q)est[s].f.clear();return`<div data-ps="${s}">${adentro(s)}</div>`};
// Siguiendo: la misma lista del Resumen, agrupada por lo que falta hacer con cada una. Aparte, plegadas, las que estudiaste y ya no seguís
const cand=()=>{const el=$('can');if(!el)return;const T=tests(),a=D.filter(d=>T[KD(d)]),g={P:[],V:[],A:[],comprar:[],esperar:[],tengo:[],R:[]};D.forEach(d=>{const t=T[KD(d)],s=sigo(d);if(s||t||empezada(d))g[!s?'R':t?estado(d,t):'P'].push(d)});
 est.can=est.can||{c:o.comp[0],rev:false,f:new Set(),can:1};const e=est.can,K=Object.keys(g);e.vis=K.flatMap(v=>g[v]=orden(g[v],e.c,e.rev));
 const ab=el.open,vb=el.querySelector('.ds')?.open,vd=el.querySelector('.ds2')?.open,h=v=>`<h3 style="--c:${C[EST[v][1]]}">${EST[v][0]}</h3>`,vivas=K.reduce((s,v)=>s+(v==='R'?0:g[v].length),0);
 el.innerHTML=`<summary class="top"><div><h2>★ Siguiendo</h2><span>${vivas?[g.P.length&&g.P.length+' sin estudiar',g.V.length&&g.V.length+' para decidir',g.A.length&&g.A.length+' con algo pendiente',g.comprar.length&&g.comprar.length+' para comprar',g.esperar.length&&g.esperar.length+' esperando precio',g.tengo.length&&g.tengo.length+' ya comprada'+(g.tengo.length>1?'s':'')].filter(Boolean).join(' · '):'Tocá ☆ en una y queda acá'}</span></div><b>${vivas||''}</b></summary><div data-ps="can">${a.length||vivas||g.R.length?K.filter(v=>v!=='R'&&g[v].length).map(v=>h(v)+tabla(g[v],o.comp,e)).join('')+(vivas?`<p class="nt"><b>${o.cols[e.c].t}:</b> ${o.cols[e.c].d}</p>`:'')+(g.R.length?`<details class="g ds" style="--c:${C.R}"><summary><span>Descartadas, o que ya no seguís</span><b>${g.R.length}</b></summary>${tabla(g.R,o.comp,e)}</details>`:'')+diario(a)+(a.length?`<div class="ac" style="margin-top:12px"><button class="sg te" data-cx="todo">📋 Copiar todo para la IA</button><button class="sg te" data-cx="csv">⬇ Bajar planilla</button></div><p class="nt">Lleva tus respuestas, tus notas y el historial de cada una. No lleva cuánta plata tenés.</p>`:''):`<p class="nt">Son tres pasos: los números (los mira la app), conocerla (${o.preg.length} preguntas cortas) y decidir: comprar, esperar o descartarla.</p>`}</div>`;el.open=ab;if(vb&&el.querySelector('.ds'))el.querySelector('.ds').open=true;if(vd&&el.querySelector('.ds2'))el.querySelector('.ds2').open=true};
// Para mirar: las que pasan todos los filtros con números y todavía no analizaste. La regla (todo) es la misma que usa el aviso de los lunes
const mira=()=>{const el=$('mir');if(!el)return;est.mir=est.mir||{c:o.comp[0],rev:false,f:new Set(),can:1};const e=est.mir,L=D.filter(o.todo),n=e.vis=orden(L.filter(d=>!o.mio(d)&&!test(d)),e.c,e.rev),mi=L.filter(o.mio),ya=L.filter(d=>!o.mio(d)&&test(d)),ab=el.open,nb=l=>{const a=l.map(d=>esc(d.n));return a.length<4?junta(a):a.slice(0,2).join(', ')+` y ${a.length-2} más`},f=o.cols[e.c];
 el.innerHTML=`<summary class="top"><div><h2>👀 Para mirar</h2><span>${n.length?'Empezá por acá: '+nb(n):'Ninguna nueva: se revisa los lunes'}</span></div><b>${n.length||''}</b></summary><div data-ps="mir">${n.length?tabla(n,o.comp,e)+`<p class="nt"><b>${f.t}:</b> ${f.d}</p>`:''}<p class="nt">Pasan <b>todos</b> los filtros con números y no les falta ningún dato. No quiere decir "comprala": quiere decir que vale la pena conocerla.${mi.length?` También ${mi.length>1?'pasan':'pasa'} ${nb(mi)}, que ya tenés.`:''}${ya.length?` Ya analizaste ${nb(ya)}.`:''}</p></div>`;el.open=ab};
const clic=ev=>{const w=ev.target.closest('[data-ps]');if(!w)return;const s=w.dataset.ps,e=est[s],b=ev.target.closest('button');if(!b||!e)return;
 if(b.dataset.t){o.setVis(e.vis);return} // la ficha la abre la página; Anterior y Siguiente siguen este orden
 if(b.dataset.or){e.rev=e.c===b.dataset.or?!e.rev:false;e.c=b.dataset.or}
 else if(b.dataset.so){e.f.has(b.dataset.so)?e.f.delete(b.dataset.so):e.f.add(b.dataset.so)}
 else if('ve'in b.dataset)e.todas=true;else return;
 s==='can'?cand():s==='mir'?mira():w.innerHTML=adentro(s)};
/* ---------- Estudiarla más a fondo: el estudio de 9 puntos, solo donde la página lo define (acciones) ---------- */
let ei;
const ES={2:['✓','V'],1:['?','A'],0:['✕','R']},vacio=()=>({r:o.est.map(()=>null),n:o.est.map(()=>''),f:''}),estu=t=>t.i&&t.i.r.length===o.est.length?t.i:vacio();
const cuenta=t=>{const r=estu(t).r,c=x=>r.filter(y=>y===x).length;return{si:c(2),ns:c(1),no:c(0),falta:c(null),n:r.length}};
const resu=t=>{const c=cuenta(t);return c.falta===c.n?'Sin empezar':[c.si&&c.si+' a favor',c.no&&c.no+' en contra',c.ns&&c.ns+' sin saber',c.falta&&(c.falta>1?'faltan ':'falta ')+c.falta].filter(Boolean).join(' · ')};
// q: qué formulario presenta la que no usa el 10-K (20-F, 40-F de Canadá) o 'no' si no presenta en EE.UU.
const sec=d=>d.q==='no'?`https://es.tradingview.com/symbols/${encodeURIComponent(d.e)}/financials-overview/`:`https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${encodeURIComponent(d.t.replace('.','-'))}&type=${d.q||'10-K'}`;
const afuera=d=>({'40-F':'Es de Canadá: su balance se llama 40-F y las partes tienen otros números. Guiate por los títulos.',no:'No presenta en EE.UU.: buscá "annual report" en la página de la empresa, en relación con inversores. Las partes tienen otros números: guiate por los títulos.'})[d.q]||'';
const indice=()=>{const t=tv(td),E=estu(t),c=cuenta(t),claves=o.est.filter((p,i)=>p.k&&E.r[i]===0);
 const fin=c.falta?'':claves.length?['R','No convence: '+claves.map(p=>p.t.toLowerCase()).join(' y ')+' en contra. Con eso solo ya conviene esperar o descartarla.']:c.no>2?['R',`Hay ${c.no} cosas en contra. Pensalo dos veces.`]:c.ns?['A','Terminaste, pero queda algo sin saber. Averigualo antes de poner plata.']:c.no?['A','Terminaste. Mirá si lo que quedó en contra lo compensa el precio.']:['V','Terminaste y no quedó nada en contra. Falta decidir cuánto y a qué precio.'];
 $('card').innerHTML=cab('Estudiarla más a fondo').replace('data-te="ficha"','data-te="p3"')+(fin?`<div class="vr" style="--c:${C[fin[0]]}"><b style="font-size:18px">${resu(t)}</b>${fin[1]}</div>`:`<p class="nt">${c.falta===c.n?`Son ${c.n} puntos. Leé, contestá y anotá qué encontraste. No hace falta hacerlo de una vez: queda guardado.`:resu(t)+'.'}</p>`)+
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
let td,tr,ti,tq,uno=0; // uno: abrió una sola pregunta para corregirla o anotar
// Preguntas a medio contestar: se guardan aparte, solo en este dispositivo, para seguir donde quedaste
const borr=()=>P&&P.leerBorr?P.leerBorr():{},medio=d=>{const b=borr()[KD(d)];return b&&b.r.length?b.r:null},VQ=()=>o.preg.map(()=>'');
const anotar=(r,q)=>{if(r&&r.length)seguir(td);return P.guardarBorr(K(),r&&(r.length||q.some(Boolean))?{r:[...r],q:[...q]}:null)};
// Lo que escribís se guarda solo mientras escribís, en la ficha que corresponde
let tt=0;
const salvar=()=>{clearTimeout(tt);const e=$('pn');if(!e||!td)return;const x=e.value.trim().slice(0,300);if(tq[ti]===x)return;tq[ti]=x;const t=test(td);if(t)P.guardarTest(K(),{...t,q:[...tq]});else anotar(tr.slice(0,o.preg.length-1),tq)};
const hoyA=()=>new Date(Date.now()-108e5).toISOString().slice(0,10);
// Si pasa a decidir sin contestar, lo que falta vale "No sé": queda a la vista como pendiente
const tv=d=>test(d)||{r:o.preg.map((p,i)=>(medio(d)||[])[i]??1),q:[...((borr()[KD(d)]||{}).q||VQ())],n:'',ok:0,w:'',e:'',f:hoyA()};
const Q=p=>typeof p.q==='function'?p.q(td):p.q; // una pregunta puede cambiar si ya tenés la inversión
const cab=x=>`<div class="hd"><div><h2 id="dn">${esc(td.n)}</h2><p>${x}</p></div><button class="x" data-te="ficha">Volver</button></div>`;
// El camino: los números, cada pregunta y el precio, pintados a medida que avanzás. Los puntos grandes son los que más pesan en la regla.
// Sin vidas, lo que quedó sin contestar va vacío.
// Las vidas son la misma regla de estado(): tres No la descartan, y un No en una pregunta clave la descarta solo
const vidas=r=>o.preg.some((p,i)=>p.k&&r[i]===0)?0:Math.max(0,3-r.filter(x=>x===0).length);
const pista=(r,i=-1,fin='',sale=0)=>{const N=conclu(td,tv(td)).l[0][1],p=o.pre(td),u0=vidas(r)?99:r.lastIndexOf(0),n=(c,g,on,z)=>`<i class="${g?'g':''}${c?' ya':''}${on?' on':''}" style="--c:${C[c||'?']}">${c?z:''}</i>`,v=vidas(r),SI={V:'✓',A:'!',R:'✕','?':'–'},RC={2:['V','✓'],1:['A','?'],0:['R','✕']};
 return`<div class="pi" role="img" aria-label="${r.filter(x=>x!=null).length} de ${o.preg.length} contestadas. Te ${v===1?'queda 1 vida':`quedan ${v} vidas`} de 3.">${[n(N,1,0,SI[N]),...o.preg.map((q,j)=>{const c=!(j>u0&&r[j]===1)&&RC[r[j]]||['',''];return n(c[0],q.k,j===i,c[1])}),...(p.no?[]:[n(fin&&p.c,1,0,SI[p.c])])].join('<u></u>')}<u></u><s class="${fin?'ya':''}">🏁</s><em>${[1,2,3].map(x=>`<b class="${x>v?'no':''}${x>v&&x<=v+sale?' sale':''}">❤️</b>`).join('')}</em></div>`};
const quieto=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;let espera=0;
// Al contestar se ve qué pasó, y recién después sigue. Si mientras tanto cambiaste de ficha, no hace nada
const jugada=(antes,r,sigue)=>{const e=$('card').querySelector('.pi'),a=td;if(!e)return sigue();e.outerHTML=pista(r,ti,'',vidas(antes)-vidas(r));espera=1;$('card').querySelectorAll('.rs button').forEach(b=>b.disabled=true);
 setTimeout(()=>{espera=0;if(td===a&&$('dl').open&&$('card').querySelector('.rs'))sigue()},quieto()?150:vidas(antes)>vidas(r)?750:380)};
const pregunta=()=>{const p=o.preg[ti],dt=p.h(td),B=(v,t,c)=>`<button data-te="r${v}" class="${tr[ti]===v?'el':''}" style="--c:${C[c]}">${t}</button>`;
 $('card').innerHTML=cab(uno?'Paso 2 de 3 · Conocerla':`Paso 2 de 3 · Pregunta ${ti+1} de ${o.preg.length}`)+pista(uno?tr:tr.slice(0,ti),ti)+`<h3 class="qq">${Q(p)}</h3>${dt?`<div class="dt">${dt}</div>`:''}<details class="m an"${tq[ti]?' open':''}><summary><span>✏️ Anotar por qué</span></summary><textarea id="pn" maxlength="300" aria-label="Tus palabras" placeholder="${esc(p.e||'Lo que encontraste')}">${esc(tq[ti]||'')}</textarea></details><div class="rs">${B(2,'Sí','V')}${B(1,'No sé','A')}${B(0,`No <small aria-label="te saca ${p.k?3:1} de 3 vidas">−${'❤️'.repeat(p.k?3:1)}</small>`,'R')}</div><details class="m" style="margin-top:12px"><summary><span>De dónde sale esta pregunta</span></summary><p class="nt or" style="padding-top:0">${p.o}</p></details>${uno?'<div class="nx"><button data-te="vq">← Volver</button></div>':ti?'<div class="nx"><button data-te="atras">← Anterior</button></div>':''}`;
 $('pn').oninput=()=>{clearTimeout(tt);tt=setTimeout(salvar,600)};$('pn').onchange=salvar;$('dl').scrollTop=0};
const K=()=>o.h+':'+td.t;
const guardar=c=>{const t={...tv(td),...c},v=estado(td,t);anotar();P.guardarTest(K(),{...t,v,k:o.k(td),p:2});v==='R'?dejar(td):seguir(td); // p: versión de las preguntas; v y k: para el aviso de la pantalla principal
 cand();mira();refrescar()};
const junta=l=>l.length<2?l.join(''):l.length<4?l.slice(0,-1).join(', ')+' y '+l.at(-1):l.slice(0,2).join(', ')+` y ${l.length-2} cosas más`;
const cortas=(t,v)=>o.preg.filter((p,i)=>t.r[i]===v).map(p=>p.b);
const bot=(x,n,c='')=>`<button class="sg ${c}" data-te="${x}">${n}</button>`,lis=l=>`<ul class="li">${l.map(z=>`<li>${z}</li>`).join('')}</ul>`;
const ir=()=>['R','A'].includes(estado(td,tv(td)))?paso2():paso3();
const pie=v=>{const s=sig();return`<div class="nx">${B2('otra',v==='R'?'Cambié de idea':'Repetir las preguntas')}${s?B2('sig','Sigue '+esc(s.n)+' →'):''}</div>`};
// Lo que quedó sin resolver y lo que está en contra
const paso2=()=>{const t=tv(td),v=estado(td,t),i=x=>o.preg.map((p,j)=>j).filter(j=>t.r[j]===x),dud=i(1),R=rojas(td);
 const contra=[...i(0).map(j=>Q(o.preg[j])+' <b>No</b>'),...R.map(x=>/^(Falta|Frenó)/.test(x)?x:x+': la app la ve en rojo')],n=dud.length+(t.ok?0:contra.length);
 let q='';
 if(v==='R')q=`<p class="lt" style="--c:${C.R}">Por qué</p>${lis(contra.length?contra:['La descartaste vos después de mirarla.'])}`;
 else{
  if(dud.length)q+=`<p class="lt" style="--c:${C.A}">Te falta averiguar</p>${dud.map(j=>{const p=o.preg[j];return`<div class="pd"><b>${Q(p)}</b><small>${p.m}</small>${t.q&&t.q[j]?`<small style="color:var(--ink)">✏️ ${esc(t.q[j])}</small>`:''}<div class="ac">${bot('p2'+j,'Sí')}${bot('p0'+j,'No')}${bot('q'+j,'✏️ Anotar')}</div></div>`}).join('')}<div class="ac">${bot('copiar','📋 Copiar las dudas para preguntarle a Claude','te full')}</div>`;
  if(contra.length&&!t.ok)q+=`<p class="lt" style="--c:${C.R}">En contra</p>${lis(contra)}<div class="ac">${bot('acepto','Lo acepto igual')}${bot('no','La descarto')}</div>`;
  q+=`<div class="ac">${bot('p3',n?'Seguir igual: decidir →':'Seguir: decidir →','te go full')}</div>`}
 const T=v==='R'?['✕ Descartada','Salió de Siguiendo. Lo que anotaste queda guardado.','R']:n?[`🟡 ${n===1?'Queda 1 cosa':'Quedan '+n+' cosas'} por resolver`,'Podés volver cuando quieras: queda guardada.','A']:['🟢 Contestaste todo','Que no falte nada acá no quiere decir que ya esté todo analizado.','V'];
 $('card').innerHTML=cab('Paso 2 de 3 · Conocerla')+pista(t.r)+`<div class="vr" style="--c:${C[T[2]]}"><b>${T[0]}</b>${T[1]}</div>${v==='R'?bloqueD():''}${q}
 ${t.ok&&contra.length?`<details class="m"><summary><span>Lo que aceptaste</span><u style="--c:${C.A}">${contra.length}</u></summary>${lis([...contra,...(t.w?['<b>Tu motivo:</b> '+esc(t.w)]:[])])}</details>`:''}${resp(t)}${bita()}${pie(v)}`;$('dl').scrollTop=0};
// Tus respuestas: se abren de a una para corregirlas o seguir escribiendo
const RS={2:['✓','V','Sí'],1:['?','A','No sé'],0:['✕','R','No']};
const resp=t=>`<details class="m"><summary><span>Tus respuestas</span><u style="--c:${C.V}">${cortas(t,2).length} de ${o.preg.length} a favor</u></summary>${o.preg.map((p,j)=>{const x=RS[t.r[j]];return`<button class="ep" data-te="q${j}" style="--c:${C[x[1]]}"><i>${x[0]}</i><span>${Q(p)}<small>${t.q&&t.q[j]?esc(t.q[j]):'Sin escribir'}</small></span>›</button>`}).join('')}</details>`;
// Historial: qué contestaste, anotaste y decidiste, con la fecha. Lo arma index.html al guardar
const us=x=>x>0?' · US$ '+x.toLocaleString('es-AR',{maximumFractionDigits:x<10?3:2}):'',cta=r=>[2,1,0].map(v=>[r.filter(x=>x===v).length,RS[v][2]]).filter(x=>x[0]).map(x=>x.join(' ')).join(' · ');
const renH=x=>x.c==='r'?['Contestaste: '+cta(x.r),x.r.map((v,j)=>`${RS[v][0]} ${j+1}. ${o.preg[j].b.replace(/^./,z=>z.toUpperCase())}${x.q[j]?': '+x.q[j]:''}`)]:x.c==='e'?[({comprar:'Decidiste comprar',esperar:'Decidiste esperar',no:'La descartaste'})[x.e]+us(x.px)]:x.c==='i'?[`Estudio, ${o.est?o.est[x.j].t.toLowerCase():x.j+1}: ${RS[x.r][2]}${x.x?'. '+x.x:''}`]:[({n:'Nota: ',w:'Lo aceptaste porque: ',v:'La venderías: '})[x.c]+x.x];
const bita=()=>{const t=test(td);if(!t)return'';const h=[...(t.h||[])].reverse();return`<details class="m" id="hs"><summary><span>🗒 Historial y notas</span><u>${h.length||''}</u></summary><textarea id="nh" maxlength="600" aria-label="Agregar una nota" placeholder="Agregá algo que averiguaste"></textarea><div class="ac">${bot('nota','Guardar nota')}${bot('copiar4','📋 Copiar esta ficha')}</div>${h.map(x=>{const [a,l]=renH(x);return l?`<details class="hi"><summary><b>${fe(x.f)}</b> ${esc(a)}</summary>${l.map(z=>`<p>${esc(z)}</p>`).join('')}</details>`:`<div class="hi"><b>${fe(x.f)}</b> ${esc(a)}</div>`}).join('')}</details>`};
// Todo lo anotado de una empresa, en texto: para la IA y para la planilla
const colT=d=>o.comp.map(c=>`${o.cols[c].t}: ${o.cols[c].v(d)==null&&!o.cols[c].s0?'—':o.cols[c].s(d)}`).join(' · '),hisT=t=>(t.h||[]).map(x=>{const [a,l]=renH(x);return`${fe(x.f)}: ${a}${l?' ('+l.join('; ')+')':''}`});
const texto=d=>{const a=td;td=d;const t=test(d),v=estado(d,t),x=diarioDe(d);const s=`## ${o.pide(d)}\nCómo quedó: ${EST[v][0].replace(/^\S+ /,'')}\nLa app: ${o.eleg(d).t}. ${colT(d)}\n\nMis respuestas:\n${o.preg.map((p,j)=>`${j+1}. ${Q(p)} ${RS[t.r[j]][2]}.${t.q&&t.q[j]?' '+t.q[j]:''}`).join('\n')}${t.w?`\n\nAcepté lo que está en contra porque: ${t.w}`:''}${t.n?`\n\nLa vendería: ${t.n}`:''}${x?`\n\nDecidí ${DEC[x.e].toLowerCase()} el ${fe(x.f)}.${x.v==null?'':` Desde entonces cambió ${x.v.toFixed(1)}% en dólares.`}`:''}${t.i&&o.est?`\n\nMi estudio:\n${o.est.map((p,j)=>t.i.r[j]==null&&!t.i.n[j]?'':`- ${p.t}: ${t.i.r[j]==null?'sin contestar':RS[t.i.r[j]][2]}.${t.i.n[j]?' '+t.i.n[j]:''}`).filter(Boolean).join('\n')}`:''}${(t.h||[]).length?`\n\nHistorial:\n${hisT(t).map(z=>'- '+z).join('\n')}`:''}`;td=a;return s};
const PIDE='Revisá lo que anoté. Decime qué me falta averiguar, en qué me contradigo y qué dato habría que verificar, con su fuente. No me digas qué comprar.\n\n';
const planilla=()=>{const q=s=>'"'+String(s??'').replace(/^(?=[=+@-])(?![+-]?[\d.,]+ ?%?$)/,"'").replace(/"/g,'""')+'"',L=[['Nombre','Sigla','Rubro','Cómo quedó','Fecha',...o.preg.flatMap((p,i)=>[`${i+1}. ${typeof p.q==='function'?p.b.replace(/^./,z=>z.toUpperCase()):p.q}`,'Lo que anoté']),'Qué me haría venderla','Por qué la acepté','Decisión','Fecha de la decisión','Cambió desde entonces (%, en dólares)',...o.comp.map(c=>o.cols[c].t),'Historial'].map(q).join(';')];
 D.filter(d=>test(d)).forEach(d=>{const t=test(d),x=diarioDe(d);L.push([d.n,d.t,d.i||'',EST[estado(d,t)][0].replace(/^\S+ /,''),t.f,...o.preg.flatMap((p,j)=>[RS[t.r[j]][2],(t.q||[])[j]||'']),t.n,t.w,x?DEC[x.e]:'',x?x.f:'',x&&x.v!=null?x.v.toFixed(1).replace('.',','):'',...o.comp.map(c=>o.cols[c].v(d)==null&&!o.cols[c].s0?'':o.cols[c].s(d)),hisT(t).join(' | ')].map(q).join(';'))});P.bajarCSV(o.h==='emp'?'mis-analisis-acciones':'mis-analisis-obligaciones',L)};
const copiado=async(b,s)=>{try{await navigator.clipboard.writeText(s);b.textContent='✓ Copiado: pegalo en el chat'}catch(e){b.outerHTML=`<textarea readonly aria-label="Texto para copiar" style="width:100%;height:150px;background:var(--in);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:10px">${esc(s)}</textarea>`}};
/* ---------- Paso 3: decidir ---------- */
const TOPE=10; // % de lo invertido desde el que conviene mirar más. Límite propio
const pesa=d=>P.pesoDe?P.pesoDe(k=>o.es(k,d)):null;
// La conclusión: cuatro renglones (números, lo que contestaste, precio, cuánto pesa) y una frase que sale siempre de la misma regla, en este orden: qué falta saber, qué está en contra, el precio, el peso.
// s es el paso que marca la regla: p2 (averiguar), esperar o nada. Nunca dice "comprala"
const conclu=(d,t)=>{const e=o.eleg(d),dp=x=>/precio|cara|creciendo/.test(x),j=o.ojo(d).filter(x=>!dp(x)),f=o.falta(d,1).filter(x=>!dp(x)),ns=cortas(t,1),no=cortas(t,0),pe=pesa(d),W=pe?Math.max(pe.p,pe.f||0):0,p=o.pre(d),q=faltan(d,t),en=o.est?cuenta(t).no:0,may=x=>x.replace(/^./,z=>z.toUpperCase());
 const l=[['Los números',e.c==='V'?j.length||f.length?'A':'V':e.c,e.c!=='V'?e.t:j.length||f.length?'Pasó, pero '+[j.length&&'ojo: '+junta(j),f.length&&(j.length?'Falta':'falta')+' saber '+junta(f)].filter(Boolean).join('. ')+'.':'Pasó todos los controles.'],
  ['Lo que contestaste',no.length&&!t.ok?'R':ns.length||no.length||en?'A':'V',[ns.length&&(test(d)?'No sabés ':'Falta contestar ')+junta(ns)+'.',no.length&&'En contra: '+junta(no)+(t.ok?' (lo aceptaste)':'')+'.',en&&`En el estudio a fondo, ${en} en contra.`].filter(Boolean).join(' ')||`${o.preg.length} de ${o.preg.length} a favor.`],
  [p.n,p.c,p.t],
  ['Cuánto te pesa',!pe?'?':W>=TOPE?'A':'V',!pe?'Cargá tus inversiones para verlo.':W>=TOPE?(pe.f>pe.p?`Con lo que planeaste, sería el ${Math.round(pe.f)}% de lo tuyo.`:`Ya es el ${Math.round(pe.p)}% de lo tuyo.`)+' Es mucho en una sola.':pe.p>=.5?`Hoy es el ${Math.round(pe.p)}% de lo tuyo.`:'Hoy no la tenés.']];
 const r=ns.length?['Todavía te falta averiguar algo','A',`${ns.length===1?'Es 1 cosa':`Son ${ns.length} cosas`}. Cuando ${ns.length===1?'la':'las'} contestes, la conclusión se arma sola.`,'p2']
  :q?['Hay algo en contra','R','Miralo y elegí: lo aceptás y seguís, o la descartás.','p2']
  :e.c==='A'?['Falta un dato para decidir','A','La app no la pudo medir entera: lo que falta lo tenés que averiguar vos.','']
  :no.length||t.ok&&rojas(d).length?['Tiene algo en contra que aceptaste','A','Si seguís, que sea con poca plata y sabiendo por qué.','']
  :e.c==='R'?['No pasó los números, por poco','A','Si seguís, que sea con poca plata y sabiendo por qué.','']
  :p.c==='R'||p.c==='A'?[p.c==='R'?'Buena, pero cara hoy':'Buena, pero el precio deja dudas','A','La regla dice esperar un precio mejor.','esperar']
  :p.c==='?'&&!p.no?['Buena, pero falta saber si el precio cierra','A','Sin eso, la regla dice esperar.','esperar']
  :W>=TOPE?['Buena, pero ya te pesa mucho','A','Con más, dependés demasiado de una sola.','']
  :j.length||f.length||en?['Pasa, con algo para vigilar','V','Mirá abajo qué es. Si lo aceptás, elegís vos.','']
  :['No quedó nada en contra','V','Pasó los números, la conocés'+(p.no?'':' y el precio cierra')+'. Ahora elegís vos.',''];
 return{t:r[0],c:r[1],m:r[2],s:r[3],l}};
const SG={V:'✓',A:'!',R:'✕','?':'–'};
const paso3=()=>{const t=tv(td),v=estado(td,t);if(v==='R')return paso2();
 const x=conclu(td,t),pe=pesa(td),emp=!!o.est,det=[bot('ficha','Ver los números'),bot('p2',test(td)?'Ver tus respuestas':'Contestar las preguntas'),o.dec(td,t),
   `<p class="nt" style="padding-top:0">${pe?(pe.p>=.5?'Es lo que ocupa en lo que tenés invertido.':`Lo que más pesa en lo tuyo es <b>${esc(pe.n)}</b>: ${Math.round(pe.m)}% de lo invertido.`)+' El simulador te muestra cómo queda si comprás.':'Sin eso no se puede calcular.'}</p>`+bot('simular','🧪 Simular cuánto comprar','te')];
 const T={comprar:'Falta ver cuánto y cómo te queda repartida la plata.',tengo:'La seguís en Mis inversiones. Si algo de lo que contestaste cambia, repetí las preguntas.',esperar:'La app te muestra 🎯 cuando llegue al precio que pongas.'}[v],caja=(c,a,b)=>`<div class="vr" style="--c:${C[c]}"><b>${a}</b>${b}</div>`,
  filas=x.l.map(([n,c,s],k)=>`<details class="m cq" style="--c:${C[c]}"><summary><i>${SG[c]}</i><span>${n}<small>${s}</small></span></summary><div>${/^<button/.test(det[k])?`<div class="ac" style="margin:0">${det[k]}</div>`:det[k]}</div></details>`).join(''),fin=`${caja(x.c,x.t,x.m)}${filas}<p class="nt">La regla es la misma para todas. No es una recomendación.</p>`;
 $('card').innerHTML=cab('Paso 3 de 3 · Decidir')+pista(test(td)?t.r:medio(td)||[],-1,'ya')+(T?caja(EST[v][1],EST[v][0],T):'')+bloqueD()+
 (v==='comprar'?`<div class="ac">${bot('simular','🧪 Simular cuánto comprar','te go full')}</div><p class="nt">Ahí la sumás a tus compras planeadas. Cuando compres de verdad, tocá "Ya la compré".</p>`:v==='esperar'?`<div class="ac">${bot('precio','🎯 Poner a qué precio la querés','te go full')}</div><p class="nt">Ya está en Siguiendo. Poné un objetivo, y si querés pedí el aviso por Telegram.</p>`:v==='tengo'?`<div class="ac">${bot('precio','📈 Ver su precio','te full')}</div>`:'')+
 (T?`<details class="m"${x.c==='V'?'':' open'}><summary><span>Tu conclusión</span><u style="--c:${C[x.c]}">${x.t.length>26?'Ver':x.t}</u></summary>${fin}</details>`:fin)+
 (x.s==='p2'?`<div class="ac">${test(td)?bot('p2','Resolver lo que falta →','te go full'):bot('p2','Contestar las preguntas →','te go full')}</div>`:'')+(x.s==='p2'&&!T?'<details class="m"><summary><span>Decidir igual, sin eso</span></summary>':'')+
 `<p class="lt" style="--c:var(--ink);margin-top:14px">¿Qué te haría venderla?</p><p class="nt" style="padding:0">Escribilo ahora, con la cabeza fría.</p><input id="no" maxlength="200" aria-label="Qué te haría venderla" placeholder="Ej: si pierde clientes o sube mucho su deuda" value="${esc(t.n||'')}">
 ${v==='tengo'?'':`<p class="lt" style="--c:var(--ink)">${T?'¿Cambiaste de idea?':'Tu decisión'}</p><div class="ac">${v==='comprar'?'':bot('comprar','🧪 La quiero comprar','full')}${v==='esperar'?'':bot('esperar',emp?'🎯 Espero mejor precio':'🎯 Espero',x.s==='esperar'?'te go full':'full')}${bot('no','✕ La descarto','full')}</div>`}${x.s==='p2'&&!T?'</details>':''}
 <details class="m"><summary><span>🔎 Estudiarla más a fondo</span><u style="--c:var(--soft)">${emp?resu(t):'Opcional'}</u></summary><p class="nt" style="padding-top:0">Es opcional. Conviene si vas a poner una parte grande de tu plata.</p><div class="ac">${emp?bot('estudio','Abrir los 9 puntos','full'):bot('copiar3','📋 Copiar el pedido para Claude','full')}</div></details>${bita()}${test(td)?pie(v):''}`;
 $('no').onchange=e=>guardar({n:e.target.value.trim()});if(o.tras)o.tras(td);$('dl').scrollTop=0};
// Paso 2, primera parte: leer su ficha. Al final, un solo botón que sigue con las preguntas
const leer=()=>{const N=o.preg.length,m=medio(td);$('card').innerHTML=cab('Paso 2 de 3 · Conocerla')+`${pista(m||[])}${o.ficha(td)}<div class="ac" style="margin-top:14px"><button class="sg te full go" data-te="abrir" data-d="${esc(td.t)}">${m?`Seguir las preguntas · ${m.length+1} de ${N}`:`Seguir: ${N} preguntas`} →</button></div>`;$('dl').scrollTop=0};
const B2=(x,n)=>`<button data-te="${x}">${n}</button>`;
const sig=()=>{const l=o.vis(),i=l.indexOf(td);return i<0?null:[...l.slice(i+1),...l.slice(0,i)].find(d=>!test(d))};
const pedido=todo=>{const t=tv(td),l=x=>o.preg.map((p,i)=>t.r[i]===x?'- '+Q(p)+(t.q&&t.q[i]?' Anoté: '+t.q[i]:''):'').filter(Boolean).join('\n'),dudas=!todo&&t.r.includes(1);
 return`${dudas?'Ayudame a resolver mis dudas sobre':'Estudiá a fondo a'} ${o.pide(td)}.\n${l(1)?`\nNo sé:\n${l(1)}\n`:''}${l(0)||rojas(td).length?`\nEn contra:\n${[l(0),...rojas(td).map(x=>'- '+x)].filter(Boolean).join('\n')}\n`:''}${t.ok&&t.w?`\nLo acepté porque: ${t.w}\n`:''}${t.n?`\nMi nota (qué me haría venderla): ${t.n}\n`:''}\n${dudas?'Contestame cada una con un sí o un no, el motivo en una frase y de dónde sale.':o.guia}`};
$('card').addEventListener('click',async ev=>{const b=ev.target.closest('[data-te]');if(!b)return;const x=b.dataset.te;
 if(/^(otra|dv\d|p\d\d|vq|nota|copiar4)$/.test(x)&&!test(td))return o.open(td.t); // se borró desde otra pestaña o se reemplazaron los datos: vuelve a la ficha
 if(x==='abrir'){td=D.find(d=>d.t===b.dataset.d);test(td)?ir():sigue()}
 else if(x==='leer'){td=D.find(d=>d.t===b.dataset.d);leer()}
 else if(x==='p2'||x==='p3'){if(b.dataset.d)td=D.find(d=>d.t===b.dataset.d);x==='p3'?paso3():test(td)?paso2():sigue()}
 else if(x==='pasa'){const l=pasan(D.find(d=>d.t===b.dataset.d));o.setVis(l);o.open(l[0].t)}
 else if(x==='estudio')indice();
 else if(/^e\d$/.test(x)){ei=+x[1];pasoE()}
 else if(x==='eatras'){notaE();ei--;pasoE()}
 else if(/^v\d$/.test(x)){const v=+x[1];if(v!==1&&!$('en').value.trim()){$('en').placeholder='Escribí qué encontraste: en 6 meses vas a querer saber por qué contestaste esto';$('en').focus();return}notaE(v);if(ei<o.est.length-1){ei++;pasoE()}else indice()}
 else if(x==='dv1'||x==='dv0'){P.revisar(K(),x==='dv1');cand();ir();if(x==='dv0')$('card').querySelector('.nx').insertAdjacentHTML('beforebegin','<p class="nt">Entonces repetí las preguntas: puede cambiar lo que conviene hacer.</p>')}
 else if(x==='otra'){const t=test(td);if(t.e==='no'){guardar({e:''});ir()}else x0()}
 else if(x==='sig'){td=sig();sigue()}
 else if(x==='atras'){salvar();ti--;pregunta()}
 else if(/^q\d$/.test(x)){const t=tv(td);tr=[...t.r];tq=[...(t.q||VQ())];ti=+x[1];uno=1;pregunta()}
 else if(x==='vq'){salvar();ir()}
 else if(x==='nota'){const e=$('nh');if(!e.value.trim()){e.focus();return}P.anotarEn(K(),e.value);ir();$('hs').open=true;$('hs').scrollIntoView({block:'nearest'})}
 else if(x==='copiar4')copiado(b,PIDE+texto(td))
 else if(/^r\d$/.test(x)){if(espera)return;clearTimeout(tt);const antes=uno?[...tr]:tr.slice(0,ti);tq[ti]=$('pn').value.trim().slice(0,300);
  if(uno){const t=tv(td),r=[...t.r],v=+x[1];r[ti]=v;guardar({r,q:[...tq],...(v===0&&t.r[ti]!==0?{ok:0,w:''}:{})});jugada(antes,r,ir)}
  else{tr[ti]=+x[1];const va=tr.slice(0,ti+1),fin=ti===o.preg.length-1||!vidas(va);if(!fin){if(!test(td))anotar(tr.slice(0,Math.max(ti+1,Math.min(tr.length,o.preg.length-1))),tq);else P.guardarTest(K(),{...test(td),q:[...tq]});jugada(antes,va,()=>{ti++;pregunta()})}
   else{guardar({r:o.preg.map((p,j)=>tr[j]??1),q:[...tq],ok:0,w:'',e:'',f:hoyA()});jugada(antes,va,ir)}}}
 else if(/^p\d\d$/.test(x)){const r=[...test(td).r];r[+x[2]]=+x[1];guardar({r,...(x[1]==='0'?{ok:0,w:''}:{})});ir()}
 else if(x==='acepto'){b.closest('.ac').outerHTML=`<p class="lt" style="--c:var(--ink)">¿Por qué lo aceptás?</p><input id="mo" maxlength="160" style="width:100%;margin:6px 0 10px" aria-label="Por qué lo aceptás" placeholder="En una frase"><div class="ac"><button class="sg te full" data-te="motivo">Guardar</button></div>`;$('mo').focus()}
 else if(x==='motivo'){const w=$('mo').value.trim();if(!w){$('mo').placeholder='Si no encontrás un motivo, mejor descartala';$('mo').focus();return}guardar({ok:1,w});ir()}
 else if(x==='no'||x==='comprar'||x==='esperar'){if(x==='esperar'&&!P.seguirDesde(o.k(td),o.nom(td))){b.textContent='Ya seguís 40: sacá alguno';return}guardar({e:x});ir()}
 else if(x==='precio'){P.seguirDesde(o.k(td),o.nom(td));$('dl').close();P.verPrecio(o.k(td))}
 else if(x==='simular'){if(!P.simularDesde(o.k(td),o.nom(td),o.ir,o.inf&&o.inf(td)))b.textContent='Primero cargá tus inversiones'}
 else if(x==='ficha')o.open(td.t);
 else if(x==='copiar'||x==='copiar3'||x==='ecop'||x==='ecop1'){if(x==='ecop1')notaE();const s=/^copiar/.test(x)?pedido(x==='copiar3'):pedE(x==='ecop'?o.est:[o.est[ei]]);copiado(b,s)}});
const verTest=t=>{o.open(t);td=D.find(d=>d.t===t);if(test(td))ir()};
window.verCandidatas=()=>{const el=$('can');if(!el)return;if($('dl').open)$('dl').close();cand();el.open=true;scrollTo(0,0)};
const x0=()=>{const t=tv(td);tr=[...t.r];tq=[...(t.q||VQ())];ti=uno=0;pregunta()},sigue=()=>{const b=borr()[KD(td)];tr=[...(medio(td)||[])];tq=[...((b&&b.q)||VQ())];ti=tr.length;uno=0;pregunta()};
const refrescar=()=>document.querySelectorAll('#st [data-ps]').forEach(w=>w.innerHTML=adentro(w.dataset.ps));
// La ficha: tres renglones y un botón. Los números van dentro del primero
const pasan=d=>orden(D.filter(x=>x!==d&&o.pasa(x)&&!test(x)),o.mejor);
const ren=(n,c,s,t,oj)=>`<i style="--c:${C[c]}">${s||n}</i><span style="--c:${C[c]}"><b>${n}. ${['Los números','Conocerla','Decidir'][n-1]}</b><small>${t}</small>${(oj||[]).map(x=>`<small class="oj">⚠ ${x}</small>`).join('')}</span>`;
const tres=(d,nums)=>{const e=o.eleg(d),pasa=e.c==='V',j=o.ojo(d),f=o.falta(d,P&&P.guardarTest&&test(d)),S={V:'✓',A:'!',R:'✕'};
 const uno=a=>`<details${a?' open':''}><summary class="ps">${ren(1,e.c,S[e.c],esc(e.t),pasa?[j.length&&'Ojo: '+junta(j),f.length&&'Falta saber: '+junta(f)].filter(Boolean):[])}</summary>${nums}</details>`;
 if(!P||!P.guardarTest)return uno(1)+(o.ficha?`<details><summary class="ps">${ren(2,'?','','Su ficha a 5 años')}</summary>${o.ficha(d)}</details>`:'');
 const t=test(d),v=t&&estado(d,t),m=medio(d),D0=esc(d.t),no=t?cortas(t,0):[],ns=t?cortas(t,1):[],N=o.preg.length,B=(x,n,c)=>`<button class="sg te full ${c||''}" data-te="${x}" data-d="${D0}">${n}</button>`;
 const corta=!t&&!m&&e.c==='R',F0=o.ficha?'Su ficha a 5 años':'',dos=corta?['?','–',F0?F0+'. Las preguntas no hacen falta':'No hace falta']:!t?m?['A','',`Te ${N-m.length===1?'falta 1':'faltan '+(N-m.length)} de ${N} preguntas`]:['?','',(F0?F0+' y ':'')+`${N} preguntas cortas`]:v==='R'&&t.e!=='no'?['R','✕','No convence']:v==='A'&&!ns.length&&!no.length?['A','!','Falta ver si aceptás lo que está en rojo']:ns.length||(no.length&&!t.ok)?['A','!','Quedó algo sin resolver']:['V','✓','Contestaste todo'];
 const cl=t&&!t.e&&(v==='A'||v==='V')?conclu(d,t):null,des=corta||(v==='R'&&t.e!=='no')?['?','–','No hace falta']:!t?['?','',o.p3]:cl?[cl.c,v==='A'?'':SG[cl.c],cl.t]:[EST[v][1],v==='R'?'✕':'✓',esc(EST[v][0])];
 const q=!t&&!pasa&&e.c==='R'?pasan(d):[];
 const b=!t?m?B('abrir',`Seguir donde quedé: pregunta ${m.length+1} de ${N} →`,'go'):e.c==='R'?(q.length?B('pasa','Ver una que sí pasó','go'):'')+B('abrir','Seguir igual con esta'):B(o.ficha?'leer':'abrir',(pasa?'Seguir':'Seguir igual')+(o.ficha?': conocerla →':`: ${N} preguntas →`),'go'):v==='R'?B('p2','Ver por qué la descartaste'):v==='A'?B('p2','Seguir: resolver lo que falta →','go'):v==='V'?B('p3','Seguir: decidir →','go'):B('p3','Ver tu decisión','go');
 const r2=ren(2,...dos,[ns.length&&'Falta saber: '+junta(ns),no.length&&'Contestaste No: '+junta(no)+(t.ok?' (lo aceptaste)':'')].filter(Boolean)); // con ficha, el paso 2 se abre ahí mismo: primero la ficha, después las preguntas
 return uno()+(o.ficha?`<details><summary class="ps">${r2}</summary>${o.ficha(d)}<div class="ac" style="margin-top:12px">${t?B('p2','Ver tus respuestas'):B('abrir',m?'Seguir las preguntas':`Contestar las ${N} preguntas`)}</div></details>`:`<button class="ps" data-te="p2" data-d="${D0}">${r2}›</button>`)+`<button class="ps" data-te="p3" data-d="${D0}">${ren(3,...des)}›</button><div class="ac p3">${b}</div>`};
if(P&&P.guardarTest){$('st').insertAdjacentHTML('beforebegin',(o.todo?'<details class="step" id="mir"></details>':'')+'<details class="step" id="can"></details>');cand();$('can').addEventListener('click',ev=>{clic(ev);const b=ev.target.closest('[data-t]'),x=ev.target.closest('[data-cx]');if(b)verTest(b.dataset.t);
  if(x&&x.dataset.cx==='csv'){planilla();x.textContent='✓ Bajada'}else if(x)copiado(x,PIDE+D.filter(d=>test(d)).map(texto).join('\n\n'))});
 if(o.todo){$('mir').addEventListener('click',ev=>{clic(ev);const b=ev.target.closest('[data-t]');if(b)o.open(b.dataset.t)});mira()}
 // ☆ en las listas: la sigue o la deja de seguir
 document.addEventListener('click',ev=>{const b=ev.target.closest('[data-es]');if(!b)return;const d=D.find(x=>x.t===b.dataset.es);if(sigo(d))dejar(d);else if(!seguir(d)){b.textContent='40';b.title='Ya seguís 40: dejá de seguir alguna';return}estrellas();cand()})}
$('st').addEventListener('click',clic,true);
const estrellas=()=>document.querySelectorAll('[data-es]').forEach(x=>{const d=D.find(z=>z.t===x.dataset.es),s=!!d&&sigo(d);x.textContent=s?'★':'☆';x.setAttribute('aria-pressed',s)});
if($('can'))new IntersectionObserver(e=>{if(e[0].isIntersecting){cand();mira();estrellas()}}).observe($('can')); // al volver de cargar una compra, se pone al día
window.alDia=()=>{if($('dl').open)$('dl').close();cand();mira();refrescar()}; // llegó algo de otro aparato
return{paso,tres,cand,mira,star,clic,sigue:()=>{cand();estrellas()},precio:d=>o.est[7].h(d)};
}
