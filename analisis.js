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
.pr,.via{display:flex;gap:5px;margin:6px 0 18px}.via i{flex:1;height:5px;border-radius:3px;background:var(--c,var(--line))}.pr{height:5px;border-radius:3px;background:var(--line);overflow:hidden}.pr s{background:var(--ac)}
.m.an{border:0;margin:-8px 0 8px;color:var(--soft)}.m.an[open]{margin-bottom:2px}
/* El camino y la hoja */
#dl:has(.cm,.hj){height:100dvh}@media(max-width:600px){#dl:has(.cm,.hj){height:100dvh;max-height:100dvh;border-radius:0;border-width:0}}
.ct{display:flex;align-items:center;gap:12px;color:var(--soft);font-size:14px;min-height:44px;margin-top:-10px}.ct b{color:var(--ink);font-weight:600;font-size:16px}.ct button{border:0;background:none;color:var(--soft);min-height:44px;padding:0 6px;cursor:pointer;white-space:nowrap}.ct .at{margin-left:auto}
.pq{margin:0 0 3px;color:var(--ac);font-size:15.5px;font-weight:600}.re{font-size:24px;line-height:1.22;margin:0 0 9px;letter-spacing:-.01em;text-wrap:balance}.re:focus{outline:0}.le{font-size:16.5px;margin:0 0 16px;color:#cfd7e2;text-wrap:pretty}
.pn{background:var(--in);border:1px solid var(--line);border-radius:14px;padding:14px;margin:0 0 14px;font-size:15px}.pn h4{font-size:14.5px;font-weight:600;margin:0 0 10px;line-height:1.35}.pn>*+h4{margin-top:16px;padding-top:14px;border-top:1px solid var(--line)}.pn p{margin:10px 0 0}.pn>p:first-child{margin-top:0}.pn ul{margin:0;padding-left:18px}.pn li{margin:7px 0}.pn .mu,.mu{color:var(--soft);font-size:13.5px}.pn a,.cm a,.hj a{color:var(--ac)}
.lee{display:flex;gap:9px;align-items:baseline}.lee b:first-child{flex:none;color:var(--c);width:.9em;text-align:center}
.br{display:grid;grid-template-columns:8.2em 1fr 2.9em;gap:8px 10px;align-items:center;font-size:14px;color:var(--soft)}.br s{height:10px;border-radius:0 4px 4px 0;background:#3a4656;transform-origin:left;animation:cre .5s ease-out}.br i{height:10px;border-left:2px solid var(--soft)}.br .me{color:var(--ink);font-weight:600}.br s.me{background:var(--ac)}.br b{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}@keyframes cre{from{transform:scaleX(0)}}
.lim{position:relative;height:12px;border-radius:4px;background:var(--line);margin:24px 0 2px}.lim s{position:absolute;inset:0 auto 0 0;border-radius:0 4px 4px 0;background:var(--ac)}.lim q{quotes:none;position:absolute;top:-5px;bottom:-5px;width:2px;background:var(--ink)}.lim q::after{content:attr(data-t);position:absolute;bottom:100%;left:50%;transform:translateX(-50%);white-space:nowrap;font-size:12.5px;color:var(--soft);padding-bottom:2px}
.ri,.ej{border-left:3px solid var(--r);padding:1px 0 1px 13px;margin:0 0 14px;font-size:15px}.ri b:first-child,.ej b:first-child{display:block;color:var(--r);font-size:13.5px}.ri.am{border-color:var(--soft)}.ri.am b:first-child{color:var(--soft)}.ej{border-color:var(--ac)}.ej b:first-child{color:var(--ac)}
.cm>details{color:var(--soft);font-size:13.5px}.cm>details>summary{min-height:44px;display:flex;align-items:center;gap:8px}.cm>details p{margin:0 0 10px}
.pf{position:sticky;bottom:0;margin:0 -16px -28px;padding:24px 16px calc(12px + env(safe-area-inset-bottom));background:linear-gradient(#141a2200,var(--pan) 22px)}.do2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.bt{min-height:52px;border-radius:12px;border:1px solid var(--line);background:var(--in);padding:8px 10px;font-weight:600;cursor:pointer;width:100%}.bt.go,.bt[aria-pressed=true]{background:var(--ac);border-color:var(--ac);color:#15110a}.bt.si{border-color:var(--v);color:var(--v)}.bt.du{border-color:var(--a);color:var(--a)}
.lq{border:0;background:none;color:var(--soft);width:100%;min-height:44px;text-decoration:underline;text-underline-offset:3px;cursor:pointer}.lq[aria-pressed=true]{color:var(--a);text-decoration:none}.cae{font-size:42px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;line-height:1.1}
.hj header{padding:0 0 12px;margin:0 0 14px;border-bottom:1px solid var(--line);max-width:none}.hj header h2{font-size:24px}.hj header p{margin:3px 0 0;color:var(--soft);font-size:14px}.con{font-size:20px;line-height:1.32;font-weight:650;margin:0 0 5px;color:var(--c);text-wrap:balance}.hj>.su{margin:0 0 14px;color:#cfd7e2}.hj h4{font-size:15px;margin:20px 0 4px}.hj ul{margin:0;padding-left:18px}.hj li{margin:5px 0;font-size:15px}
.fl{display:grid;grid-template-columns:1.1em 1fr auto;gap:1px 9px;width:100%;padding:10px 0;border:0;border-top:1px solid var(--line);background:none;text-align:left;font-size:15px}button.fl{cursor:pointer}.fl>b{color:var(--c);text-align:center}.fl strong{font-weight:600}.fl u{text-decoration:none;color:var(--soft)}.fl small{grid-column:2/-1;font-size:14px;line-height:1.4;color:var(--soft)}.fl em{font-style:normal;color:var(--a)}
.tr3{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:8px 0 12px}.hj .bt+.bt{margin-top:0}.pil{display:grid;gap:10px;margin:14px 0}
.scr{overflow-x:auto;margin:0 -4px}.scr table{border-collapse:collapse;width:100%;font-size:14px}.scr th,.scr td{padding:9px 5px;border-top:1px solid var(--line);text-align:right;font-variant-numeric:tabular-nums;vertical-align:top}.scr td{white-space:nowrap}.scr th{overflow-wrap:normal}.scr thead th{border-top:0;color:var(--soft);font-weight:600}.scr th:first-child{text-align:left;font-weight:400;color:#cfd7e2}.scr .me{color:var(--ink);font-weight:600;background:#f0b04a12}.scr td i{font-style:normal;color:var(--c);margin-right:4px;font-size:12.5px}
@media(max-width:350px){.re{font-size:21px}.br{grid-template-columns:7em 1fr 2.6em}.tr3{grid-template-columns:1fr}}@media(prefers-reduced-motion:reduce){.br s{animation:none}}
.qq{font-size:21px;line-height:1.3;margin:0 0 12px;font-weight:650}
.dt{background:var(--in);border-radius:12px;padding:11px 13px;margin:0 0 18px;color:var(--soft);font-size:14.5px}.dt b{color:var(--ink)}
.rs{display:grid;gap:8px}.rs button{min-height:54px;border:1px solid var(--line);border-radius:12px;background:var(--in);cursor:pointer;font-size:16.5px;font-weight:600;color:var(--c)}
.rs button.el{border-color:var(--c)}
.or{font-size:12.5px;padding:12px 0 0}.pd{border-top:1px solid var(--line);padding:10px 0 0}.pd small{display:block;color:var(--soft);font-size:13.5px;margin:2px 0 9px}.vr{border-left:4px solid var(--c);padding:2px 0 2px 13px;margin:16px 0}.vr b{display:block;font-size:21px;color:var(--c)}
.li{margin:0 0 14px;padding:0;list-style:none}.li li{padding:7px 0;border-top:1px solid var(--line)}
.lt{font-weight:600;margin:0 0 4px;color:var(--c)}
#no,#en,#pn,#nh,#pq{width:100%;margin:6px 0 14px}#en,#pn,#nh,#pq{height:auto;min-height:84px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--in);color:var(--ink);font:inherit;font-size:16px;resize:vertical;box-sizing:border-box}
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
// El camino de las acciones: siete preguntas que vienen contestadas. En z queda ese recorrido: {f: fecha, px: precio en dólares, r: 7 respuestas (2 leída, 1 con una duda, 0 no podría esperar), n: los números de ese día}.
// Las seis de r son las mismas, juntas: así la lista, el Resumen, el historial y lo que contestaste antes siguen andando igual
const CM=!!o.cam,NP=7,aSeis=z=>[z[0],Math.min(z[1],z[2]),z[4],z[3],z[5],z[6]],siete=t=>t.z?t.z.r:[0,1,1,3,2,4,5].map(i=>t.r[i]);
const dudas=t=>siete(t).slice(0,-1).map((x,i)=>x===2?-1:i).filter(i=>i>=0),pend=t=>siete(t)[NP-1]===0||dudas(t).length>2;
// Lo que queda sin resolver: cada "No sé", y lo que está en contra mientras no lo aceptes
const faltan=(d,t)=>CM&&t.z?+pend(t):t.r.filter(x=>x===1).length+(t.ok?0:t.r.filter(x=>x===0).length+rojas(d).length);
// Un No en una pregunta clave, o tres No, la descarta. Lo que decidiste vale aunque quede algo sin resolver: el ⚠ lo sigue mostrando
const fuera=r=>r.filter(x=>x===0).length>2||o.preg.some((p,i)=>p.k&&r[i]===0);
const estado=(d,t)=>t.e==='no'||!(CM&&t.z)&&fuera(t.r)?'R':t.e?t.e==='comprar'&&t.f&&P.compreDesde(k=>o.es(k,d),t.f)?'tengo':t.e:faltan(d,t)?'A':'V';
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
const chico=(d,cs,e)=>{const t=e.can&&test(d),z=t&&!t.e&&estado(d,t)!=='R'&&conclu(d,t),x=z?[corto(z.t),z.c]:o.frase&&o.frase(d,cs);return x?`<small class="sb" style="--c:${C[x[1]]}">${x[0]}</small>`:''};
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
 el.innerHTML=`<summary class="top"><div><h2>★ Siguiendo</h2><span>${vivas?[g.P.length&&g.P.length+' sin estudiar',g.V.length&&g.V.length+' para decidir',g.A.length&&g.A.length+' con algo pendiente',g.comprar.length&&g.comprar.length+' para comprar',g.esperar.length&&g.esperar.length+' esperando precio',g.tengo.length&&g.tengo.length+' ya comprada'+(g.tengo.length>1?'s':'')].filter(Boolean).join(' · '):'Tocá ☆ en una y queda acá'}</span></div><b>${vivas||''}</b></summary><div data-ps="can">${a.length||vivas||g.R.length?K.filter(v=>v!=='R'&&g[v].length).map(v=>h(v)+tabla(g[v],o.comp,e)).join('')+(vivas?`<p class="nt"><b>${o.cols[e.c].t}:</b> ${o.cols[e.c].d}</p>`:'')+(g.R.length?`<details class="g ds" style="--c:${C.R}"><summary><span>Descartadas, o que ya no seguís</span><b>${g.R.length}</b></summary>${tabla(g.R,o.comp,e)}</details>`:'')+diario(a)+(a.length?`<div class="ac" style="margin-top:12px"><button class="sg te" data-cx="todo">📋 Copiar todo para la IA</button><button class="sg te" data-cx="csv">⬇ Bajar planilla</button></div><p class="nt">Lleva tus respuestas, tus notas y el historial de cada una. No lleva cuánta plata tenés.</p>`:''):`<p class="nt">${CM?'Son siete preguntas que ya vienen contestadas. Vos leés y seguís; al final decidís: comprar, esperar o descartarla.':`Son tres pasos: los números (los mira la app), conocerla (${o.preg.length} preguntas cortas) y decidir: comprar, esperar o descartarla.`}</p>`}</div>`;el.open=ab;if(vb&&el.querySelector('.ds'))el.querySelector('.ds').open=true;if(vd&&el.querySelector('.ds2'))el.querySelector('.ds2').open=true};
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
// La barra de arriba: un tramo por pregunta. Verde, resuelta; amarillo, con una duda; rojo, en contra; naranja, donde estás
const via=(r,i,n)=>`<div class="via" role="img" aria-label="Pregunta ${Math.min(i+1,n)} de ${n}">${Array.from({length:n},(_,j)=>`<i style="${j===i?'--c:var(--ac)':r[j]==null?'':'--c:'+C[['R','A','V'][r[j]]]}"></i>`).join('')}</div>`;
const pregunta=()=>{const p=o.preg[ti],dt=p.h(td),B=(v,t,c)=>`<button data-te="r${v}" class="${tr[ti]===v?'el':''}" style="--c:${C[c]}">${t}</button>`;
 $('card').innerHTML=cab(uno?'Paso 2 de 3 · Conocerla':`Paso 2 de 3 · Pregunta ${ti+1} de ${o.preg.length}`)+via(uno?tr:tr.slice(0,ti),ti,o.preg.length)+`<h3 class="qq">${Q(p)}</h3>${dt?`<div class="dt">${dt}</div>`:''}<details class="m an"${tq[ti]?' open':''}><summary><span>✏️ Anotar por qué</span></summary><textarea id="pn" maxlength="300" aria-label="Tus palabras" placeholder="${esc(p.e||'Lo que encontraste')}">${esc(tq[ti]||'')}</textarea></details><div class="rs">${B(2,'Sí','V')}${B(1,'No sé','A')}${B(0,'No','R')}</div>${p.k?'<p class="nt" style="padding-bottom:0">Si esta es No, mejor dejarla.</p>':''}<details class="m" style="margin-top:12px"><summary><span>De dónde sale esta pregunta</span></summary><p class="nt or" style="padding-top:0">${p.o}</p></details>${uno?'<div class="nx"><button data-te="vq">← Volver</button></div>':ti?'<div class="nx"><button data-te="atras">← Anterior</button></div>':''}`;
 $('pn').oninput=()=>{clearTimeout(tt);tt=setTimeout(salvar,600)};$('pn').onchange=salvar;$('dl').scrollTop=0};
const K=()=>o.h+':'+td.t;
const guardar=c=>{const t={...tv(td),...c};if(CM&&t.z)t.r=aSeis(t.z.r);const v=estado(td,t);anotar();P.guardarTest(K(),{...t,v,k:o.k(td),p:2});v==='R'?dejar(td):seguir(td); // p: versión de las preguntas; v y k: para el aviso de la pantalla principal
 cand();mira();refrescar()};
const junta=l=>l.length<2?l.join(''):l.length<4?l.slice(0,-1).join(', ')+' y '+l.at(-1):l.slice(0,2).join(', ')+` y ${l.length-2} cosas más`;
const cortas=(t,v)=>o.preg.filter((p,i)=>t.r[i]===v).map(p=>p.b);
const bot=(x,n,c='')=>`<button class="sg ${c}" data-te="${x}">${n}</button>`,lis=l=>`<ul class="li">${l.map(z=>`<li>${z}</li>`).join('')}</ul>`;
const ir=()=>CM?hoja():['R','A'].includes(estado(td,tv(td)))?paso2():paso3();
const pie=v=>{const s=sig();return`<div class="nx">${B2('otra',v==='R'?'Cambié de idea':'Repetir las preguntas')}${s?B2('sig','Sigue '+esc(s.n)+' →'):''}</div>`};
// Lo que quedó sin resolver y lo que está en contra
const paso2=()=>{if(CM)return test(td)?hoja():sigue();const t=tv(td),v=estado(td,t),i=x=>o.preg.map((p,j)=>j).filter(j=>t.r[j]===x),dud=i(1),R=rojas(td);
 const contra=[...i(0).map(j=>Q(o.preg[j])+' <b>No</b>'),...R.map(x=>/^(Falta|Frenó)/.test(x)?x:x+': la app la ve en rojo')],n=dud.length+(t.ok?0:contra.length);
 let q='';
 if(v==='R')q=`<p class="lt" style="--c:${C.R}">Por qué</p>${lis(contra.length?contra:['La descartaste vos después de mirarla.'])}`;
 else{
  if(dud.length)q+=`<p class="lt" style="--c:${C.A}">Te falta averiguar</p>${dud.map(j=>{const p=o.preg[j];return`<div class="pd"><b>${Q(p)}</b><small>${p.m}</small>${t.q&&t.q[j]?`<small style="color:var(--ink)">✏️ ${esc(t.q[j])}</small>`:''}<div class="ac">${bot('p2'+j,'Sí')}${bot('p0'+j,'No')}${bot('q'+j,'✏️ Anotar')}</div></div>`}).join('')}<div class="ac">${bot('copiar','📋 Copiar las dudas para preguntarle a Claude','te full')}</div>`;
  if(contra.length&&!t.ok)q+=`<p class="lt" style="--c:${C.R}">En contra</p>${lis(contra)}<div class="ac">${bot('acepto','Lo acepto igual')}${bot('no','La descarto')}</div>`;
  q+=`<div class="ac">${bot('p3',n?'Seguir igual: decidir →':'Seguir: decidir →','te go full')}</div>`}
 const T=v==='R'?['✕ Descartada','Salió de Siguiendo. Lo que anotaste queda guardado.','R']:n?[`🟡 ${n===1?'Queda 1 cosa':'Quedan '+n+' cosas'} por resolver`,'Podés volver cuando quieras: queda guardada.','A']:['🟢 Contestaste todo','Que no falte nada acá no quiere decir que ya esté todo analizado.','V'];
 $('card').innerHTML=cab('Paso 2 de 3 · Conocerla')+`<div class="vr" style="--c:${C[T[2]]}"><b>${T[0]}</b>${T[1]}</div>${v==='R'?bloqueD():''}${q}
 ${t.ok&&contra.length?`<details class="m"><summary><span>Lo que aceptaste</span><u style="--c:${C.A}">${contra.length}</u></summary>${lis([...contra,...(t.w?['<b>Tu motivo:</b> '+esc(t.w)]:[])])}</details>`:''}${resp(t)}${bita()}${pie(v)}`;$('dl').scrollTop=0};
// Tus respuestas: se abren de a una para corregirlas o seguir escribiendo
const RS={2:['✓','V','Sí'],1:['?','A','No sé'],0:['✕','R','No']};
const resp=t=>`<details class="m"><summary><span>Tus respuestas</span><u style="--c:${C.V}">${cortas(t,2).length} de ${o.preg.length} a favor</u></summary>${o.preg.map((p,j)=>{const x=RS[t.r[j]];return`<button class="ep" data-te="q${j}" style="--c:${C[x[1]]}"><i>${x[0]}</i><span>${Q(p)}<small>${t.q&&t.q[j]?esc(t.q[j]):'Sin escribir'}</small></span>›</button>`}).join('')}</details>`;
// Historial: qué contestaste, anotaste y decidiste, con la fecha. Lo arma index.html al guardar
const us=x=>x>0?' · US$ '+x.toLocaleString('es-AR',{maximumFractionDigits:x<10?3:2}):'',cta=r=>[2,1,0].map(v=>[r.filter(x=>x===v).length,RS[v][2]]).filter(x=>x[0]).map(x=>x.join(' ')).join(' · ');
const renH=x=>x.c==='r'&&CM?[x.r.every(v=>v===2)?'Recorriste el camino sin dudas':[x.r.includes(1)&&'Con dudas en: '+junta(o.preg.filter((p,j)=>x.r[j]===1).map(p=>p.b)),x.r.includes(0)&&'En contra: '+junta(o.preg.filter((p,j)=>x.r[j]===0).map(p=>p.b))].filter(Boolean).join('. '),x.q.some(Boolean)?x.q.map((q,j)=>q&&o.preg[j].b.replace(/^./,z=>z.toUpperCase())+': '+q).filter(Boolean):null]:x.c==='r'?['Contestaste: '+cta(x.r),x.r.map((v,j)=>`${RS[v][0]} ${j+1}. ${o.preg[j].b.replace(/^./,z=>z.toUpperCase())}${x.q[j]?': '+x.q[j]:''}`)]:x.c==='e'?[({comprar:'Decidiste comprar',esperar:'Decidiste esperar',no:'La descartaste'})[x.e]+us(x.px)]:x.c==='i'?[`Estudio, ${o.est?o.est[x.j].t.toLowerCase():x.j+1}: ${RS[x.r][2]}${x.x?'. '+x.x:''}`]:[({n:'Nota: ',w:CM?'Tu motivo: ':'Lo aceptaste porque: ',v:'La venderías: '})[x.c]+x.x];
const bita=()=>{const t=test(td);if(!t)return'';const h=[...(t.h||[])].reverse();return`<details class="m" id="hs"><summary><span>🗒 Historial y notas</span><u>${h.length||''}</u></summary><textarea id="nh" maxlength="600" aria-label="Agregar una nota" placeholder="Agregá algo que averiguaste"></textarea><div class="ac">${bot('nota','Guardar nota')}${bot('copiar4','📋 Copiar esta ficha')}</div>${h.map(x=>{const [a,l]=renH(x);return l?`<details class="hi"><summary><b>${fe(x.f)}</b> ${esc(a)}</summary>${l.map(z=>`<p>${esc(z)}</p>`).join('')}</details>`:`<div class="hi"><b>${fe(x.f)}</b> ${esc(a)}</div>`}).join('')}</details>`};
// Todo lo anotado de una empresa, en texto: para la IA y para la planilla
const colT=d=>o.comp.map(c=>`${o.cols[c].t}: ${o.cols[c].v(d)==null&&!o.cols[c].s0?'—':o.cols[c].s(d)}`).join(' · '),hisT=t=>(t.h||[]).map(x=>{const [a,l]=renH(x);return`${fe(x.f)}: ${a}${l?' ('+l.join('; ')+')':''}`});
const RT=(j,v)=>CM?j===o.preg.length-1?{2:'Sí',1:'No sé',0:'No'}[v]:{2:'Sin dudas',1:'Me quedó una duda',0:'En contra'}[v]:RS[v][2];
const texto=d=>{const a=td;td=d;const t=test(d),v=estado(d,t),x=diarioDe(d);const s=`## ${o.pide(d)}\nCómo quedó: ${EST[v][0].replace(/^\S+ /,'')}\nLa app: ${CM?conclu(d,t).t:o.eleg(d).t+'.'} ${colT(d)}\n\nMis respuestas:\n${o.preg.map((p,j)=>`${j+1}. ${Q(p)} ${RT(j,t.r[j])}.${t.q&&t.q[j]?' '+t.q[j]:''}`).join('\n')}${t.w?`\n\n${CM?'Mi motivo':'Acepté lo que está en contra porque'}: ${t.w}`:''}${t.n?`\n\nLa vendería: ${t.n}`:''}${x?`\n\nDecidí ${DEC[x.e].toLowerCase()} el ${fe(x.f)}.${x.v==null?'':` Desde entonces cambió ${x.v.toFixed(1)}% en dólares.`}`:''}${t.i&&o.est?`\n\nMi estudio:\n${o.est.map((p,j)=>t.i.r[j]==null&&!t.i.n[j]?'':`- ${p.t}: ${t.i.r[j]==null?'sin contestar':RS[t.i.r[j]][2]}.${t.i.n[j]?' '+t.i.n[j]:''}`).filter(Boolean).join('\n')}`:''}${(t.h||[]).length?`\n\nHistorial:\n${hisT(t).map(z=>'- '+z).join('\n')}`:''}`;td=a;return s};
const PIDE='Revisá lo que anoté. Decime qué me falta averiguar, en qué me contradigo y qué dato habría que verificar, con su fuente. No me digas qué comprar.\n\n';
const planilla=()=>{const q=s=>'"'+String(s??'').replace(/^(?=[=+@-])(?![+-]?[\d.,]+ ?%?$)/,"'").replace(/"/g,'""')+'"',L=[['Nombre','Sigla','Rubro','Cómo quedó','Fecha',...o.preg.flatMap((p,i)=>[`${i+1}. ${typeof p.q==='function'?p.b.replace(/^./,z=>z.toUpperCase()):p.q}`,'Lo que anoté']),'Qué me haría venderla',CM?'Mi motivo':'Por qué la acepté','Decisión','Fecha de la decisión','Cambió desde entonces (%, en dólares)',...o.comp.map(c=>o.cols[c].t),'Historial'].map(q).join(';')];
 D.filter(d=>test(d)).forEach(d=>{const t=test(d),x=diarioDe(d);L.push([d.n,d.t,d.i||'',EST[estado(d,t)][0].replace(/^\S+ /,''),t.f,...o.preg.flatMap((p,j)=>[RT(j,t.r[j]),(t.q||[])[j]||'']),t.n,t.w,x?DEC[x.e]:'',x?x.f:'',x&&x.v!=null?x.v.toFixed(1).replace('.',','):'',...o.comp.map(c=>o.cols[c].v(d)==null&&!o.cols[c].s0?'':o.cols[c].s(d)),hisT(t).join(' | ')].map(q).join(';'))});P.bajarCSV(o.h==='emp'?'mis-analisis-acciones':'mis-analisis-obligaciones',L)};
const copiado=async(b,s)=>{try{await navigator.clipboard.writeText(s);b.textContent='✓ Copiado: pegalo en el chat'}catch(e){b.outerHTML=`<textarea readonly aria-label="Texto para copiar" style="width:100%;height:150px;background:var(--in);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:10px">${esc(s)}</textarea>`}};
/* ---------- Paso 3: decidir ---------- */
const TOPE=10; // % de lo invertido desde el que conviene mirar más. Límite propio
const pesa=d=>P.pesoDe?P.pesoDe(k=>o.es(k,d)):null;
// La conclusión: cuatro renglones (números, lo que contestaste, precio, cuánto pesa) y una frase que sale siempre de la misma regla, en este orden: qué falta saber, qué está en contra, el precio, el peso.
// s es el paso que marca la regla: p2 (averiguar), esperar o nada. Nunca dice "comprala"
// En acciones, la conclusión sale de los números y es la misma regla para todas. Solo la cambian dos cosas tuyas: no poder esperar una baja fuerte, o tres dudas o más
const corto=x=>x.replace(/^Es una empresa s/,'S').replace(/\.$/,'');
const numC=(d,W=0)=>{const e=o.eleg(d),p=o.pre(d),dp=x=>/precio|cara|creciendo/.test(x),j=o.ojo(d).filter(x=>!dp(x)),f=o.falta(d).filter(x=>!dp(x)),S='Es una empresa sólida',may=x=>x.replace(/^./,z=>z.toUpperCase());
 const r=e.c==='A'?['Falta un dato para saber si es sólida.','A',esc(e.t)]:e.c==='R'?['No pasó los números.','R',esc(e.t)+' Si seguís, que sea con poca plata y sabiendo por qué.']
  :p.c==='R'?[S+', pero hoy está cara.','A','La regla de la app dice esperar un precio mejor.']:p.c==='A'?[S+', pero el precio de hoy deja dudas.','A','La regla de la app dice esperar un precio mejor.']:p.c==='?'?[S+', pero falta saber si el precio cierra.','A','Sin eso, la regla de la app dice esperar.']
  :W>=TOPE?[S+', pero ya te pesa mucho.','A','Con más, dependés demasiado de una sola.']:j.length||f.length?[S+', con algo para vigilar.','V',[j.length&&'Ojo: '+junta(j)+'.',f.length&&'Falta saber '+junta(f)+'.'].filter(Boolean).join(' ')]:[S+' y el precio de hoy cierra.','V','No quedó nada en contra en los números. Ahora elegís vos.'];
 return{t:r[0],c:r[1],m:may(r[2]),s:''}};
const pesaW=d=>{const pe=pesa(d);return pe?Math.max(pe.p,pe.f||0):0};
const concluC=(d,t)=>{const n=dudas(t).length;return siete(t)[NP-1]===0?{t:'Hoy no es para vos.',c:'R',m:'Dijiste que no podrías esperar una baja fuerte. Eso manda, sin importar qué tan buena sea.',s:''}:n>2?{t:`Te quedaron ${n} dudas.`,c:'A',m:'Conviene resolverlas antes de decidir.',s:''}:(x=>n?{...x,m:x.m+(n>1?' Te quedaron dos dudas, marcadas abajo.':' Te quedó una duda, marcada abajo.')}:x)(numC(d,pesaW(d)))};
const conclu=(d,t)=>{if(CM)return concluC(d,t);const e=o.eleg(d),dp=x=>/precio|cara|creciendo/.test(x),j=o.ojo(d).filter(x=>!dp(x)),f=o.falta(d,1).filter(x=>!dp(x)),ns=cortas(t,1),no=cortas(t,0),pe=pesa(d),W=pe?Math.max(pe.p,pe.f||0):0,p=o.pre(d),q=faltan(d,t),en=o.est?cuenta(t).no:0,may=x=>x.replace(/^./,z=>z.toUpperCase());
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
const paso3=()=>{if(CM)return test(td)?hoja():sigue();const t=tv(td),v=estado(td,t);if(v==='R')return paso2();
 const x=conclu(td,t),pe=pesa(td),emp=!!o.est,det=[bot('ficha','Ver los números'),bot('p2',test(td)?'Ver tus respuestas':'Contestar las preguntas'),o.dec(td,t),
   `<p class="nt" style="padding-top:0">${pe?(pe.p>=.5?'Es lo que ocupa en lo que tenés invertido.':`Lo que más pesa en lo tuyo es <b>${esc(pe.n)}</b>: ${Math.round(pe.m)}% de lo invertido.`)+' El simulador te muestra cómo queda si comprás.':'Sin eso no se puede calcular.'}</p>`+bot('simular','🧪 Simular cuánto comprar','te')];
 const T={comprar:'Falta ver cuánto y cómo te queda repartida la plata.',tengo:'La seguís en Mis inversiones. Si algo de lo que contestaste cambia, repetí las preguntas.',esperar:'La app te muestra 🎯 cuando llegue al precio que pongas.'}[v],caja=(c,a,b)=>`<div class="vr" style="--c:${C[c]}"><b>${a}</b>${b}</div>`,
  filas=x.l.map(([n,c,s],k)=>`<details class="m cq" style="--c:${C[c]}"><summary><i>${SG[c]}</i><span>${n}<small>${s}</small></span></summary><div>${/^<button/.test(det[k])?`<div class="ac" style="margin:0">${det[k]}</div>`:det[k]}</div></details>`).join(''),fin=`${caja(x.c,x.t,x.m)}${filas}<p class="nt">La regla es la misma para todas. No es una recomendación.</p>`;
 $('card').innerHTML=cab('Paso 3 de 3 · Decidir')+(T?caja(EST[v][1],EST[v][0],T):'')+bloqueD()+
 (v==='comprar'?`<div class="ac">${bot('simular','🧪 Simular cuánto comprar','te go full')}</div><p class="nt">Ahí la sumás a tus compras planeadas. Cuando compres de verdad, tocá "Ya la compré".</p>`:v==='esperar'?`<div class="ac">${bot('precio','🎯 Poner a qué precio la querés','te go full')}</div><p class="nt">Ya está en Siguiendo. Poné un objetivo, y si querés pedí el aviso por Telegram.</p>`:v==='tengo'?`<div class="ac">${bot('precio','📈 Ver su precio','te full')}</div>`:'')+
 (T?`<details class="m"${x.c==='V'?'':' open'}><summary><span>Tu conclusión</span><u style="--c:${C[x.c]}">${x.t.length>26?'Ver':x.t}</u></summary>${fin}</details>`:fin)+
 (x.s==='p2'?`<div class="ac">${test(td)?bot('p2','Resolver lo que falta →','te go full'):bot('p2','Contestar las preguntas →','te go full')}</div>`:'')+(x.s==='p2'&&!T?'<details class="m"><summary><span>Decidir igual, sin eso</span></summary>':'')+
 `<p class="lt" style="--c:var(--ink);margin-top:14px">¿Qué te haría venderla?</p><p class="nt" style="padding:0">Escribilo ahora, con la cabeza fría.</p><input id="no" maxlength="200" aria-label="Qué te haría venderla" placeholder="Ej: si pierde clientes o sube mucho su deuda" value="${esc(t.n||'')}">
 ${v==='tengo'?'':`<p class="lt" style="--c:var(--ink)">${T?'¿Cambiaste de idea?':'Tu decisión'}</p><div class="ac">${v==='comprar'?'':bot('comprar','🧪 La quiero comprar','full')}${v==='esperar'?'':bot('esperar',emp?'🎯 Espero mejor precio':'🎯 Espero',x.s==='esperar'?'te go full':'full')}${bot('no','✕ La descarto','full')}</div>`}${x.s==='p2'&&!T?'</details>':''}
 <details class="m"><summary><span>🔎 Estudiarla más a fondo</span><u style="--c:var(--soft)">${emp?resu(t):'Opcional'}</u></summary><p class="nt" style="padding-top:0">Es opcional. Conviene si vas a poner una parte grande de tu plata.</p><div class="ac">${emp?bot('estudio','Abrir los 9 puntos','full'):bot('copiar3','📋 Copiar el pedido para Claude','full')}</div></details>${bita()}${test(td)?pie(v):''}`;
 $('no').onchange=e=>guardar({n:e.target.value.trim()});if(o.tras)o.tras(td);$('dl').scrollTop=0};
/* ---------- El camino de una acción. Las paradas las arma la página (o.cam): {t: pregunta, a: respuesta, p: por qué importa, v: el dato, r: riesgo, rt: otro título para ese recuadro, e: ejemplo, f: de dónde sale, h: [color, título, frase para la hoja]} ---------- */
const arriba=()=>{$('dl').scrollTop=0;const h=$('card').querySelector('.re,.hj h2');if(h)h.focus({preventScroll:true})},poco=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;
const para=()=>{const p=o.cam(td)[ti],u=ti===NP-1,du=tr[ti]===1;
 $('card').innerHTML=`<div class="cm"><div class="ct"><b id="dn">${esc(td.n)}</b><span>${ti+1} de ${NP}</span><button class="at" data-te="cant">← ${uno?'Tu hoja':ti?'Anterior':'Volver'}</button><button data-te="cx" aria-label="Cerrar">✕</button></div>${via(tr,ti,NP)}<p class="pq">${p.t}</p><h3 class="re" tabindex="-1">${p.a}</h3><p class="le">${p.p}</p><section class="pn">${p.v}</section><p class="ri${p.rt?' am':''}"><b>${p.rt||'Dónde está el riesgo'}</b>${p.r}</p><div id="ej"></div><details><summary>De dónde sale</summary><p>${p.f}</p></details><div class="pf">${u?`<div class="do2"><button class="bt si" data-te="c1">Puedo esperar</button><button class="bt du" data-te="c0">No podría</button></div><button class="lq" data-te="ceje">Dame un ejemplo</button>`:`<button class="bt go" data-te="cseg">${uno?'Listo':'Seguir →'}</button><div class="do2"><button class="lq" data-te="ceje">Dame un ejemplo</button><button class="lq" data-te="cdud" aria-pressed="${du}">${du?'✓ Duda anotada':'Me queda una duda'}</button></div>`}</div></div>`;
 arriba();if(o.trasC)o.trasC(td,ti);
 if(u&&!poco()){const c=$('cae');if(!c)return;const t0=performance.now();c.textContent='US$ 1.000';const g=t=>{const k=Math.max(0,Math.min(1,(t-t0-700)/900));c.textContent='US$ '+Math.round(1000-500*k).toLocaleString('es-AR',{useGrouping:'always'});if(k<1&&c.isConnected)requestAnimationFrame(g)};requestAnimationFrame(g);setTimeout(()=>{c.textContent='US$ 500'},1800)}};
const foto=d=>o.filas(d).map(x=>[x[1],x[2]]);
// Pasa a la que sigue. La primera vez, lo leído queda guardado para seguir después; al terminar se guarda la foto de ese día
const pasaC=()=>{const t=test(td);if(uno){guardar({z:{...(t.z||{f:t.f,px:null,n:[]}),r:tr.map(x=>x??2)}});return hoja()}
 if(ti<NP-1){if(!t)anotar(tr.slice(0,ti+1),VQ());ti++;return para()}
 const f=hoyA();guardar({z:{f,px:P.precioUSD?P.precioUSD(o.k(td)):null,r:tr.map(x=>x??2),n:foto(td)},ok:0,w:'',e:'',f});hoja()};
const IH={V:'✓',A:'!',R:'✕','?':'–'},DC=[['comprar','La compro'],['esperar','Espero'],['no','La descarto']],usd=x=>'US$ '+x.toLocaleString('es-AR',{maximumFractionDigits:x<100?2:0,minimumFractionDigits:x<100?2:0,useGrouping:'always'});
const celda=(c,x,me)=>`<td style="--c:${C[c]||C['?']}"${me?' class="me"':''}>${c&&c!=='?'?`<i aria-hidden="true">${IH[c]}</i>`:''}${esc(x)}</td>`,nomC=d=>esc(d.n.replace(/ \(.*/,''));
const cabH=(x,b)=>`<div class="ct"><span>${x}</span><button class="at" data-te="${b[0]}">← ${b[1]}</button><button data-te="cx" aria-label="Cerrar">✕</button></div>`;
const hoja=()=>{const t=test(td);if(!t)return sigue();const v=estado(td,t),x=conclu(td,t),L=o.cam(td),S=siete(t),z=t.z,k=o.k(td),px=P.precioUSD?P.precioUSD(k):null,pe=pesa(td),W=pesaW(td),m=o.mirar(td,px),n=dudas(t).length,u=S[NP-1],dia=(z&&z.f)||t.f,N=o.filas(td),li=l=>`<ul>${l.map(y=>`<li>${y}</li>`).join('')}</ul>`,s=sig();
 const ayer=z&&z.n&&z.n.length===N.length&&dia<hoyA()?`<details class="m"${(diarioDe(td)||{}).toca?' open':''}><summary><span>Ese día y hoy</span></summary><div class="scr"><table><thead><tr><th></th><th class="me">${fe(dia)}</th><th>Hoy</th></tr></thead><tbody>${z.px&&px?`<tr><th scope="row">Precio del CEDEAR</th><td class="me">${usd(z.px)}</td><td>${usd(px)}</td></tr>`:''}${N.map((r,i)=>`<tr><th scope="row">${r[0]}</th>${celda(z.n[i][0],z.n[i][1],1)}${celda(r[1],r[2])}</tr>`).join('')}</tbody></table></div></details>`:'';
 const sigueD={comprar:[bot('simular','🧪 Simular cuánto comprar','te full'),'Ahí ves cómo te queda repartida la plata y la sumás a tus compras planeadas.'],esperar:[bot('precio','🎯 Poner a qué precio la querés','te full'),'La app te avisa cuando llegue.'],tengo:[bot('precio','📈 Ver su precio','te full'),'Ya la compraste: la seguís en Mis inversiones.'],R:t.e==='no'?['','Salió de Siguiendo. Lo que anotaste queda guardado.']:null}[v];
 $('card').innerHTML=`${cabH('Tu hoja',['ficha','La ficha'])}<article class="hj"><header><h2 id="dn" tabindex="-1">${esc(td.n)}</h2><p>${z?`Análisis del ${fe(dia)}${z.px?`, con el CEDEAR a ${usd(z.px)}`:''}`:`La estudiaste el ${fe(dia)}, con las preguntas de antes`}</p></header>
<p class="con" style="--c:${C[x.c]}">${x.t}</p><p class="su">${x.m}</p>${z?'':`<div class="pil"><button class="bt go" data-te="otra">Recorrer el camino nuevo →</button></div>`}${bloqueD()}${ayer}
<h4>Pregunta por pregunta</h4>${L.map((p,j)=>{const no=j===NP-1&&u===0,[c,q,r]=p.h,cc=no?'R':j===NP-1&&u===1?'?':c;return`<button class="fl" data-te="g${j}"><b style="--c:${C[cc]}">${IH[cc]}</b><strong>${q}</strong><u>›</u><small>${j<NP-1?r:no?'Dijiste que no podrías esperar.':u===1?'Falta que lo contestes.':r}${j<NP-1&&S[j]!==2?` <em>${S[j]===0?'Lo marcaste en contra.':'Te quedó una duda.'}</em>`:''}</small></button>`}).join('')}<div class="fl"><b style="--c:${C[!pe?'?':W>=TOPE?'A':'V']}">${IH[!pe?'?':W>=TOPE?'A':'V']}</b><strong>Cuánto te pesa</strong><u></u><small>${!pe?'Cargá tus inversiones para verlo.':W>=TOPE?`${pe.f>pe.p?`Con lo que planeaste, sería el ${Math.round(pe.f)}`:`Ya es el ${Math.round(pe.p)}`}% de lo tuyo. Es mucho en una sola.`:pe.p>=.5?`Hoy es el ${Math.round(pe.p)}% de lo tuyo.`:'Hoy no la tenés.'}</small></div>
${n?`<div class="ac" style="margin:12px 0 0">${bot('cped',`📋 Copiar ${n>1?'mis dudas':'mi duda'} para Claude`,'te full')}</div>`:''}
<h4>Volver a mirarla si</h4>${li(m.si)}<h4>Qué mirar en el próximo balance</h4>${li(m.que.map(([a,b])=>a+(b?` <span style="color:var(--r)">Mala señal: ${b}</span>`:'')))}
<h4 id="hd">Tu decisión</h4><div class="tr3" role="group" aria-labelledby="hd">${DC.map(([a,b])=>`<button class="bt" data-te="${a}" aria-pressed="${t.e===a}">${b}</button>`).join('')}</div>${sigueD?`${sigueD[0]?`<div class="ac" style="margin:0 0 6px">${sigueD[0]}</div>`:''}<p class="nt" style="padding-top:0">${sigueD[1]}</p>`:''}
<label class="mu" for="pq">¿Por qué? Una frase alcanza. Es lo que vas a leer dentro de unos años.</label><textarea id="pq" maxlength="300" placeholder="Por ejemplo: me gusta, pero espero el próximo balance.">${esc(t.w||'')}</textarea></article>
<div class="pil"><button class="bt go" data-te="ccmp">Comparar con otras →</button><div class="do2">${z?'<button class="bt" data-te="otra">Repasar el camino</button>':''}${s?`<button class="bt" data-te="sig">Sigue ${nomC(s)} →</button>`:''}</div></div>
${bita()}<details class="m"><summary><span>🔎 Estudiarla más a fondo</span><u style="--c:var(--soft)">${resu(t)}</u></summary><p class="nt" style="padding-top:0">Es opcional. Conviene si vas a poner una parte grande de tu plata.</p><div class="ac">${bot('estudio','Abrir los 9 puntos','full')}</div></details>
<p class="mu">Los números los calcula la app y lo escrito es de Claude, con datos oficiales. Puede tener errores: en cada pregunta está de dónde sale. La regla es la misma para todas. No es una recomendación.</p>`;
 const q=$('pq'),g=()=>{clearTimeout(tt);const w=q.value.trim().slice(0,300),a=test(td);if(a&&a.w!==w)P.guardarTest(K(),{...a,w,ok:w?1:0})};q.oninput=()=>{clearTimeout(tt);tt=setTimeout(g,800)};q.onchange=g;arriba()};
// Comparar: los mismos renglones para todas. Primero las que ya estudiaste; si faltan, las mejores de su mismo grupo
let cq=[];
const comparaC=()=>{const vis2=D.filter(d=>d!==td),est2=vis2.filter(d=>test(d)&&estado(d,test(d))!=='R'),gr=orden(vis2.filter(d=>o.grupo(d)===o.grupo(td)),o.mejor);if(!cq.length||cq.includes(td))cq=[...new Set([...est2.filter(d=>o.grupo(d)===o.grupo(td)),...gr.slice(0,2),...est2])].slice(0,2);
 const T=[td,...cq],F=T.map(d=>o.filas(d));
 $('card').innerHTML=`${cabH('Comparar',['chj','Tu hoja'])}<article class="hj"><h2 id="dn" tabindex="-1" style="font-size:21px;margin-bottom:4px">Las mismas preguntas para todas</h2><p class="su">Así ves cuál es mejor en cada cosa, sin acordarte de nada.</p><div class="scr"><table><thead><tr><th></th>${T.map((d,i)=>`<th${i?'':' class="me"'}>${nomC(d)}</th>`).join('')}</tr></thead><tbody>${F[0].map((r,i)=>`<tr><th scope="row">${r[0]}</th>${F.map((l,j)=>celda(l[i][1],l[i][2],!j)).join('')}</tr>`).join('')}</tbody></table></div>
<label class="mu" for="cq" style="display:block;margin-top:12px">Cambiar la última por</label><select id="cq" style="width:100%;margin-top:6px"><option value="">Elegí otra empresa</option>${[...vis2].sort((a,b)=>a.n.localeCompare(b.n)).map(d=>`<option value="${esc(d.t)}">${esc(d.n)}</option>`).join('')}</select>
<h4>En una frase</h4>${T.map(d=>{const t=test(d),x=t?conclu(d,t):numC(d);return`<p style="margin:0 0 8px"><b>${nomC(d)}:</b> <span style="color:${C[x.c]}">${corto(x.t).replace(/^./,z=>z.toLowerCase())}.</span></p>`}).join('')}<p class="mu">Donde dice falta, no tenemos el dato. Entre rubros distintos, lo que le queda de cada venta no se compara: una marca y un supermercado viven de otra forma.</p></article>`;
 $('cq').onchange=e=>{const d=D.find(y=>y.t===e.target.value);if(d&&!cq.slice(0,1).includes(d)){cq=[cq[0],d].filter(Boolean);comparaC()}};arriba()};
const pedidoC=()=>{const t=test(td),L=o.cam(td),x=h=>h.replace(/<[^>]+>/g,'');return`Ayudame a resolver mis dudas sobre ${o.pide(td)}. Usá solo fuentes oficiales: su último balance, su página para inversores o un organismo oficial.\n\n${dudas(t).map(j=>`- ${L[j].t} La app dice: "${x(L[j].a)}"${x(L[j].h[2]).startsWith(x(L[j].a))?x(L[j].h[2]).slice(x(L[j].a).length):' '+x(L[j].h[2])}`).join('\n')}\n\nExplicame cada una simple y corto, con el número, la fecha y de dónde sale. Separá hechos de opiniones y avisame si algo no lo encontrás. No me digas si comprarla.`};
// Paso 2, primera parte: leer su ficha. Al final, un solo botón que sigue con las preguntas
const leer=()=>{const N=o.preg.length,m=medio(td);$('card').innerHTML=cab('Paso 2 de 3 · Conocerla')+`${o.ficha(td)}<div class="ac" style="margin-top:14px"><button class="sg te full go" data-te="abrir" data-d="${esc(td.t)}">${m?`Seguir las preguntas · ${m.length+1} de ${N}`:`Seguir: ${N} preguntas`} →</button></div>`;$('dl').scrollTop=0};
const B2=(x,n)=>`<button data-te="${x}">${n}</button>`;
const sig=()=>{const l=o.vis(),i=l.indexOf(td);return i<0?null:[...l.slice(i+1),...l.slice(0,i)].find(d=>!test(d))};
const pedido=todo=>{const t=tv(td),l=x=>o.preg.map((p,i)=>t.r[i]===x?'- '+Q(p)+(t.q&&t.q[i]?' Anoté: '+t.q[i]:''):'').filter(Boolean).join('\n'),dudas=!todo&&t.r.includes(1);
 return`${dudas?'Ayudame a resolver mis dudas sobre':'Estudiá a fondo a'} ${o.pide(td)}.\n${l(1)?`\nNo sé:\n${l(1)}\n`:''}${l(0)||rojas(td).length?`\nEn contra:\n${[l(0),...rojas(td).map(x=>'- '+x)].filter(Boolean).join('\n')}\n`:''}${t.ok&&t.w?`\nLo acepté porque: ${t.w}\n`:''}${t.n?`\nMi nota (qué me haría venderla): ${t.n}\n`:''}\n${dudas?'Contestame cada una con un sí o un no, el motivo en una frase y de dónde sale.':o.guia}`};
$('card').addEventListener('click',async ev=>{const b=ev.target.closest('[data-te]');if(!b)return;const x=b.dataset.te;
 if(/^(otra|dv\d|p\d\d|vq|nota|copiar4|g\d|chj|ccmp|cped)$/.test(x)&&!test(td))return o.open(td.t); // se borró desde otra pestaña o se reemplazaron los datos: vuelve a la ficha
 if(x==='abrir'){td=D.find(d=>d.t===b.dataset.d);test(td)?ir():sigue()}
 else if(x==='cx')$('dl').close();
 else if(x==='cseg'||x==='c1'||x==='c0'){tr[ti]=x==='c1'?2:x==='c0'?0:tr[ti]===1?1:2;pasaC()}
 else if(x==='cdud'){tr[ti]=tr[ti]===1?2:1;b.setAttribute('aria-pressed',tr[ti]===1);b.textContent=tr[ti]===1?'✓ Duda anotada':'Me queda una duda'}
 else if(x==='ceje'){const e=$('ej'),ya=e.firstChild;e.innerHTML=ya?'':`<p class="ej"><b>Con un ejemplo</b>${o.cam(td)[ti].e}</p>`;b.textContent=ya?'Dame un ejemplo':'Cerrar el ejemplo';if(!ya)e.scrollIntoView({block:'center',behavior:poco()?'auto':'smooth'})}
 else if(x==='cant'){if(uno)hoja();else if(ti){ti--;para()}else o.open(td.t)}
 else if(/^g\d$/.test(x)){tr=[...siete(test(td))];ti=+x[1];uno=1;para()}
 else if(x==='chj')hoja();
 else if(x==='ccmp'){cq=[];comparaC()}
 else if(x==='cped')copiado(b,pedidoC())
 else if(x==='leer'){td=D.find(d=>d.t===b.dataset.d);leer()}
 else if(x==='p2'||x==='p3'){if(b.dataset.d)td=D.find(d=>d.t===b.dataset.d);x==='p3'?paso3():test(td)?paso2():sigue()}
 else if(x==='pasa'){const l=pasan(D.find(d=>d.t===b.dataset.d));o.setVis(l);o.open(l[0].t)}
 else if(x==='estudio')indice();
 else if(/^e\d$/.test(x)){ei=+x[1];pasoE()}
 else if(x==='eatras'){notaE();ei--;pasoE()}
 else if(/^v\d$/.test(x)){const v=+x[1];if(v!==1&&!$('en').value.trim()){$('en').placeholder='Escribí qué encontraste: en 6 meses vas a querer saber por qué contestaste esto';$('en').focus();return}notaE(v);if(ei<o.est.length-1){ei++;pasoE()}else indice()}
 else if(x==='dv1'||x==='dv0'){P.revisar(K(),x==='dv1');cand();ir();if(x==='dv0'){if(CM)x0();else $('card').querySelector('.nx').insertAdjacentHTML('beforebegin','<p class="nt">Entonces repetí las preguntas: puede cambiar lo que conviene hacer.</p>')}}
 else if(x==='otra'){const t=test(td);if(t.e==='no'&&!CM){guardar({e:''});ir()}else x0()}
 else if(x==='sig'){td=sig();sigue()}
 else if(x==='atras'){salvar();ti--;pregunta()}
 else if(/^q\d$/.test(x)){const t=tv(td);tr=[...t.r];tq=[...(t.q||VQ())];ti=+x[1];uno=1;pregunta()}
 else if(x==='vq'){salvar();ir()}
 else if(x==='nota'){const e=$('nh');if(!e.value.trim()){e.focus();return}P.anotarEn(K(),e.value);ir();$('hs').open=true;$('hs').scrollIntoView({block:'nearest'})}
 else if(x==='copiar4')copiado(b,PIDE+texto(td))
 else if(/^r\d$/.test(x)){clearTimeout(tt);tq[ti]=$('pn').value.trim().slice(0,300);
  if(uno){const t=tv(td),r=[...t.r],v=+x[1];r[ti]=v;guardar({r,q:[...tq],...(v===0&&t.r[ti]!==0?{ok:0,w:''}:{})});ir()}
  else{tr[ti]=+x[1];const va=tr.slice(0,ti+1),fin=ti===o.preg.length-1||fuera(va);if(!fin){if(!test(td))anotar(tr.slice(0,Math.max(ti+1,Math.min(tr.length,o.preg.length-1))),tq);else P.guardarTest(K(),{...test(td),q:[...tq]});ti++;pregunta()}
   else{guardar({r:o.preg.map((p,j)=>tr[j]??1),q:[...tq],ok:0,w:'',e:'',f:hoyA()});ir()}}}
 else if(/^p\d\d$/.test(x)){const r=[...test(td).r];r[+x[2]]=+x[1];guardar({r,...(x[1]==='0'?{ok:0,w:''}:{})});ir()}
 else if(x==='acepto'){b.closest('.ac').outerHTML=`<p class="lt" style="--c:var(--ink)">¿Por qué lo aceptás?</p><input id="mo" maxlength="160" style="width:100%;margin:6px 0 10px" aria-label="Por qué lo aceptás" placeholder="En una frase"><div class="ac"><button class="sg te full" data-te="motivo">Guardar</button></div>`;$('mo').focus()}
 else if(x==='motivo'){const w=$('mo').value.trim();if(!w){$('mo').placeholder='Si no encontrás un motivo, mejor descartala';$('mo').focus();return}guardar({ok:1,w});ir()}
 else if(x==='no'||x==='comprar'||x==='esperar'){if(x==='esperar'&&!P.seguirDesde(o.k(td),o.nom(td))){b.textContent='Ya seguís 40: sacá alguno';return}const q=$('pq'),w=q?q.value.trim().slice(0,300):null,t=test(td);clearTimeout(tt);guardar({e:CM&&t&&t.e===x?'':x,...(w==null?{}:{w,ok:w?1:0})});ir();if(CM&&$('hd'))$('hd').scrollIntoView({block:'start'})}
 else if(x==='precio'){P.seguirDesde(o.k(td),o.nom(td));$('dl').close();P.verPrecio(o.k(td))}
 else if(x==='simular'){if(!P.simularDesde(o.k(td),o.nom(td),o.ir,o.inf&&o.inf(td)))b.textContent='Primero cargá tus inversiones'}
 else if(x==='ficha')o.open(td.t);
 else if(x==='copiar'||x==='copiar3'||x==='ecop'||x==='ecop1'){if(x==='ecop1')notaE();const s=/^copiar/.test(x)?pedido(x==='copiar3'):pedE(x==='ecop'?o.est:[o.est[ei]]);copiado(b,s)}});
const verTest=t=>{o.open(t);td=D.find(d=>d.t===t);if(test(td))ir()};
window.verCandidatas=()=>{const el=$('can');if(!el)return;if($('dl').open)$('dl').close();cand();el.open=true;scrollTo(0,0)};
const x0=()=>{const t=tv(td);if(CM){tr=t.z?[...t.z.r]:[];ti=uno=0;return para()}tr=[...t.r];tq=[...(t.q||VQ())];ti=uno=0;pregunta()},sigue=()=>{const b=borr()[KD(td)];if(CM){tr=[...(medio(td)||[])].slice(0,NP-1).map(x=>x===2?2:1);ti=tr.length;uno=0;return para()}tr=[...(medio(td)||[])];tq=[...((b&&b.q)||VQ())];ti=tr.length;uno=0;pregunta()};
const refrescar=()=>document.querySelectorAll('#st [data-ps]').forEach(w=>w.innerHTML=adentro(w.dataset.ps));
// La ficha: tres renglones y un botón. Los números van dentro del primero
const pasan=d=>orden(D.filter(x=>x!==d&&o.pasa(x)&&!test(x)),o.mejor);
const ren=(n,c,s,t,oj)=>`<i style="--c:${C[c]}">${s||n}</i><span style="--c:${C[c]}"><b>${n}. ${(CM?['Los números','El camino','Tu conclusión']:['Los números','Conocerla','Decidir'])[n-1]}</b><small>${t}</small>${(oj||[]).map(x=>`<small class="oj">⚠ ${x}</small>`).join('')}</span>`;
const tres=(d,nums)=>{const e=o.eleg(d),pasa=e.c==='V',j=o.ojo(d),f=o.falta(d,P&&P.guardarTest&&test(d)),S={V:'✓',A:'!',R:'✕'};
 const uno=a=>`<details${a?' open':''}><summary class="ps">${ren(1,e.c,S[e.c],esc(e.t),pasa?[j.length&&'Ojo: '+junta(j),f.length&&'Falta saber: '+junta(f)].filter(Boolean):[])}</summary>${nums}</details>`;
 if(!P||!P.guardarTest)return uno(1)+(o.ficha?`<details><summary class="ps">${ren(2,'?','','Su ficha a 5 años')}</summary>${o.ficha(d)}</details>`:'');
 const t=test(d),v=t&&estado(d,t),m=medio(d),D0=esc(d.t),no=t?cortas(t,0):[],ns=t?cortas(t,1):[],N=o.preg.length,B=(x,n,c)=>`<button class="sg te full ${c||''}" data-te="${x}" data-d="${D0}">${n}</button>`;
 if(CM){const n=t?dudas(t):[],nq=l=>junta(l.map(i=>['de qué vive','qué tan fuerte es','si aguanta un mal año','quién la maneja','qué la puede romper','si está cara'][i])),ps=!t&&!m&&e.c==='R'?pasan(d):[],x=t&&conclu(d,t);
  const r2=ren(2,...(!t?m?['A','',`Vas por la ${m.length+1} de ${NP}`]:['?','','Siete preguntas, ya contestadas']:n.length?['A','!',`Te ${n.length>1?`quedaron ${n.length} dudas`:'quedó una duda'}: ${nq(n)}`]:['V','✓','Lo recorriste entero'])),r3=ren(3,...(!t?['?','','La hoja para comparar y volver a leer']:t.e?[EST[v][1],IH[EST[v][1]],esc(EST[v][0])]:[x.c,IH[x.c],corto(x.t)]));
  return uno()+`<details><summary class="ps">${r2}</summary>${o.ficha(d)}</details><button class="ps" data-te="p3" data-d="${D0}">${r3}›</button><div class="ac p3">${ps.length?B('pasa','Ver una que sí pasó','go'):''}${B('abrir',t?'Ver tu hoja →':m?`Seguir donde quedé: ${m.length+1} de ${NP} →`:ps.length?'Estudiar igual a esta':'Empezar el camino →',ps.length?'':'go')}</div>`}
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
return{repinta:()=>{if(td&&$('dl').open&&$('card').querySelector('.cm'))para()},paso,tres,cand,mira,star,clic,sigue:()=>{cand();estrellas()},precio:d=>o.est[7].h(d)};
}
