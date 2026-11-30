// Onglet Statistiques : temps actif, tokens, modèles, outils et demandes d'extensions (données OpenClaw, via /statistiques)
(function(){
const sec=document.querySelector('section[data-v="stats"]');if(!sec)return;
const LOC=(window.QG&&QG.lang==='en')?'en-US':'fr-FR';
const mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const NS="http://www.w3.org/2000/svg",sv=(p,t,a)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);p&&p.append(e);return e};
const css=mk("style");css.textContent=`
#st{display:flex;flex-direction:column;gap:16px}#st .bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
#st .seg{display:inline-flex;border:1px solid var(--line);border-radius:20px;overflow:hidden}#st .seg button{font:inherit;font-size:13px;border:0;background:none;color:var(--txt);padding:6px 14px;cursor:pointer}#st .seg button[aria-pressed=true]{background:#e8ecf5;color:#10141c}
#st select{font:inherit;font-size:13px;background:#11151d;color:var(--txt);border:1px solid var(--line);border-radius:20px;padding:6px 12px}
#st .kp{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}#st .kp .card{padding:14px 16px}#st .kp b{display:block;font-size:26px;font-weight:600}#st .kp span{font-size:12px;color:var(--dim)}
#st .g2{display:grid;grid-template-columns:1fr 1fr;gap:16px}#st .card{padding:16px}#st h3{margin:0 0 4px;font-size:15px}#st .sub{margin:0 0 10px;font-size:12px;color:var(--dim)}
#st .ch{position:relative}#st .ch svg{display:block;width:100%;height:auto;overflow:visible}#st .tip{position:absolute;pointer-events:none;background:#0b0e15;border:1px solid #333b4f;border-radius:8px;padding:6px 9px;font-size:12px;white-space:nowrap;transform:translate(-50%,-110%)}#st .tip[hidden]{display:none}
#st .rk{display:flex;flex-direction:column;gap:6px}#st .rk button{display:grid;grid-template-columns:170px 1fr 90px;gap:10px;align-items:center;font:inherit;font-size:13px;color:var(--txt);background:none;border:0;padding:3px 4px;border-radius:6px;cursor:pointer;text-align:left}#st .rk button:hover,#st .rk button[aria-pressed=true]{background:#ffffff0d}
#st .rk .n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#st .rk .t,#st .rk .f{display:block}#st .rk .t{height:14px;background:#ffffff0a;border-radius:4px}#st .rk .f{height:100%;background:#7c8cff;border-radius:0 4px 4px 0;min-width:2px}#st .rk .v{text-align:right;color:var(--dim);font-variant-numeric:tabular-nums}
#st table{width:100%;border-collapse:collapse;font-size:13px}#st th{text-align:left;font-weight:500;color:var(--dim);font-size:12px;padding:8px;border-bottom:1px solid var(--line);white-space:nowrap}#st td{padding:8px;border-bottom:1px solid #ffffff0d;font-variant-numeric:tabular-nums}#st td.r,#st th.r{text-align:right}
#st .chips{display:flex;flex-wrap:wrap;gap:6px}#st .chip2{font-size:12px;border:1px solid var(--line);border-radius:20px;padding:3px 10px;background:#11151d}#st .chip2 b{font-weight:600;margin-left:4px}
#st .req{font-size:13px;margin:6px 0;padding-left:10px;border-left:2px solid #333b4f}#st .req small{color:var(--dim);display:block}
#st td.ag{display:flex;align-items:center;gap:8px;white-space:nowrap}#st td.ag svg.av{width:26px;height:26px;flex:none;border-radius:50%;box-shadow:0 0 0 2px var(--c)}
#st .xg{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;margin-top:6px}
#st .xt{display:flex;flex-direction:column;align-items:center;gap:6px;font:inherit;color:var(--txt);background:#11151d;border:1px solid #ffffff10;border-radius:12px;padding:12px 6px;cursor:pointer;text-align:center}
#st .xt:hover{border-color:#ffffff30;background:#161b27}#st .xt[aria-expanded=true]{border-color:#7c8cff;background:#1c2240}#st .xt.idle{opacity:.55}
#st .xi{width:44px;height:44px;border-radius:12px;display:flex;align-items:center;justify-content:center;color:var(--x);background:color-mix(in srgb,var(--x) 16%,transparent)}
#st .xn{font-size:12px;font-weight:600;line-height:1.2}#st .xc{font-size:11px;color:var(--dim)}
#st .xd{margin-top:12px;background:#11151d;border:1px solid #333b4f;border-radius:12px;padding:14px 16px}#st .xd[hidden]{display:none}
#st .xdh{display:flex;gap:12px;align-items:center;margin-bottom:10px}#st .xdh b{display:block;font-size:15px}#st .xdh small{color:var(--dim);font-size:13px}
#st .xd dl{display:grid;grid-template-columns:140px 1fr;gap:6px 12px;margin:0;font-size:13px}#st .xd dt{color:var(--dim)}#st .xd dd{margin:0;overflow-wrap:anywhere}
#st .xw{display:flex;flex-wrap:wrap;gap:6px}#st .xa{display:inline-flex;align-items:center;gap:6px;font-size:12px;background:#0b0e15;border:1px solid #333b4f;border-radius:20px;padding:2px 10px 2px 2px}#st .xa svg.av{width:22px;height:22px}#st .xa b{font-weight:600;color:var(--dim)}
#st .xq{margin-top:14px}#st .xq summary{cursor:pointer;font-size:13px;color:#8fb8ff}
#st .note{font-size:12px;color:var(--dim)}
@media(max-width:1000px){#st .g2,#st .kp{grid-template-columns:1fr 1fr}}@media(max-width:640px){#st .g2,#st .kp{grid-template-columns:1fr}}`;document.head.append(css);
const root=mk("div");root.id="st";sec.append(root);
let S=null,DAYS=7,BY="pole",SEL="all";
const name=id=>(typeof NAMES!=="undefined"&&NAMES[id])||id;
const label=(id,a)=>a.kind==="employé"?a.name+" ("+name(a.pole)+")":a.kind==="CEO"?"CEO":"Manager "+name(id);
const poleOf=(id,a)=>a.kind==="employé"?a.pole:id;
const hm=m=>m<60?Math.round(m)+" min":Math.floor(m/60)+" h "+String(Math.round(m%60)).padStart(2,"0");
const tk=n=>n>=1e6?(n/1e6).toFixed(1).replace(".",LOC==="fr-FR"?",":".")+" M":n>=1e3?Math.round(n/1e3)+" k":String(n);
const dayFr=d=>new Date(d+"T12:00").toLocaleDateString(LOC,{weekday:"short",day:"numeric",month:"short"});

