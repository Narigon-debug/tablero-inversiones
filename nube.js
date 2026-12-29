// Copia privada: lo mismo en todos tus aparatos. Va cifrada a un repositorio privado de GitHub, que solo abre la clave que cargás vos.
// La clave y la llave del cifrado quedan en cada aparato (nube5). Nunca van en el link personal, en la planilla ni en este repositorio, que es público.
/* ---------- Juntar: qué cambió cada aparato desde la última vez que estuvieron iguales ---------- */
const Juntar=(()=>{
const orden=x=>Array.isArray(x)?x.map(orden):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,orden(x[k])])):x;
const fir=x=>x===undefined?'':JSON.stringify(orden(x)),ig=(a,b)=>fir(a)===fir(b);
// b: como estaba · l: acá · r: en la copia · g: si los dos lo cambiaron, ¿gana lo de acá? Entre borrar y corregir, gana corregir
const tres=(b,l,r,g)=>ig(l,r)||ig(l,b)?r:ig(r,b)?l:l===undefined?r:r===undefined?l:g?l:r;
const mapa=(b,l,r,f)=>{b=b||{};l=l||{};r=r||{};const o={};for(const k of new Set([...Object.keys(r),...Object.keys(l)])){const de=x=>Object.hasOwn(x,k)?x[k]:undefined,v=f(de(b),de(l),de(r));if(v!==undefined)o[k]=v}return o};
const lista=(b,l,r,g)=>{const m=a=>Object.fromEntries((a||[]).map(x=>['_'+x.id,x]));return Object.values(mapa(m(b),m(l),m(r),(x,y,z)=>tres(x,y,z,g)))};
const conj=(b,l,r,f=x=>x)=>{const B=new Set((b||[]).map(f)),L=new Set((l||[]).map(f)),R=new Set((r||[]).map(f));return[...(r||[]).filter(x=>L.has(f(x))||!B.has(f(x))),...(l||[]).filter(x=>!R.has(f(x))&&!B.has(f(x)))]};
const uno=(b,l,r,g)=>(l||r||[]).map((_,i)=>tres((b||[])[i],(l||[])[i],(r||[])[i],g)); // renglón por renglón
const porF=a=>a.map((x,i)=>[x,i]).sort((p,q)=>p[0].f<q[0].f?-1:p[0].f>q[0].f?1:p[1]-q[1]).map(x=>x[0]);
// Una ficha tocada en los dos: valen las respuestas del último, pero nada de lo escrito se pierde
const ficha=(b,l,r,g)=>{const s=tres(b,l,r,g);if(!l||!r||ig(l,r)||ig(l,b)||ig(r,b))return s;b=b||{};const o={...s,q:uno(b.q,l.q,r.q,g)};
 if(l.h||r.h)o.h=porF(conj(b.h,l.h,r.h,fir)).slice(-80);
 const i=l.i&&r.i?(()=>{const p=x=>x&&x.r.map((v,j)=>[v,x.n[j]]),u=uno(p(b.i),p(l.i),p(r.i),g);return{...(g?l.i:r.i),r:u.map(x=>x[0]),n:u.map(x=>x[1])}})():tres(b.i,l.i,r.i,g);
 if(i)o.i=i;else delete o.i;return o};
const historia=(l,r)=>{const F={};for(const x of[...(l.fotos||[]),...(r.fotos||[])])if(!F[x.m]||x.f>=F[x.m].f)F[x.m]=x;const v=new Set();
 return{fotos:Object.values(F).sort((a,b)=>a.m<b.m?-1:1),mov:porF([...(r.mov||[]),...(l.mov||[])].filter(x=>{const k=fir(x);return!v.has(k)&&v.add(k)}))}};
