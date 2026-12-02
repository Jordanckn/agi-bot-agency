// Onglet IT · Suivi des bugs : tickets ouverts par la surveillance, traités par le pôle IT (données via /incidents)
(function(){
const sec=document.querySelector('section[data-v="it"]');if(!sec)return;
const mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const css=mk("style");css.textContent=`
#itb{display:flex;flex-direction:column;gap:16px}#itb .card{padding:16px}#itb h3{margin:0 0 4px;font-size:15px}#itb .sub{margin:0 0 12px;font-size:12px;color:var(--dim)}
#itb .kp{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px}#itb .kp .card{padding:14px 16px}#itb .kp b{display:block;font-size:26px;font-weight:600;font-variant-numeric:tabular-nums}#itb .kp span{font-size:12px;color:var(--dim)}
#itb .kp .warn b{color:#ffb547}#itb .kp .crit b{color:#ff6b6b}
#itb .g2{display:grid;grid-template-columns:3fr 2fr;gap:16px}
#itb .bars{display:flex;align-items:flex-end;gap:6px;height:120px;padding-top:8px}#itb .bars .d{flex:1;display:flex;flex-direction:column-reverse;gap:2px;height:100%;position:relative;cursor:default}
#itb .bars .d i{display:block;border-radius:3px;min-height:0}#itb .bars .d i.ok{background:#4cc38a}#itb .bars .d i.pa{background:#ffb547}#itb .bars .d i.ko{background:#ff6b6b}
#itb .bars .d:hover::after{content:attr(data-tip);position:absolute;bottom:100%;left:50%;transform:translate(-50%,-6px);background:#0b0e15;border:1px solid #333b4f;border-radius:8px;padding:5px 8px;font-size:12px;white-space:nowrap;z-index:3}
#itb .axis{display:flex;gap:6px;margin-top:6px}#itb .axis span{flex:1;text-align:center;font-size:10px;color:var(--dim)}
#itb .lg{display:flex;gap:14px;font-size:12px;color:var(--dim);margin-top:10px}#itb .lg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:5px;vertical-align:-1px}
#itb .rk{display:flex;flex-direction:column;gap:7px}#itb .rk>div{display:grid;grid-template-columns:26px 1fr 34px;gap:8px;align-items:center;font-size:13px}#itb .rk svg.av{width:26px;height:26px;border-radius:50%}
#itb .rk .n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#itb .rk .t{display:block;height:6px;background:#ffffff0a;border-radius:3px;margin-top:3px}#itb .rk .f{display:block;height:100%;background:#ff6b6b;border-radius:3px}#itb .rk b{text-align:right;font-variant-numeric:tabular-nums}
#itb .bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center}#itb .seg{display:inline-flex;border:1px solid var(--line);border-radius:20px;overflow:hidden}#itb .seg button{font:inherit;font-size:13px;border:0;background:none;color:var(--txt);padding:6px 14px;cursor:pointer}#itb .seg button[aria-pressed=true]{background:#e8ecf5;color:#10141c}
#itb select,#itb input[type=search]{font:inherit;font-size:13px;background:#11151d;color:var(--txt);border:1px solid var(--line);border-radius:20px;padding:6px 12px}#itb input[type=search]{flex:1;min-width:180px}
#itb table{display:table;width:100%;border-collapse:collapse;font-size:13px;table-layout:auto}#itb thead{display:table-header-group}#itb tbody{display:table-row-group}#itb tr{display:table-row}#itb td,#itb th{display:table-cell}#itb th{text-align:left;font-weight:500;color:var(--dim);font-size:12px;padding:8px;border-bottom:1px solid var(--line);white-space:nowrap}
#itb td{padding:8px;border-bottom:1px solid #ffffff0d;vertical-align:middle}#itb tr.row{cursor:pointer}#itb tr.row:hover td{background:#ffffff06}#itb tr.row[aria-expanded=true] td{background:#ffffff0a}
#itb td.id{font-variant-numeric:tabular-nums;color:var(--dim);white-space:nowrap}#itb td.ag{white-space:nowrap}#itb td.ag span{display:inline-flex;align-items:center;gap:8px}#itb td.ag svg.av{width:24px;height:24px;border-radius:50%}
#itb td.dm{max-width:280px}#itb td.dm b{display:block;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#itb td.dm small{display:block;color:var(--dim);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:280px}
#itb .pill{display:inline-flex;align-items:center;gap:5px;font-size:12px;border-radius:20px;padding:2px 9px;white-space:nowrap;border:1px solid transparent}
#itb .pill::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
#itb .s-nouveau{color:#8fb8ff;background:#8fb8ff18}#itb .s-en-cours{color:#c58af9;background:#c58af918}#itb .s-corrige{color:#4fc3f7;background:#4fc3f718}#itb .s-bloque{color:#ffb547;background:#ffb54718}#itb .s-resolu{color:#4cc38a;background:#4cc38a18}#itb .s-ferme{color:#9aa4b8;background:#9aa4b812}
#itb .g-critique{color:#ff6b6b}#itb .g-haute{color:#ff9f6b}#itb .g-moyenne{color:#ffd166}#itb .g-basse{color:#9aa4b8}#itb .gv{font-size:12px;white-space:nowrap}#itb .gv::before{content:"▲ "}
#itb td.n{text-align:right;font-variant-numeric:tabular-nums}#itb td.dt{white-space:nowrap;color:var(--dim);font-size:12px}
#itb tr.det td{padding:0;background:#0d1118}#itb .dx{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:16px 18px}
#itb .dx dl{display:grid;grid-template-columns:110px 1fr;gap:6px 12px;margin:0;font-size:13px}#itb .dx dt{color:var(--dim)}#itb .dx dd{margin:0;overflow-wrap:anywhere}
#itb .tl{list-style:none;margin:0;padding:0 0 0 14px;border-left:2px solid #333b4f;display:flex;flex-direction:column;gap:10px;max-height:320px;overflow:auto}
#itb .tl li{font-size:13px;position:relative}#itb .tl li::before{content:"";position:absolute;left:-19px;top:5px;width:8px;height:8px;border-radius:50%;background:#56627a}#itb .tl li.it::before{background:#e6c34a}#itb .tl li.jo::before{background:#8fb8ff}
#itb .tl small{display:block;color:var(--dim);font-size:11px}#itb .tl p{margin:2px 0 0;white-space:pre-wrap}
#itb .act{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}#itb .act textarea{width:100%;min-height:54px;font:inherit;font-size:13px;background:#11151d;color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:8px 10px;resize:vertical}
#itb .act button{font:inherit;font-size:13px;border:1px solid var(--line);background:#161b27;color:var(--txt);border-radius:20px;padding:6px 14px;cursor:pointer}#itb .act button:hover{border-color:#ffffff40}#itb .act button.pri{background:#e8ecf5;color:#10141c;border-color:#e8ecf5}
#itb .empty{padding:28px;text-align:center;color:var(--dim)}#itb .note{font-size:12px;color:var(--dim)}#itb .msg{font-size:12px;color:#ffb547;min-height:16px}
@media(max-width:1100px){#itb .kp{grid-template-columns:repeat(3,1fr)}#itb .g2,#itb .dx{grid-template-columns:1fr}}`;document.head.append(css);
const root=mk("div");root.id="itb";sec.append(root);
let D=null,F="ouverts",P="",Q="",OPEN_ID=null;
const OPENS=["nouveau","en cours","corrigé","bloqué"];
const slug=s=>s.normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/\s+/g,"-");
const nm=id=>id==="Owner"?QG.owner:id==="Surveillance"?"Surveillance automatique":(typeof CEO!=="undefined"&&id===CEO)?"CEO":(D&&D.titres[id])||(typeof NAMES!=="undefined"&&NAMES[id]&&"Manager "+NAMES[id])||id;
const pole=id=>(typeof NAMES!=="undefined"&&NAMES[id])||id;
const when=ms=>new Date(ms).toLocaleString("fr-FR",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit"});
const dur=ms=>{const h=ms/36e5;return h<1?Math.max(1,Math.round(h*60))+" min":h<48?h.toFixed(1).replace(".",",")+" h":Math.round(h/24)+" j"};
const av=id=>typeof avatar==="function"?avatar(id):mk("span");
async function load(){try{D=await (await fetch("/incidents",{cache:"no-store"})).json();draw()}catch(e){root.textContent="Suivi des bugs indisponible."}}
function kpis(){
 const T=D.tickets,now=D.now,wk=now-7*864e5,op=T.filter(t=>OPENS.includes(t.statut)),res=T.filter(t=>t.statut==="résolu"&&t.resolu>=wk);
 const md=res.length?res.reduce((a,t)=>a+(t.resolu-t.ouvert),0)/res.length:0;
 let ok=0,all=0;Object.entries(D.controles).forEach(([d,v])=>{if(new Date(d+"T12:00")>=wk){ok+=v[0];all+=v[0]+v[1]+v[2]}});
 const g=mk("div","kp");[[op.length,"tickets ouverts",""],[op.filter(t=>t.gravite==="critique").length,"critiques ouverts","crit"],[op.filter(t=>t.statut==="bloqué").length,"en attente de toi","warn"],[res.length,"résolus en 7 jours",""],[res.length?dur(md):"—","délai moyen de résolution",""],[all?Math.round(ok/all*100)+" %":"—","exécutions sans incident (7 j)",""]]
 .forEach(([v,l,c])=>{const k=mk("div","card "+c);k.append(mk("b",null,v),mk("span",null,l));g.append(k)});return g}
function chart(){
 const c=mk("div","card");c.append(mk("h3",null,"Contrôle des exécutions"),mk("p","sub","Chaque automatisation est vérifiée après coup : réussie, réussie avec un blocage signalé dans le compte rendu, ou en échec. 14 derniers jours."));
 const days=[...Array(14)].map((_,i)=>{const d=new Date(D.now-(13-i)*864e5);return d.toISOString().slice(0,10)});
 const max=Math.max(1,...days.map(d=>(D.controles[d]||[0,0,0]).reduce((a,b)=>a+b,0)));const b=mk("div","bars"),ax=mk("div","axis");
 days.forEach(d=>{const v=D.controles[d]||[0,0,0],col=mk("div","d");col.dataset.tip=new Date(d+"T12:00").toLocaleDateString("fr-FR",{weekday:"short",day:"numeric"})+" · "+v[0]+" réussies · "+v[1]+" partielles · "+v[2]+" en échec";
  [["ok",v[0]],["pa",v[1]],["ko",v[2]]].forEach(([k,n])=>{if(n){const i=mk("i",k);i.style.height=(n/max*100)+"%";col.append(i)}});b.append(col);ax.append(mk("span",null,new Date(d+"T12:00").getDate()))});
 const lg=mk("div","lg");[["#4cc38a","réussies"],["#ffb547","partielles (bloqué signalé)"],["#ff6b6b","en échec"]].forEach(([k,l])=>{const s=mk("span");const i=mk("i");i.style.background=k;s.append(i,l);lg.append(s)});
 c.append(b,ax,lg);return c}
function rank(){
 const c=mk("div","card");c.append(mk("h3",null,"Agents les plus touchés"),mk("p","sub","Nombre d'échecs suivis sur 30 jours."));
 const by={};D.tickets.filter(t=>t.derniere>=D.now-30*864e5).forEach(t=>by[t.agent]=(by[t.agent]||0)+t.occurrences);
 const r=Object.entries(by).sort((a,b)=>b[1]-a[1]).slice(0,7),mx=r.length?r[0][1]:1,l=mk("div","rk");
 r.forEach(([a,n])=>{const row=mk("div"),mid=mk("div");mid.append(mk("span","n",nm(a)));const t=mk("span","t"),f=mk("span","f");f.style.width=(n/mx*100)+"%";t.append(f);mid.append(t);row.append(av(a),mid,mk("b",null,n));l.append(row)});
 if(!r.length)l.append(mk("div","empty","Aucun échec sur la période."));c.append(l);return c}
function filters(){
 const b=mk("div","bar"),s=mk("div","seg");s.setAttribute("role","group");s.setAttribute("aria-label","Filtrer les tickets");
 [["ouverts","Ouverts"],["bloqué","À valider par moi"],["résolus","Résolus"],["tous","Tous"]].forEach(([k,l])=>{const x=mk("button",null,l);x.type="button";x.setAttribute("aria-pressed",F===k);x.onclick=()=>{F=k;draw()};s.append(x)});
 const sel=mk("select");sel.setAttribute("aria-label","Pôle");sel.append(new Option("Tous les pôles",""));[...new Set(D.tickets.map(t=>t.pole))].sort().forEach(p=>sel.append(new Option(pole(p),p)));sel.value=P;sel.onchange=()=>{P=sel.value;draw()};
 const q=mk("input");q.type="search";q.placeholder="Rechercher un agent, une demande, une erreur, un n° de ticket";q.value=Q;q.oninput=()=>{Q=q.value;drawTable()};
 b.append(s,sel,q);return b}
let tableBox=null;
function rows(){return D.tickets.filter(t=>(F==="tous"||(F==="ouverts"&&OPENS.includes(t.statut))||(F==="bloqué"&&t.statut==="bloqué")||(F==="résolus"&&["résolu","fermé"].includes(t.statut)))&&(!P||t.pole===P)&&(!Q||(t.id+" "+nm(t.agent)+" "+t.demande+" "+t.erreur+" "+t.categorie).toLowerCase().includes(Q.toLowerCase()))).sort((a,b)=>b.derniere-a.derniere)}
function drawTable(){
 tableBox.textContent="";const R=rows();if(!R.length){tableBox.append(mk("div","empty",F==="ouverts"?"Aucun bug ouvert : tout fonctionne.":"Aucun ticket."));return}
 const tb=mk("table"),th=mk("tr");["N°","Gravité","Agent","Demande","Catégorie","Statut","Fois","Dernier échec","Suivi par"].forEach((h,i)=>{const x=mk("th",null,h);if(i===6)x.style.textAlign="right";th.append(x)});const hd=mk("thead");hd.append(th);tb.append(hd);const bd=mk("tbody");
 R.forEach(t=>{const tr=mk("tr","row");tr.tabIndex=0;tr.setAttribute("aria-expanded",OPEN_ID===t.id);
  const ag=mk("td","ag"),sp=mk("span");sp.append(av(t.agent),mk("span",null,nm(t.agent)));ag.append(sp);
  const dm=mk("td","dm");dm.append(mk("b",null,t.demande),mk("small",null,t.erreur));
  tr.append(mk("td","id",t.id),(()=>{const c=mk("td");c.append(mk("span","gv g-"+t.gravite,t.gravite));return c})(),ag,dm,mk("td","dt",t.categorie),
   (()=>{const c=mk("td");c.append(mk("span","pill s-"+slug(t.statut),t.statut));return c})(),mk("td","n",t.occurrences),mk("td","dt",when(t.derniere)),mk("td","dt",nm(t.assigne)));
  const go=()=>{OPEN_ID=OPEN_ID===t.id?null:t.id;drawTable()};tr.onclick=go;tr.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();go()}};bd.append(tr);
  if(OPEN_ID===t.id)bd.append(detail(t))});
 tb.append(bd);tableBox.append(tb)}