// Icône, description, couleur et nom court de chaque extension ou famille d'outils
const XI={"Terminal":["M4 17l6-5-6-5M12 19h8","Commandes système : scripts, fichiers, outils en ligne de commande.","#8fb8ff"],
"Navigateur":["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18","Pilote un navigateur : pages web, réseaux sociaux, formulaires.","#5bc0ff"],
"Recherche web":["M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4","Recherche d'informations sur le web.","#7ad3a8"],
"Veille automatique":["M3 12h4l3-8 4 16 3-8h4","Réveils périodiques d'OpenClaw pour vérifier s'il y a du travail.","#f1cd7a"],
"Attente de l'équipe":["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2","Attente que des employés délégués finissent leur tâche.","#b9c3d8"],
"Délégation (sessions)":["M12 4v6M6 20v-4h12v4M12 10l-6 6M12 10l6 6","Confie des tâches à d'autres agents (managers vers employés).","#c79bff"],
"Messagerie":["M4 5h16v11H8l-4 4z","Messages envoyés ou lus (Telegram, conversations).","#5b8def"],
"Automatisations":["M12 3v3M12 18v3M3 12h3M18 12h3M6 6l2 2M16 16l2 2M6 18l2-2M16 8l2-2","Crée, lit ou modifie des automatisations OpenClaw.","#ffb86b"],
"Skills":["M12 3l2.5 5.5L20 9l-4 4 1 6-5-3-5 3 1-6-4-4 5.5-.5z","Compétences supplémentaires chargées par l'agent.","#ffd166"],
"Fichiers":["M6 3h9l4 4v14H6zM14 3v5h5","Lit et écrit des fichiers dans les dossiers de travail.","#9aa4b8"],
"Actions d'interface":["M5 3l14 9-6 1-3 6z","Clics et actions sur des interfaces.","#ff9fb2"],
"Lecture d'images":["M4 5h16v14H4zM4 15l4-4 4 4 3-3 5 5M15 9h.01","Analyse d'images et de visuels.","#ff7ac6"],
"Suivi de progression":["M4 18l5-5 4 3 7-8","Cartes de progression et état des sessions.","#7c8cff"],
"__mcp":["M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3","Connecteur MCP : outils externes branchés sur OpenClaw.","#3ddc97"],
"Firecrawl":["M12 3c3 4 5 6 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-5 1-9z","Extraction de contenu de sites web.","#ff8a65"],
"Processus système":["M4 4h16v16H4zM9 9h6v6H9z","Processus lancés sur le Mac.","#8b93a7"],
"Contrôle de l'ordinateur":["M3 4h18v12H3zM8 20h8M12 16v4","Contrôle de l'écran et du clavier.","#a98bff"],
"Mémoire":["M9 3a3 3 0 0 0-3 3v1a3 3 0 0 0-2 5 3 3 0 0 0 2 5v1a3 3 0 0 0 6 0V3M15 3a3 3 0 0 1 3 3v1a3 3 0 0 1 2 5 3 3 0 0 1-2 5v1a3 3 0 0 1-6 0","Mémoire longue de l'agent.","#e7a8ff"],
"Commandes OpenClaw":["M12 3l8 4.5v9L12 21l-8-4.5v-9z","Commandes internes d'OpenClaw.","#7c8cff"],
"Application Gmail":["M3 6h18v12H3zM3 6l9 7 9-7","Lecture de boîtes Gmail via l'application.","#ea4335","Gmail"],
"Recherche d'outils":["M10 4a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM19 19l-4-4M10 8v4M8 10h4","Cherche quel outil utiliser.","#b9c3d8"],
"PDF":["M6 3h9l4 4v14H6zM9 13h6M9 17h4","Lecture ou création de PDF.","#ff6b6b"],
"Meta (Instagram/Facebook)":["M4 15c2-8 6-8 8-3s6 5 8-3","Accès API Meta : publications et statistiques Instagram et Facebook.","#5b8def","Meta"],
"Canva":["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM15 9a4 4 0 1 0 0 6","Création graphique Canva.","#00c4cc"],
"HeyGen":["M4 6h11v12H4zM15 10l5-3v10l-5-3","Vidéos avec avatar HeyGen.","#a98bff"],
"ComfyUI":["M4 7h6v4H4zM14 13h6v4h-6zM10 9h2v6h2","Génération d'images ComfyUI.","#ffb86b"],
"Lobster":["M12 4c-3 0-5 3-5 6s2 5 5 5 5-2 5-5-2-6-5-6zM12 15v5M7 8L4 5M17 8l3-3","Plugin Lobster d'OpenClaw.","#ff6b6b"],
"Moteurs IA":["M12 2l2 6 6 2-6 2-2 6-2-6-6-2 6-2z","Fournisseurs de modèles (OpenAI, Anthropic, Codex).","#7c8cff"],
"Coffre de secrets":["M6 11h12v9H6zM9 11V7a3 3 0 0 1 6 0v4","Accès aux secrets enregistrés (clés, jetons).","#f1cd7a"],
"Appareils reliés":["M7 3h10v18H7zM11 18h2","Appareils connectés à OpenClaw.","#9aa4b8"]};
const XINFO=k=>XI[k]||(k.startsWith("Application ")?["M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z","Application connectée : "+k.slice(12)+".","#8fb8ff",k.slice(12)]:k.startsWith("MCP ")?[XI.__mcp[0],"Connecteur MCP « "+k.slice(4)+" » : outils externes branchés sur OpenClaw.","#3ddc97",k.slice(4)]:["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8v4M12 16h.01","Outil d'OpenClaw : "+k+".","#8b93a7"]);
function pick(){const days=S.days.slice(-DAYS),A=Object.entries(S.agents).filter(([id,a])=>SEL==="all"||id===SEL||poleOf(id,a)===SEL);
 const per=A.map(([id,a])=>{let m=0,i=0,o=0;for(const d of days){const x=a.daily[d];if(x){m+=x[0];i+=x[1];o+=x[2]}}return{id,a,m,i,o}});
 const series=days.map(d=>A.reduce((s,[,a])=>{const x=a.daily[d];if(x){s[0]+=x[0];s[1]+=x[1]+x[2]}return s},[0,0]));return{days,per,series}}