const juntar=(b,l,r,g)=>{b=b||{};const m=k=>mapa(b[k],l[k],r[k],(x,y,z)=>tres(x,y,z,g)),t=k=>tres(b[k],l[k],r[k],g),O=tres({a:b.obj,b:b.objI},{a:l.obj,b:l.objI},{a:r.obj,b:r.objI},g);
 return{...r,...l,ops:lista(b.ops,l.ops,r.ops,g),cash:lista(b.cash,l.cash,r.cash,g),plan:lista(b.plan,l.plan,r.plan,g),cats:m('cats'),metas:m('metas'),sigoN:m('sigoN'),obj:O.a,objI:O.b,bot:t('bot'),hist:historia(l.hist||{},r.hist||{}),
  sigo:conj(b.sigo,l.sigo,r.sigo),dest:conj(b.dest,l.dest,r.dest),pend:conj(b.pend,l.pend,r.pend),nots:conj(b.nots,l.nots,r.nots),orden:tres(b.orden||[],l.orden||[],r.orden||[],g),ver:m('ver'),fic:m('fic'),tests:mapa(b.tests,l.tests,r.tests,(x,y,z)=>ficha(x,y,z,g)),borr:mapa(b.borr,l.borr,r.borr,(x,y,z)=>ficha(x,y,z,g))}};
// Primera vez que se conecta un aparato que ya tenía algo: la plata sale de la copia; lo demás se suma
const primera=(l,r)=>{const fe=t=>(t&&t.h&&t.h.length?t.h[t.h.length-1].f:'')||(t&&t.f)||'',o=juntar({ops:l.ops,cash:l.cash,plan:l.plan,cats:l.cats,obj:l.obj,objI:l.objI},l,r,false);
 o.bot=r.bot||l.bot;o.orden=(r.orden||[]).length?r.orden:l.orden||[];o.tests=mapa({},l.tests,r.tests,(x,y,z)=>ficha(x,y,z,!!y&&!!z&&fe(y)>fe(z)));return o};
