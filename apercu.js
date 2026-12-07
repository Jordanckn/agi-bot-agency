// Aperçu des fichiers cités dans une conversation : pastilles sous le message, panneau à droite qu'on peut fermer
(function(){
const mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const ICON={pdf:"📕",word:"📝",excel:"📊",csv:"📊",slides:"📽️",texte:"📄",image:"🖼️",video:"🎬",audio:"🎧",web:"🌐"};
const LABEL={pdf:"PDF",word:"Word",excel:"Excel",csv:"Tableau",slides:"Présentation",texte:"Texte",image:"Image",video:"Vidéo",audio:"Audio",web:"Page web"};
const css=mk("style");css.textContent=`
#apercu{position:fixed;top:0;right:0;bottom:0;width:min(46vw,820px);z-index:40;display:none;flex-direction:column;background:#161a23;border-left:1px solid var(--line);box-shadow:-14px 0 34px #0008}
body.apercu #apercu{display:flex}body.apercu.fullchat #teams{right:min(46vw,820px)!important;left:210px!important}body.apercu.fullchat #fils{display:none!important}
body.apercu:not(.fullchat) #apercu{right:380px;width:min(55vw,720px)}
#apercu header{display:flex;align-items:center;gap:10px;padding:10px 12px;border-bottom:1px solid var(--line);flex:none}
#apercu .ap-t{min-width:0;flex:1}#apercu .ap-t b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}#apercu .ap-t small{color:var(--dim);font-size:12px}
#apercu header button,#apercu header a{flex:none;width:32px;height:32px;display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--line);border-radius:50%;background:transparent;color:#c5ccd8;text-decoration:none;font-size:15px;cursor:pointer;padding:0}
#apercu header button:hover,#apercu header a:hover{background:#2a3242;color:#fff}
#apercu .ap-c{flex:1;min-height:0;overflow:auto;background:#0f1218;position:relative}
#apercu iframe{width:100%;height:100%;border:0;background:#fff;display:block}
#apercu .ap-c img.ap-i{max-width:100%;max-height:100%;display:block;margin:auto;object-fit:contain}
#apercu .ap-c video,#apercu .ap-c audio{width:100%;display:block;margin:16px 0}
#apercu .ap-txt{padding:16px 20px;font-size:14px;line-height:1.6}#apercu pre.ap-pre{margin:0;padding:16px 20px;white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.55 ui-monospace,Menlo,monospace;color:#d8deea}
#apercu .ap-vide{padding:30px;color:var(--dim);text-align:center}
.fichiers{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.fichiers button{display:inline-flex;align-items:center;gap:7px;max-width:100%;border:1px solid #3a4463;background:#161c2b;color:#dfe6f5;border-radius:10px;padding:5px 11px 5px 9px;font:inherit;font-size:13px;cursor:pointer}
.fichiers button:hover{background:#222b44;border-color:#5b64d0}.fichiers button.on{border-color:#6e8bff;background:#222b44}.fichiers button span.n{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:260px}.fichiers button small{color:#8d96aa;font-size:11.5px}
@media(max-width:900px){#apercu{width:100vw!important;right:0!important}body.apercu.fullchat #teams{right:0!important}}`;document.head.append(css);

const panel=mk("aside");panel.id="apercu";panel.setAttribute("aria-label","Aperçu du fichier");
const head=mk("header"),ico=mk("span","",""),tt=mk("div","ap-t"),nom=mk("b"),meta=mk("small"),nouv=mk("a","","↗"),tel=mk("a","","⬇"),fer=mk("button","","✕"),corps=mk("div","ap-c");
nouv.target="_blank";nouv.rel="noopener";nouv.title="Ouvrir dans un nouvel onglet";nouv.setAttribute("aria-label","Ouvrir dans un nouvel onglet");tel.title="Télécharger";tel.setAttribute("aria-label","Télécharger le fichier");fer.title="Fermer l'aperçu";fer.setAttribute("aria-label","Fermer l'aperçu");fer.type="button";
tt.append(nom,meta);head.append(ico,tt,nouv,tel,fer);panel.append(head,corps);document.body.append(panel);
let courant=null;
const taille=n=>n<1024?n+" o":n<1048576?Math.round(n/1024)+" Ko":(n/1048576).toFixed(1).replace(".",",")+" Mo";
const q=f=>f.url||("/apercu/%s?p="+encodeURIComponent(f.path));
function frame(src,sandbox){const i=mk("iframe");i.title="Aperçu";if(sandbox!==false)i.setAttribute("sandbox","");i.src=src;return i}
async function ouvrir(f){courant=f;document.body.classList.add("apercu");ico.textContent=ICON[f.kind]||"📄";nom.textContent=f.nom;
 meta.textContent=[LABEL[f.kind]||f.ext.toUpperCase(),f.taille!=null?taille(f.taille):"",f.modif?new Date(f.modif).toLocaleString("fr-FR",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}):""].filter(Boolean).join(" · ");
 const brut=f.url||q(f).replace("%s","fichier");nouv.href=brut;tel.href=f.url?f.url:brut+"&dl=1";if(f.nom)tel.download=f.nom;
 corps.replaceChildren(mk("div","ap-vide","Chargement…"));marquer();
 const k=f.kind,ext=f.ext;let el;
 try{
  if(k==="pdf")el=frame(brut,false);
  else if(k==="image"){el=mk("img","ap-i");el.src=brut;el.alt=f.nom}
  else if(k==="video"){el=mk("video");el.src=brut;el.controls=true;el.preload="metadata"}
  else if(k==="audio"){el=mk("audio");el.src=brut;el.controls=true}
  else if(k==="web")el=frame(brut);
  else if(k==="word"&&["docx","doc","rtf","odt"].includes(ext)||k==="csv"||k==="excel"&&["xlsx","xlsm"].includes(ext))el=frame(q(f).replace("%s","html"));
  else if(k==="texte"){const r=await fetch(brut,{cache:"no-store"});let t=await r.text();if(courant!==f)return;
   if(ext==="md"&&typeof rich==="function"){el=mk("div","ap-txt");el.append(rich(t))}
   else{if(ext==="json"){try{t=JSON.stringify(JSON.parse(t),null,2)}catch(_){}}el=mk("pre","ap-pre",t.length>400000?t.slice(0,400000)+"\n… (suite non affichée)":t)}}
  else{el=mk("img","ap-i");el.alt=f.nom;el.src=q(f).replace("%s","vignette");el.onerror=()=>corps.replaceChildren(mk("div","ap-vide","Pas d'aperçu pour ce format. Utilise ↗ ou ⬇."))}
 }catch(_){el=mk("div","ap-vide","Aperçu impossible. Utilise ↗ ou ⬇.")}
 if(courant===f)corps.replaceChildren(el)}
function fermer(){courant=null;document.body.classList.remove("apercu");corps.replaceChildren();marquer()}
fer.onclick=fermer;document.addEventListener("keydown",e=>{if(e.key==="Escape"&&document.body.classList.contains("apercu"))fermer()});
function marquer(){for(const b of document.querySelectorAll(".fichiers button"))b.classList.toggle("on",!!courant&&b._f&&(b._f.path||b._f.url)===(courant.path||courant.url))}
window.apercu={ouvrir,fermer};

// ---------- repérage des fichiers cités ----------
const EXTS="pdf|docx?|xlsx?|xlsm|csv|pptx?|md|txt|json|png|jpe?g|webp|gif|mp4|mov|html?|rtf|odt|mp3|wav|m4a|numbers|pages|key";
const FIN=new RegExp("\\.(?:"+EXTS+")$","i"),NU=new RegExp("(?:~/|/)?[\\w.\\-+@é]+(?:/[\\w.\\-+@é]+)*\\.(?:"+EXTS+")(?![\\w/])","gi");
function refs(t){const out=new Set(),s=String(t||"");
 for(const m of s.matchAll(/`([^`\n]{3,260})`/g))if(FIN.test(m[1].trim())&&!/^https?:/i.test(m[1]))out.add(m[1].trim());
 for(const m of s.matchAll(/\]\(([^)\s]{3,260})\)/g))if(FIN.test(m[1])&&!/^https?:/i.test(m[1]))out.add(m[1]);
 for(const m of s.matchAll(/(?:^|[\s(])((?:~|\/Users)\/[^\n`"'<>|]{3,260}?\.(?:pdf|docx?|xlsx?|xlsm|csv|pptx?|md|txt|json|png|jpe?g|mp4|html?))(?=[\s.,;:)]|$)/gi))out.add(m[1].trim());
 for(const m of s.matchAll(NU)){const i=m.index;if(/[:\w]\/\/|www\./.test(s.slice(Math.max(0,i-8),i)))continue;out.add(m[0])}
 return [...out].filter(r=>r.length<260&&!/^\d+(\.\d+)*\.(md|txt)$/.test(r))}
const cache=new Map();let busy=false,again=false;
async function verifier(items){const need=[];for(const it of items)for(const r of it.refs){const k=(it.who||"")+"|"+r;if(!cache.has(k)){cache.set(k,null);need.push({ref:r,who:it.who||"",k})}}
 for(let i=0;i<need.length;i+=40){const lot=need.slice(i,i+40);
  try{const rep=await fetch("/apercu/verifier",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify({refs:lot.map(x=>({ref:x.ref,who:x.who}))})});
   const j=await rep.json();for(const f of j.fichiers||[]){const x=lot.find(y=>y.ref===f.ref);if(x)cache.set(x.k,f)}}catch(_){for(const x of lot)cache.delete(x.k)}}}