function detail(t){
 const tr=mk("tr","det"),td=mk("td");td.colSpan=9;const g=mk("div","dx"),L=mk("div"),Rt=mk("div");
 const dl=mk("dl");[["Ticket",t.id+" · ouvert le "+when(t.ouvert)],["Agent",nm(t.agent)+" ("+t.agent+")"],["Pôle",pole(t.pole)],["Demande",t.demande],["Source",t.source+(t.job?" · automatisation "+t.job.slice(0,8):"")],["Erreur",t.erreur],["Occurrences",t.occurrences+" (première le "+when(t.premiere)+")"],["Cause",t.cause||"à établir"],["Correctif",t.correctif||"—"],["Vérification",t.verification||"—"]]
  .concat(t.resolu?[["Résolu le",when(t.resolu)+" · en "+dur(t.resolu-t.ouvert)]]:[]).forEach(([k,v])=>dl.append(mk("dt",null,k),mk("dd",null,v)));
 L.append(dl);
 const act=mk("div","act"),ta=mk("textarea");ta.placeholder="Ta note ou ta décision (ex. : « j'ai reconnecté Canva », « ne pas relancer »)";ta.setAttribute("aria-label","Note");const msg=mk("div","msg");msg.setAttribute("role","status");
 const send=async(kind)=>{msg.textContent="";try{const r=await fetch("/incident",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify({id:t.id,kind,texte:ta.value})});const j=await r.json();if(!r.ok)throw new Error(j.error||"Erreur");await load()}catch(e){msg.textContent=e.message}};
 const B=(l,k,c)=>{const b=mk("button",c,l);b.type="button";b.onclick=e=>{e.stopPropagation();send(k)};return b};
 act.append(ta,B("Ajouter la note","note","pri"),B("Renvoyer à l'IT","relancer"),B("Marquer résolu","résolu"),B("Fermer sans suite","fermé"),msg);L.append(act);
 Rt.append(mk("h3",null,"Historique"),mk("p","sub","Chaque étape, signée et horodatée."));const tl=mk("ol","tl");
 [...t.historique].reverse().forEach(h=>{const li=mk("li",h.qui==="Owner"?"jo":h.qui!=="Owner"&&h.qui!=="Surveillance"?"it":"");li.append(mk("small",null,when(h.at)+" · "+nm(h.qui)),mk("p",null,h.texte));tl.append(li)});Rt.append(tl);
 g.append(L,Rt);td.append(g);tr.append(td);return tr}
function draw(){
 root.textContent="";root.append(kpis());const g=mk("div","g2");g.append(chart(),rank());root.append(g);
 const c=mk("div","card");c.append(mk("h3",null,"Tickets"),mk("p","sub","La surveillance ouvre un ticket au moindre échec ; le pôle IT diagnostique, corrige, relance et trace chaque étape. Un ticket d'automatisation se clôt seul quand l'exécution suivante réussit."),filters());
 tableBox=mk("div");tableBox.style.marginTop="12px";tableBox.style.overflowX="auto";c.append(tableBox);root.append(c);drawTable()}
const on=()=>sec.classList.contains("on");new MutationObserver(()=>{if(on())load()}).observe(sec,{attributes:true,attributeFilter:["class"]});
setInterval(()=>{if(on()&&!document.activeElement?.matches?.("#itb textarea,#itb input"))load()},30000);if(on())load();
})();