const clave=o=>[o.k,o.tipo,o.fecha,o.q,o.precio].join('|'),nuevas=(l,r)=>{const I=new Set(r.ops.flatMap(o=>[o.id,clave(o)]));return l.ops.filter(o=>!I.has(o.id)&&!I.has(clave(o)))};
return{juntar,primera,nuevas,ig,fir}})();
/* ---------- Código QR (ISO 18004, modo byte, corrección M, versiones 1 a 20) ---------- */
const QR=(()=>{
const EC=[0,10,16,26,18,24,16,18,22,22,26,30,22,22,24,24,28,28,26,26,26],NB=[0,1,1,1,2,2,4,4,4,5,5,5,8,9,9,10,10,11,13,14,16];
const crudo=v=>{let r=(16*v+128)*v+64;if(v>1){const n=(v/7|0)+2;r-=(25*n-10)*n-55;if(v>6)r-=36}return r>>3},util=v=>crudo(v)-EC[v]*NB[v];
const mul=(x,y)=>{let z=0;for(let i=7;i>=0;i--){z=(z<<1)^((z>>7)*0x11D);z^=((y>>i)&1)*x}return z};
const divisor=n=>{const r=Array(n).fill(0);r[n-1]=1;let q=1;for(let i=0;i<n;i++){for(let j=0;j<n;j++){r[j]=mul(r[j],q);if(j+1<n)r[j]^=r[j+1]}q=mul(q,2)}return r};
const resto=(d,g)=>{const r=g.map(()=>0);for(const b of d){const f=b^r.shift();r.push(0);g.forEach((c,i)=>r[i]^=mul(c,f))}return r};
const mask=[(x,y)=>(x+y)%2,(x,y)=>y%2,x=>x%3,(x,y)=>(x+y)%3,(x,y)=>((x/3|0)+(y/2|0))%2,(x,y)=>x*y%2+x*y%3,(x,y)=>(x*y%2+x*y%3)%2,(x,y)=>((x+y)%2+x*y%3)%2];
const hacer=(txt,fija)=>{const D=[...new TextEncoder().encode(txt)];let v=1;while(v<21&&4+(v<10?8:16)+D.length*8>util(v)*8)v++;if(v>20)throw Error('Muy largo');
 const bits=[],pon=(x,n)=>{for(let i=n-1;i>=0;i--)bits.push(x>>>i&1)},cap=util(v)*8;pon(4,4);pon(D.length,v<10?8:16);D.forEach(b=>pon(b,8));pon(0,Math.min(4,cap-bits.length));pon(0,(8-bits.length%8)%8);for(let p=0xEC;bits.length<cap;p^=0xEC^0x11)pon(p,8);
 const cw=[];bits.forEach((b,i)=>cw[i>>3]=(cw[i>>3]||0)<<1|b);
 const nb=NB[v],ec=EC[v],tot=crudo(v),cortos=nb-tot%nb,lc=tot/nb|0,g=divisor(ec),B=[];for(let i=0,k=0;i<nb;i++){const d=cw.slice(k,k+lc-ec+(i<cortos?0:1));k+=d.length;const e=resto(d,g);if(i<cortos)d.push(null);B.push([...d,...e])}
 const all=[];for(let i=0;i<B[0].length;i++)B.forEach(b=>{if(b[i]!=null)all.push(b[i])});
 const n=v*4+17,M=Array.from({length:n},()=>Array(n).fill(0)),F=Array.from({length:n},()=>Array(n).fill(false)),set=(x,y,d)=>{M[y][x]=d?1:0;F[y][x]=true};
 for(let i=0;i<n;i++){set(6,i,i%2===0);set(i,6,i%2===0)}
 for(const[cx,cy]of[[3,3],[n-4,3],[3,n-4]])for(let dy=-4;dy<=4;dy++)for(let dx=-4;dx<=4;dx++){const d=Math.max(Math.abs(dx),Math.abs(dy)),x=cx+dx,y=cy+dy;if(x>=0&&x<n&&y>=0&&y<n)set(x,y,d!==2&&d!==4)}
 const al=[];if(v>1){const na=(v/7|0)+2,st=Math.ceil((n-13)/(na*2-2))*2;al.push(6);for(let p=n-7;al.length<na;p-=st)al.splice(1,0,p)}
 al.forEach((a,i)=>al.forEach((b,j)=>{if((i===0&&j===0)||(i===0&&j===al.length-1)||(i===al.length-1&&j===0))return;for(let dy=-2;dy<=2;dy++)for(let dx=-2;dx<=2;dx++)set(a+dx,b+dy,Math.max(Math.abs(dx),Math.abs(dy))!==1)}));
 const formato=m=>{let r=m;for(let i=0;i<10;i++)r=(r<<1)^((r>>9)*0x537);const b=(m<<10|r)^0x5412,g=i=>b>>i&1;for(let i=0;i<=5;i++)set(8,i,g(i));set(8,7,g(6));set(8,8,g(7));set(7,8,g(8));for(let i=9;i<15;i++)set(14-i,8,g(i));for(let i=0;i<8;i++)set(n-1-i,8,g(i));for(let i=8;i<15;i++)set(8,n-15+i,g(i));set(8,n-8,1)}; // nivel M = 00
 formato(0);if(v>6){let r=v;for(let i=0;i<12;i++)r=(r<<1)^((r>>11)*0x1F25);const b=v<<12|r;for(let i=0;i<18;i++){const a=n-11+i%3,c=i/3|0;set(a,c,b>>i&1);set(c,a,b>>i&1)}}
 let i=0;for(let der=n-1;der>=1;der-=2){if(der===6)der=5;for(let k=0;k<n;k++)for(let j=0;j<2;j++){const x=der-j,y=((der+1)&2)===0?n-1-k:k;if(!F[y][x]&&i<all.length*8){M[y][x]=all[i>>3]>>(7-(i&7))&1;i++}}}
 const ap=m=>{for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(!F[y][x]&&mask[m](x,y)===0)M[y][x]^=1};
 const pena=()=>{let p=0,osc=0;const linea=f=>{for(let a=0;a<n;a++){let c=-1,q=0,s='';for(let b=0;b<n;b++){const z=f(a,b);s+=z;if(z===c){q++;if(q===5)p+=3;else if(q>5)p++}else{c=z;q=1}}for(let b=0;b+11<=n;b++){const t=s.substr(b,11);if(t==='10111010000'||t==='00001011101')p+=40}}};linea((a,b)=>M[a][b]);linea((a,b)=>M[b][a]);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){osc+=M[y][x];if(x<n-1&&y<n-1&&M[y][x]===M[y][x+1]&&M[y][x]===M[y+1][x]&&M[y][x]===M[y+1][x+1])p+=3}return p+Math.floor(Math.abs(osc*20-n*n*10)/(n*n))*10};
 let mejor=fija??-1;if(mejor<0){let mp=1/0;for(let m=0;m<8;m++){ap(m);formato(m);const p=pena();if(p<mp){mp=p;mejor=m}ap(m)}}
 ap(mejor);formato(mejor);return M};
const svg=txt=>{const M=hacer(txt),n=M.length+8;return`<svg viewBox="0 0 ${n} ${n}" role="img" aria-label="Código para conectar otro aparato" shape-rendering="crispEdges" style="width:100%;max-width:300px;display:block;background:#fff;border-radius:10px"><path fill="#000" d="${M.map((f,y)=>f.map((c,x)=>c?`M${x+4} ${y+4}h1v1h-1z`:'').join('')).join('')}"/></svg>`};
return{hacer,svg}})();
/* ---------- La copia: bajar, juntar, subir ---------- */
const Nube=(()=>{
const REPO='https://api.github.com/repos/Narigon-debug/tablero-datos',ARCH=REPO+'/contents/datos.json',VER=5; // VER: subirlo si cambia la forma de los datos; un aparato con la página vieja deja de escribir. 2 (29/12/2026): orden de los precios y qué noticias y agenda ver. 3 (29/12/2026): fichas completadas con Claude. 4 (29/12/2026): las siete respuestas de la hoja (tests[k].z). 5 (29/12/2026): simulaciones (plan[].s) y el balance que esperás (tests[k].z.b)
const b64=u=>{let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode(...u.subarray(i,i+8192));return btoa(s)},de64=s=>Uint8Array.from(atob(s.replace(/\s/g,'').replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0)),url64=u=>b64(u).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const falla=t=>Object.assign(Error(t),{nube:t}),AD=new TextEncoder().encode('tablero');
const llave=k=>crypto.subtle.importKey('raw',de64(k),'AES-GCM',false,['encrypt','decrypt']);
const cifrar=async(k,o)=>{const iv=crypto.getRandomValues(new Uint8Array(12)),d=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:AD},await llave(k),new TextEncoder().encode(JSON.stringify(o)));return JSON.stringify({v:1,iv:b64(iv),d:b64(new Uint8Array(d))})};
const descifrar=async(k,t)=>{let j;try{j=JSON.parse(t);return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:de64(j.iv),additionalData:AD},await llave(k),de64(j.d))))}catch(e){throw falla('llave')}};
/* Para el bot: solo la lista de empresas con 🔔, en un archivo aparte. Su llave sale de la principal en un solo sentido (HMAC): con el código del bot se abre esa lista, no tu copia.
   Se escribe con el formato de scripts/avisos.py (cifrar), que es lo que el bot sabe leer. */