function pastilles(col,fichiers){col.querySelector(":scope > .fichiers")?.remove();if(!fichiers.length)return;const bar=mk("div","fichiers");
 for(const f of fichiers){const b=mk("button");b.type="button";b._f=f;b.title=f.path||f.nom;b.append(mk("span","",ICON[f.kind]||"📄"),mk("span","n",f.nom),mk("small","",f.taille!=null?taille(f.taille):""));b.onclick=()=>ouvrir(f);bar.append(b)}
 const acts=col.querySelector(":scope > .acts");acts?col.insertBefore(bar,acts):col.append(bar)}
async function scan(){if(typeof D==="undefined"||!D||!D.meeting)return;if(busy){again=true;return}busy=true;
 try{const m=D.meeting.current,chat=document.getElementById("chat");if(!m||!chat)return;
  if(scan.id!==m.id){if(scan.id!==undefined&&courant)fermer();scan.id=m.id}
  const rows=[...chat.querySelectorAll(":scope > .line")],msgs=m.messages,items=[];
  msgs.forEach((x,i)=>{if(x.who==="système"||x.kind==="consulte"||x.kind==="reponse"||!rows[i])return;const r=refs(x.text);items.push({i,who:x.who==="Owner"?(msgs.slice(0,i).reverse().find(y=>y.who!=="Owner"&&y.who!=="système")||{}).who:x.who,refs:r,x})});
  await verifier(items.filter(it=>it.refs.length));
  for(const it of items){const col=rows[it.i].querySelector(".col");if(!col)continue;const vus=new Set(),fs=[];
   for(const r of it.refs){const f=cache.get((it.who||"")+"|"+r);if(f&&!vus.has(f.path)){vus.add(f.path);fs.push(f)}}
   const x=it.x;if(x.kind==="rapport"&&x.rapport&&x.rapport.pdf&&!col.querySelector(".rpt"))fs.unshift({nom:(x.rapport.titre||"Résumé du pôle")+".pdf",kind:"pdf",ext:"pdf",url:"/media?i="+encodeURIComponent(x.rapport.pdf)});
   pastilles(col,fs)}
  marquer()}finally{busy=false;if(again){again=false;setTimeout(scan,50)}}}
let t=null;const plan=()=>{clearTimeout(t);t=setTimeout(scan,120)};
const chat=document.getElementById("chat");if(chat)new MutationObserver(plan).observe(chat,{childList:true});
setInterval(plan,4000);plan()})();