function line(box,days,vals,fmt,title){box.replaceChildren();const W=560,H=200,L=44,B=24,T=10,max=Math.max(1,...vals)*1.1;
 const svg=sv(box,"svg",{viewBox:`0 0 ${W} ${H}`,role:"img","aria-label":title});const x=i=>L+(days.length<2?0:i*(W-L-8)/(days.length-1)),y=v=>T+(H-T-B)*(1-v/max);
 for(let k=0;k<=3;k++){const v=max*k/3;sv(svg,"line",{x1:L,x2:W-8,y1:y(v),y2:y(v),stroke:"#ffffff14"});const t=sv(svg,"text",{x:L-6,y:y(v)+4,"text-anchor":"end","font-size":10,fill:"#8b93a7"});t.textContent=fmt(v)}
 const step=Math.ceil(days.length/7);days.forEach((d,i)=>{if(i%step&&i!==days.length-1)return;const t=sv(svg,"text",{x:x(i),y:H-6,"text-anchor":"middle","font-size":10,fill:"#8b93a7"});t.textContent=new Date(d+"T12:00").toLocaleDateString(LOC,{day:"numeric",month:"short"})});
 const pts=vals.map((v,i)=>x(i)+","+y(v)).join(" ");sv(svg,"polygon",{points:`${x(0)},${y(0)} ${pts} ${x(vals.length-1)},${y(0)}`,fill:"#7c8cff22"});sv(svg,"polyline",{points:pts,fill:"none",stroke:"#7c8cff","stroke-width":2,"stroke-linejoin":"round"});
 const cross=sv(svg,"line",{y1:T,y2:H-B,stroke:"#ffffff55",visibility:"hidden"}),dot=sv(svg,"circle",{r:4.5,fill:"#7c8cff",stroke:"#141824","stroke-width":2,visibility:"hidden"});
 const tip=mk("div","tip");tip.hidden=true;box.append(tip);
 svg.addEventListener("mousemove",e=>{const r=svg.getBoundingClientRect(),px=(e.clientX-r.left)*W/r.width,i=Math.max(0,Math.min(days.length-1,Math.round((px-L)/((W-L-8)/Math.max(1,days.length-1)))));
  cross.setAttribute("x1",x(i));cross.setAttribute("x2",x(i));cross.setAttribute("visibility","visible");dot.setAttribute("cx",x(i));dot.setAttribute("cy",y(vals[i]));dot.setAttribute("visibility","visible");
  tip.hidden=false;tip.textContent=dayFr(days[i])+" · "+fmt(vals[i]);tip.style.left=(x(i)/W*100)+"%";tip.style.top=(y(vals[i])/H*100)+"%"});
 svg.addEventListener("mouseleave",()=>{tip.hidden=true;cross.setAttribute("visibility","hidden");dot.setAttribute("visibility","hidden")})}