const ANOT=REPO+'/contents/noticias.json',bytes=s=>new TextEncoder().encode(s),une=(...a)=>{const r=new Uint8Array(a.reduce((n,x)=>n+x.length,0));let i=0;for(const x of a){r.set(x,i);i+=x.length}return r};
const hm=async(k,d)=>new Uint8Array(await crypto.subtle.sign('HMAC',await crypto.subtle.importKey('raw',k,{name:'HMAC',hash:'SHA-256'},false,['sign']),d)),llaveBot=async k=>url64(await hm(de64(k),bytes('noticias')));
const cifrarBot=async(k,x)=>{const K=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes('avisos|'+k))),n=crypto.getRandomValues(new Uint8Array(16)),t=bytes(JSON.stringify(x)),d=new Uint8Array(Math.ceil(t.length/512)*512).fill(32);d.set(t);
 for(let i=0;i*32<d.length;i++){const f=await hm(K,une(n,new Uint8Array([0,0,i>>>8&255,i&255])));for(let j=0;j<32;j++)d[i*32+j]^=f[j]}
 return b64(une(n,await hm(K,une(bytes('mac'),n,d)),d))};
let o,est={t:'',h:0},viejo=0,tm=0,tmax=0,andando=null,otra=false,atras=false;
const nb=()=>{try{return JSON.parse(localStorage.getItem('nube5'))}catch(e){return null}},guardaN=x=>o.SV('nube5',x),decir=t=>{est={t,h:t==='ok'?Date.now():est.h};o.estado()};
const pedir=async(t,url,op={})=>{const c=new AbortController(),x=setTimeout(()=>c.abort(),15000);let r;try{r=await fetch(url,{cache:'no-store',...op,signal:c.signal,headers:{Authorization:'Bearer '+t,Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',...op.headers}});r.cuerpo=r.status===304||r.status===204?'':await r.text()}catch(e){throw falla('red')}finally{clearTimeout(x)}
 if(r.status===401)throw falla('clave');if(r.status===429||(r.status===403&&(r.headers.get('x-ratelimit-remaining')==='0'||r.headers.get('retry-after'))))throw falla('espera');if(r.status===403)throw falla('permiso');if(r.status>=500)throw falla('red');return r};
const js=r=>{try{return JSON.parse(r.cuerpo)}catch(e){throw falla('red')}};
const lugar=async t=>{const r=await pedir(t,REPO);if(r.status!==200)throw falla('acceso');if(js(r).private!==true)throw falla('publico')};
// null: todavía no hay copia · {igual}: sin cambios desde la última vez
const bajar=async(N,et)=>{const r=await pedir(N.t,ARCH+'?ref=main',et?{headers:{'If-None-Match':et}}:{});if(r.status===304)return{igual:1};
 if(r.status===404){await lugar(N.t);return null}if(r.status!==200)throw falla('red');const j=js(r);let c=j.content;
 if(j.encoding==='none'||(!c&&j.size)){const q=await pedir(N.t,ARCH+'?ref=main',{headers:{Accept:'application/vnd.github.raw+json'}});if(q.status!==200)throw falla('red');c=q.cuerpo}else c=new TextDecoder().decode(de64(c||''));
 if(!N.k)return{sinllave:1,sha:j.sha};const x=await descifrar(N.k,c);if(!x||!x.st||typeof x.st!=='object')throw falla('llave');if(x.ver>VER)throw falla('version');return{st:o.validar(x.st),n:x.n||0,mod:x.mod||0,sha:j.sha,et:r.headers.get('etag')||''}};
const subir=async(N,st,sha,n,mod)=>{const body=JSON.stringify({message:'Copia',branch:'main',content:b64(new TextEncoder().encode(await cifrar(N.k,{ver:VER,n,mod,st}))),...(sha?{sha}:{})}),r=await pedir(N.t,ARCH,{method:'PUT',headers:{'Content-Type':'application/json'},body,keepalive:document.hidden&&body.length<6e4});
 if(r.status===409||r.status===422)return null;if(r.status===404){await lugar(N.t);throw falla('permiso')}if(r.status!==200&&r.status!==201)throw falla('red');const s=(js(r).content||{}).sha;if(!s)throw falla('red');return s};
// Le deja al bot la lista de empresas con 🔔, si se eligió que pase sola (paraBot). Si falla, prueba de nuevo en la próxima vuelta y no molesta: la copia ya está guardada
const avisarBot=async()=>{const L=o.paraBot&&o.paraBot(),N=nb();if(!L||!N)return;const s=[...L].sort().join();if(N.nt===s)return;const r=await pedir(N.t,ANOT+'?ref=main');if(r.status!==200&&r.status!==404)return;
 const p=await pedir(N.t,ANOT,{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:'Noticias',branch:'main',content:b64(bytes(await cifrarBot(await llaveBot(N.k),{k:L}))),...(r.status===200?{sha:js(r).sha}:{})})});
 const x=nb();if((p.status===200||p.status===201)&&x&&x.k===N.k)guardaN({...x,nt:s})};
// Una vuelta: base es como estaban las dos cuando fueron iguales por última vez. Va siempre de la mano con su sha y su número
const vuelta=async()=>{for(let i=0;i<6;i++){o.refrescar();let N=nb();if(!N)return;let base=o.LS('nube5b'),rem;
 if(!i&&base&&N.sha&&!atras&&!Juntar.ig(o.leer(),base))rem={st:base,n:N.n,mod:0,sha:N.sha,et:''}; // cambió solo acá: prueba subir directo
 else rem=await bajar(N,base?N.et:'');
 o.refrescar();N=nb();if(!N)return;base=o.LS('nube5b');const loc=o.leer();
 if(rem&&rem.igual)rem={st:base,n:N.n,mod:0,sha:N.sha,et:N.et};
 if(rem&&rem.n<(N.n||0)){viejo=viejo||Date.now();if(Date.now()-viejo<18e4){if(Juntar.ig(loc,base))return;await new Promise(r=>setTimeout(r,2000));continue}base=rem.st}else viejo=0; // contestó una copia atrasada: espera; si sigue así, vale lo de acá
 const m=!rem?loc:o.validar(Juntar.juntar(base||{},loc,rem.st,(N.mod||0)>=rem.mod)),cambia=!Juntar.ig(m,loc),puede=!cambia||!o.ocupado();
 if(cambia&&puede)o.poner(m);atras=!puede;
 const cerrar=(sha,n,et)=>{if(!puede)return;const x=nb();if(!x)return;o.SV('nube5b',m);if(!Juntar.ig(o.LS('nube5b'),m)){localStorage.removeItem('nube5b');sha=et=''}guardaN({...x,sha,n,et})}; // sin lugar para la base: la próxima vez se suma todo, no se borra nada
 if(rem&&Juntar.ig(m,rem.st)){if(rem.sha!==N.sha||rem.et!==N.et||cambia||!base)cerrar(rem.sha,rem.n,rem.et);return}
 decir('sube');const n=(rem?rem.n:N.n||0)+1,sha=await subir(N,m,rem&&rem.sha,n,Math.max(N.mod||0,rem?rem.mod:0));
 if(sha){cerrar(sha,n,'');return}
 await new Promise(r=>setTimeout(r,200+Math.random()*600*(i+1)))} // otro aparato guardó justo antes: baja, junta y prueba de nuevo
 throw falla('red')};
const vuelta2=async()=>{await vuelta();try{await avisarBot()}catch(e){if(!e.nube)console.error('Lista para el bot:',e)}};
const sinc=()=>{if(!nb())return Promise.resolve();if(andando){otra=true;return andando}clearTimeout(tm);tm=tmax=0;
 andando=(async()=>{try{do{otra=false;let t='ok';try{await(navigator.locks?navigator.locks.request('nube5',{signal:AbortSignal.timeout?AbortSignal.timeout(25000):undefined},vuelta2):vuelta2())}catch(e){if(!e.nube)console.error('Copia privada:',e);t=e.nube||'red'}if(nb())decir(t)}while(otra)}finally{andando=null}})();return andando};
const MALAS=['clave','acceso','permiso','llave','version','publico'];
const cambio=auto=>{const N=nb();if(!N||!o)return;if(!auto)guardaN({...N,mod:Date.now()});tmax=tmax||Date.now()+15000;clearTimeout(tm);tm=setTimeout(sinc,Math.max(0,Math.min(2500,tmax-Date.now())))};
// perdido: este aparato se quedó sin sus datos (no es lo mismo que haberlos borrado uno). Parte de cero y baja todo; nunca vacía a los demás
const empezar=x=>{o=x;let N=nb();if(N&&x.perdido){N={...N,sha:'',et:'',n:0,mod:0};o.SV('nube5b',x.nuevo);guardaN(N)}if(N){const b=o.LS('nube5b');if(b&&!Juntar.ig(o.leer(),b)&&x.pisado)guardaN({...N,mod:Date.now()});sinc()}
 let k=0;const v=()=>{if(nb()&&!document.hidden)sinc()};setInterval(()=>{if(!MALAS.includes(est.t)||++k%10===0)v()},45000); // con la clave mal, insiste menos
 setInterval(()=>{if(atras&&!document.hidden&&!o.ocupado())v()},2000);addEventListener('online',v);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)v();else if(tm)sinc()});addEventListener('pagehide',()=>{if(tm)sinc()})};
/* ---------- Conectar un aparato ---------- */
const PRE='github_pat_',codigo=()=>{const N=nb();return N?`c1.${N.t.slice(PRE.length)}.${N.k}`:''};
const codigoBot=async()=>{const N=nb();return N?`n1.${N.t.slice(PRE.length)}.${await llaveBot(N.k)}`:''}; // para el secreto APP_NOTICIAS
const leerCod=x=>{x=String(x).trim();const m=x.match(/c1\.([A-Za-z0-9_]{20,})\.([A-Za-z0-9_-]{43})(?![A-Za-z0-9_-])/);if(m)return{t:PRE+m[1],k:m[2]};if(/^github_pat_[A-Za-z0-9_]{20,}$/.test(x))return{t:x};if(/^(gh[a-z]_|[0-9a-f]{40}$)/.test(x))throw falla('abretodo');throw falla('codigo')};
// Devuelve {trajo:true} si había copia, {creada:true} si es el primero, {pendiente:true} si falta que vuelva la conexión, o null si dijo que no. preg.deNuevo: reemplaza una copia que ya nadie puede abrir
// De a uno: con dos toques seguidos, cada uno armaba su llave y la copia quedaba sin nadie que la abra
let enCurso=null;const conectar=(x,preg)=>enCurso||(enCurso=unir(x,preg).finally(()=>{enCurso=null}));
// Copia nueva desde acá. Si se corta la respuesta, la copia puede haber quedado igual: la llave no se tira, y sola prueba de nuevo
const crear=async(t,k,loc,prev,sha)=>{const N={t,k,n:0,mod:Date.now()};o.SV('nube5b',null);guardaN(N);
 if(sha){let s;try{s=await subir(N,loc,sha,1,N.mod)}catch(e){if(e.nube!=='red'){cortar();throw e}}if(s){o.SV('nube5b',loc);guardaN({...N,sha:s,n:1})}}
 await sinc();if(est.t==='red')await sinc();if(est.t==='ok')return{creada:true};const e=est.t;if(['red','espera'].includes(e))return{pendiente:true};if(!prev)cortar();throw falla(e==='llave'&&sha?'red':e)};