function rank(box,rows,fmt){box.replaceChildren();const max=Math.max(1,...rows.map(r=>r.v));rows.slice(0,12).forEach(r=>{const b=mk("button");b.type="button";b.setAttribute("aria-pressed",SEL===r.key);b.title="Afficher seulement "+r.n;
 const t=mk("span","t"),f=mk("span","f");f.style.width=(r.v/max*100)+"%";t.append(f);b.append(mk("span","n",r.n),t,mk("span","v",fmt(r.v)));b.onclick=()=>{SEL=SEL===r.key?"all":r.key;draw()};box.append(b)});
 if(!rows.length)box.append(mk("p","note","Aucune activité sur la période."))}
function draw(){if(!S)return;const{days,per,series}=pick();root.replaceChildren();
 const bar=mk("div","bar");const seg=(opts,cur,set)=>{const s=mk("div","seg");opts.forEach(([v,l])=>{const b=mk("button",null,l);b.type="button";b.setAttribute("aria-pressed",cur===v);b.onclick=()=>{set(v);draw()};s.append(b)});return s};
 const sel=mk("select");sel.setAttribute("aria-label","Filtrer");const add=(v,l)=>{const o=mk("option",null,l);o.value=v;o.selected=SEL===v;sel.append(o)};add("all","Toute l'agence");
 const poles=[...new Set(Object.entries(S.agents).map(([id,a])=>poleOf(id,a)))];poles.forEach(p=>add(p,"Pôle "+name(p)));Object.entries(S.agents).forEach(([id,a])=>add(id,"· "+label(id,a)));sel.onchange=()=>{SEL=sel.value;draw()};
 bar.append(seg([[7,"7 jours"],[30,"30 jours"]],DAYS,v=>DAYS=v),seg([["pole","Par pôle"],["agent","Par agent"]],BY,v=>BY=v),sel,mk("span","note","Calculé à "+new Date(S.generated).toLocaleTimeString(LOC,{hour:"2-digit",minute:"2-digit"})+" · mis à jour toutes les 15 min"));root.append(bar);
 const m=per.reduce((s,r)=>s+r.m,0),t=per.reduce((s,r)=>s+r.i+r.o,0),top=[...per].sort((a,b)=>b.m-a.m)[0];
 const kp=mk("div","kp");[[hm(m),"temps actif cumulé"],[tk(t),"tokens (entrée + sortie)"],[m?tk(Math.round(t/(m/60))):"—","tokens par heure active"],[top&&top.m?label(top.id,top.a):"—","travaille le plus"]].forEach(([v,l])=>{const c=mk("div","card");c.append(mk("b",null,v),mk("span",null,l));kp.append(c)});root.append(kp);
 const g=mk("div","g2"),c1=mk("div","card"),c2=mk("div","card"),b1=mk("div","ch"),b2=mk("div","ch");
 c1.append(mk("h3",null,"Temps de travail par jour"),mk("p","sub","Temps actif : actions espacées de moins de 5 minutes."),b1);c2.append(mk("h3",null,"Tokens par jour"),mk("p","sub","Entrée + sortie, hors cache relu."),b2);g.append(c1,c2);root.append(g);
 line(b1,days,series.map(s=>s[0]),hm,"Temps de travail par jour");line(b2,days,series.map(s=>s[1]),tk,"Tokens par jour");
 const grp={};per.forEach(r=>{const k=BY==="pole"?poleOf(r.id,r.a):r.id;const o=grp[k]||(grp[k]={key:k,n:BY==="pole"?"Pôle "+name(k):label(r.id,r.a),m:0,t:0});o.m+=r.m;o.t+=r.i+r.o});
 const rows=Object.values(grp),g2=mk("div","g2"),c3=mk("div","card"),c4=mk("div","card"),r1=mk("div","rk"),r2=mk("div","rk");
 c3.append(mk("h3",null,"Qui travaille le plus"),mk("p","sub","Temps actif · clique pour filtrer."),r1);c4.append(mk("h3",null,"Qui consomme le plus"),mk("p","sub","Tokens · utile pour choisir le modèle de chacun."),r2);g2.append(c3,c4);root.append(g2);
 rank(r1,rows.map(r=>({key:r.key,n:r.n,v:r.m})).sort((a,b)=>b.v-a.v),hm);rank(r2,rows.map(r=>({key:r.key,n:r.n,v:r.t})).sort((a,b)=>b.v-a.v),tk);
 const c5=mk("div","card");c5.append(mk("h3",null,"Détail par agent"),mk("p","sub","Modèles réellement utilisés (nombre de réponses), du plus fréquent au moins fréquent."));const tb=mk("table"),hr=mk("tr");
 [["Agent",""],["Rôle",""],["Modèle",""],["Temps actif","r"],["Tokens entrée","r"],["Tokens sortie","r"],["Tokens / h","r"]].forEach(([h,c])=>hr.append(mk("th",c,h)));tb.append(hr);
 [...per].filter(r=>r.m||r.i).sort((a,b)=>b.m-a.m).forEach(r=>{const tr=mk("tr");const used=Object.entries(r.a.models).filter(([k])=>/^(gpt|claude|o\d|gemini)/i.test(k)).sort((a,b)=>b[1]-a[1]).map(([k,v])=>k+" ("+v+")").join(", ")||r.a.model;
  const c0=mk("td","ag");if(typeof avatar==="function")c0.append(avatar(typeof LOOK!=="undefined"&&LOOK[r.id]?r.id:poleOf(r.id,r.a)));c0.append(mk("span",null,label(r.id,r.a)));c0.style.setProperty("--c",(typeof COLORS!=="undefined"&&COLORS[poleOf(r.id,r.a)])||"#9aa4b8");tr.append(c0);[[r.a.kind,""],[used,""],[hm(r.m),"r"],[tk(r.i),"r"],[tk(r.o),"r"],[r.m?tk(Math.round((r.i+r.o)/(r.m/60))):"—","r"]].forEach(([v,c])=>tr.append(mk("td",c,v)));tb.append(tr)});
 const wrap=mk("div","scroll");wrap.append(tb);c5.append(wrap);root.append(c5);
 const c6=mk("div","card");c6.append(mk("h3",null,"Extensions, applications et outils"),mk("p","sub","Clique sur une icône pour le détail : à quoi elle sert, qui l'utilise, combien de fois."));
 const fam={};per.forEach(r=>{for(const[k,v]of Object.entries(r.a.families))fam[k]=(fam[k]||0)+v});
 const PL={browser:"Navigateur",firecrawl:"Firecrawl",meta:"Meta (Instagram/Facebook)",canva:"Canva",heygen:"HeyGen",comfy:"ComfyUI",telegram:"Messagerie",lobster:"Lobster",codex:"Moteurs IA",openai:"Moteurs IA",anthropic:"Moteurs IA"};
 const inst={};S.plugins.forEach(p=>{const k=PL[p]||("Plugin "+p);(inst[k]=inst[k]||[]).push("plugin "+p)});S.mcp.forEach(m=>{const k="MCP "+m;(inst[k]=inst[k]||[]).push("connecteur MCP "+m)});
 const keys=[...new Set([...Object.keys(fam),...Object.keys(inst)])].sort((a,b)=>(fam[b]||0)-(fam[a]||0));
 const grid=mk("div","xg"),det=mk("div","xd");det.hidden=true;let open=null;
 keys.forEach(k=>{const info=XINFO(k),b=mk("button","xt");b.type="button";b.setAttribute("aria-expanded","false");b.title=k;
  const ic=sv(null,"svg",{viewBox:"0 0 24 24",width:26,height:26,fill:"none",stroke:"currentColor","stroke-width":1.7,"stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"});sv(ic,"path",{d:info[0]});
  const i=mk("span","xi");i.style.setProperty("--x",info[2]);i.append(ic);b.append(i,mk("span","xn",info[3]||k),mk("span","xc",fam[k]?tk(fam[k])+" appels":inst[k]?"installé, non utilisé":"—"));if(inst[k])b.classList.add("ins");if(!fam[k])b.classList.add("idle");
  b.onclick=()=>{if(open===k){open=null;det.hidden=true;b.setAttribute("aria-expanded","false");return}open=k;grid.querySelectorAll(".xt").forEach(x=>x.setAttribute("aria-expanded",x===b));
   det.hidden=false;det.replaceChildren();const h=mk("div","xdh"),i2=i.cloneNode(true);h.append(i2);const tt=mk("div");tt.append(mk("b",null,info[3]||k),mk("small",null,info[1]));h.append(tt);det.append(h);
   const dl=mk("dl");const row=(a,v)=>dl.append(mk("dt",null,a),mk("dd",null,v));row("Installation",inst[k]?inst[k].join(", "):"outil intégré à OpenClaw");row("Utilisation",fam[k]?tk(fam[k])+" appels sur la sélection (30 jours)":"aucune sur la sélection");
   const who=per.filter(r=>r.a.families[k]).sort((x,y)=>y.a.families[k]-x.a.families[k]);const wd=mk("div","xw");who.slice(0,10).forEach(r=>{const c=mk("span","xa");if(typeof avatar==="function")c.append(avatar(typeof LOOK!=="undefined"&&LOOK[r.id]?r.id:poleOf(r.id,r.a)));c.append(mk("span",null,label(r.id,r.a)),mk("b",null,tk(r.a.families[k])));wd.append(c)});if(who.length>10)wd.append(mk("span","xc","+ "+(who.length-10)+" autres"));if(!who.length)wd.append(mk("span","xc","personne"));dl.append(mk("dt",null,"Qui l'utilise"));const dd=mk("dd");dd.append(wd);dl.append(dd);
   const raw={};per.forEach(r=>{for(const[t,v]of Object.entries(r.a.tools))if((S.toolFamily||{})[t]===k)raw[t]=(raw[t]||0)+v});const rl=Object.entries(raw).sort((a,b)=>b[1]-a[1]).slice(0,12).map(([t,v])=>t+" ×"+v).join(" · ");if(rl)row("Outils précis",rl);
   det.append(dl);det.scrollIntoView({block:"nearest",behavior:"smooth"})};grid.append(b)});
 c6.append(grid,det);
 const reqs=per.flatMap(r=>r.a.requests.map(q=>({...q,who:label(r.id,r.a)}))).sort((a,b)=>b.at-a.at).slice(0,15);const rq=mk("details","xq");rq.append(mk("summary",null,"Demandes et mentions d'extensions ou d'accès ("+reqs.length+")"));c6.append(rq);
 if(!reqs.length)rq.append(mk("p","note","Aucune demande repérée."));reqs.forEach(q=>{const d=mk("div","req");d.append(mk("small",null,q.who+" · "+new Date(q.at).toLocaleString(LOC,{dateStyle:"short",timeStyle:"short"})),q.text);rq.append(d)});
 root.append(c6);if(S.compressed)root.append(mk("p","note","Estimation : "+S.compressed+" réponses anciennes sont compressées par OpenClaw et ne sont pas comptées (chiffres légèrement sous-estimés)."))}
async function load(){if(!sec.classList.contains("on")&&S)return;try{S=await(await fetch("/statistiques",{cache:"no-store"})).json();draw()}catch(_){root.replaceChildren(mk("p","note","Le serveur du QG ne répond pas."))}}
load();setInterval(load,60000);new MutationObserver(()=>{if(sec.classList.contains("on"))load()}).observe(sec,{attributes:true,attributeFilter:["class"]});
})();