const unir=async(x,preg)=>{const c=leerCod(x);if(andando)await andando;const prev=nb();await lugar(c.t);const k=c.k||(prev&&prev.k),rem=await bajar({t:c.t,k});if(rem&&rem.sinllave&&!preg.deNuevo)throw falla('faltacodigo');
 o.refrescar();const loc=o.leer();if(rem&&rem.sinllave){if(!o.hay(loc))throw falla('vacio');return crear(c.t,url64(crypto.getRandomValues(new Uint8Array(32))),loc,null,rem.sha)}
 if(!rem){if(!o.hay(loc))throw falla('vacio');return crear(c.t,k||url64(crypto.getRandomValues(new Uint8Array(32))),loc,prev)}
 if(prev&&prev.k===k&&o.LS('nube5b')){guardaN({...prev,t:c.t});await sinc();if(MALAS.includes(est.t))throw falla(est.t);return{trajo:true}} // la misma copia con una clave nueva
 let m=rem.st,mod=rem.mod;if(o.hay(loc)){let N=Juntar.nuevas(loc,rem.st);if(!o.igual(loc,rem.st)&&!preg.usar(loc,rem.st)){if(!preg.reves(loc,rem.st))return null;m=o.validar(Juntar.primera(rem.st,loc));mod=Date.now();N=[]}else m=o.validar(Juntar.primera(loc,rem.st));if(N.length&&preg.sumar(N))m=o.validar({...m,ops:[...m.ops,...N]});o.SV('cartera5ant',loc)}
 o.poner(m);o.SV('nube5b',rem.st);guardaN({t:c.t,k,sha:rem.sha,n:rem.n,et:rem.et,mod});await sinc();return{trajo:true}};
const cortar=()=>{for(const k of['nube5','nube5b'])localStorage.removeItem(k);atras=false;est={t:'',h:0};o.estado()};
return{empezar,cambio,sinc,conectar,cortar,codigo,codigoBot,estado:()=>({...est,on:!!nb()}),_:{cifrar,descifrar,cifrarBot,llaveBot}}})();
if(typeof module!=='undefined')module.exports={Juntar,QR,Nube};
