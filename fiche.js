// Fiche employé : clic sur un employé (icône ou ligne) dans l'onglet Employés.
// Tout ce qui s'affiche vient d'OpenClaw ; ce qu'on enregistre est réécrit dans ses fichiers (AGENTS.md, openclaw.json).
(function(){
const mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const css=mk("style");css.textContent=`
#fiche{width:min(860px,94vw);max-height:90vh;padding:0;border:1px solid #333b4f;border-radius:16px;background:#141824;color:#eef1f8;overflow:hidden}
#fiche::backdrop{background:#05060bcc}
#fiche .fh{display:flex;gap:16px;align-items:center;padding:20px 22px;border-bottom:1px solid #262d3d;background:linear-gradient(120deg,#1b2233,#141824)}
#fiche .fh svg.av{width:64px;height:64px;flex:none}#fiche .fh h2{margin:0;font-size:20px;text-transform:none;letter-spacing:0}#fiche .fh p{margin:3px 0 0;color:#9aa4b8;font-size:13px}
#fiche .fx{margin-left:auto;display:flex;gap:8px}#fiche button{font:inherit;cursor:pointer;border-radius:9px;border:1px solid #333b4f;background:#1d2230;color:inherit;padding:7px 14px}
#fiche button.go{background:#4b53bc;border-color:#4b53bc;color:#fff}#fiche button:disabled{opacity:.5;cursor:default}
#fiche .fb{overflow:auto;max-height:calc(90vh - 170px);padding:18px 22px;display:grid;grid-template-columns:1fr 1fr;gap:16px}
#fiche .bx{background:#181d2a;border:1px solid #262d3d;border-radius:12px;padding:14px 16px}#fiche .bx.w{grid-column:1/-1}
#fiche h3{margin:0 0 10px;font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:#9aa4b8}
#fiche label{display:block;font-size:12px;color:#9aa4b8;margin:10px 0 4px}#fiche label:first-of-type{margin-top:0}
#fiche input,#fiche textarea,#fiche select{width:100%;box-sizing:border-box;font:inherit;font-size:14px;color:inherit;background:#0f131c;border:1px solid #333b4f;border-radius:8px;padding:8px 10px}
#fiche textarea{min-height:70px;resize:vertical}#fiche input:focus,#fiche textarea:focus,#fiche select:focus{outline:2px solid #4b53bc;border-color:#4b53bc}
#fiche dl{display:grid;grid-template-columns:auto 1fr;gap:6px 12px;margin:0;font-size:13px}#fiche dt{color:#9aa4b8}#fiche dd{margin:0;overflow-wrap:anywhere}
#fiche ul{margin:0;padding-left:18px;font-size:13px}#fiche li{margin:3px 0}#fiche code{font-size:12px;color:#b9c3d8}
#fiche .ff{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 22px;border-top:1px solid #262d3d}#fiche .ff small{color:#9aa4b8}
#fiche .msg{font-size:13px}#fiche .msg.ko{color:#ff8d8d}#fiche .msg.ok{color:#5be49a}
#fiche .said{font-size:13px;color:#c9d0e0;white-space:pre-wrap;max-height:140px;overflow:auto;border-left:2px solid #333b4f;padding-left:10px;margin:6px 0}
#fiche .mt{display:flex;flex-direction:column;align-items:center;padding:6px 0 2px}
#fiche .mn{display:flex;align-items:center;gap:8px;font:inherit;color:inherit;text-align:left;background:#0f131c;border:1px solid #333b4f;border-left:4px solid var(--c);border-radius:10px;padding:6px 10px 6px 6px;min-width:170px;max-width:210px}
#fiche button.mn{cursor:pointer}#fiche button.mn:hover{border-color:#6f78d8;border-left-color:var(--c);background:#151b29}#fiche .mn svg.av{width:28px;height:28px;flex:none}
#fiche .mn span{min-width:0}#fiche .mn small{display:block;font-size:10px;text-transform:uppercase;letter-spacing:.05em;color:#8b93a7}#fiche .mn b{display:block;font-size:13px;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#fiche .mj{width:28px;height:28px;border-radius:50%;background:#d4a84b;color:#10141c;display:flex;align-items:center;justify-content:center;font-weight:700;flex:none}
#fiche .mn.me{background:#262c5a;border-color:#6f78d8;border-left-color:var(--c);box-shadow:0 0 0 3px #4b53bc55;min-width:200px}#fiche .mn.peer{opacity:.75}#fiche .mn.peer:hover{opacity:1}
#fiche .ms{width:2px;height:16px;background:#3a4256}
#fiche .mrow{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;position:relative;padding-top:10px;border-top:2px solid #3a4256;align-items:center}
#fiche .mrow.down .mn{min-width:150px}#fiche .mrow.flat{border-top:0;padding-top:6px}#fiche .mpeers{margin-top:14px;padding-top:10px;border-top:1px dashed #333b4f}#fiche .mpeers>small{font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#8b93a7}#fiche .mn.peer{min-width:0;padding:4px 10px 4px 4px}#fiche .mn.peer svg.av{width:22px;height:22px}#fiche .mmore{font-size:12px;color:#8b93a7;margin:8px 0 0;text-align:center}
#fiche .orow{display:grid;grid-template-columns:110px 1fr;gap:10px;align-items:start;margin:8px 0}#fiche .orow small{color:#9aa4b8;padding-top:7px}#fiche .ol{display:flex;flex-wrap:wrap;gap:6px}
#fiche .oc{display:inline-flex;align-items:center;gap:6px;font-size:13px;padding:4px 10px 4px 4px;border-radius:20px;border:1px solid #333b4f;background:#0f131c;color:inherit}#fiche button.oc:hover{border-color:#4b53bc}#fiche .oc.me{background:#4b53bc;border-color:#4b53bc;color:#fff}#fiche .oc svg.av{width:22px;height:22px}#fiche .bx p.dim{font-size:12px;color:#9aa4b8;margin:4px 0 0}
#staff .fav{display:inline-flex;vertical-align:middle;margin-right:8px;padding:0;border:0;background:none;cursor:pointer;border-radius:50%}#staff .fav svg.av{width:28px;height:28px}#staff .fav:focus-visible{outline:2px solid #8fb8ff}
#fiche .jf{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}#fiche .jf button{padding:4px 10px;font-size:12px;border-radius:20px}#fiche .jf button[aria-pressed=true]{background:#4b53bc;border-color:#4b53bc;color:#fff}
#fiche .jl{list-style:none;padding:0;margin:0;max-height:260px;overflow:auto;border:1px solid #262d3d;border-radius:10px}
#fiche .jl li{margin:0;border-bottom:1px solid #222838}#fiche .jl li:last-child{border-bottom:0}
#fiche .jl button{width:100%;display:grid;grid-template-columns:110px 1fr auto;gap:10px;align-items:center;text-align:left;border:0;border-radius:0;background:none;padding:8px 12px}#fiche .jl button:hover{background:#1d2333}
#fiche .jt{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#9aa4b8}#fiche .jl b{font-weight:500;font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#fiche .jl small{color:#8b93a7;font-size:12px;white-space:nowrap}
#fiche .jv{border:1px solid #262d3d;border-radius:10px;margin-top:10px;max-height:460px;overflow:auto;padding:10px 12px;background:#10141d}
#fiche .jm{margin:8px 0;padding:8px 10px;border-radius:10px;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;max-width:92%}
#fiche .jm.user{background:#1f2540;margin-left:auto;border:1px solid #333b6a}#fiche .jm.assistant{background:#181d2a;border:1px solid #262d3d}
#fiche .jm small{display:block;color:#8b93a7;font-size:11px;margin-bottom:4px}#fiche .jm i{display:block;color:#8b93a7;font-size:11px;margin-top:4px;font-style:normal}
@media(max-width:700px){#fiche .fb{grid-template-columns:1fr}}`;document.head.append(css);
const dlg=mk("dialog");dlg.id="fiche";dlg.setAttribute("aria-label","Fiche employé");document.body.append(dlg);
const when=t=>t?new Date(t).toLocaleString("fr-FR",{dateStyle:"short",timeStyle:"short"}):"—";
const poleName=id=>(typeof NAMES!=="undefined"&&NAMES[id])||id;
const isEmp=id=>!!(typeof empOf==="function"&&empOf(id));
const pic=(id,pole)=>typeof avatar==="function"?avatar(typeof LOOK!=="undefined"&&LOOK[id]?id:pole):mk("span");
const CEO_ID=typeof CEO!=="undefined"?CEO:"";
const label=x=>x.id&&isEmp(x.id)?x.nom:poleName(x.id)===x.id?x.nom:(x.id===CEO_ID?"CEO":"Manager "+poleName(x.id));
function orgBox(f){const b=mk("div","bx w org");b.append(mk("h3",null,"Organigramme personnel"));const tree=mk("div","mt");
 const C=id=>typeof COLORS!=="undefined"&&COLORS[id]||"#9aa4b8";
 const node=(x,lvl,cls,color)=>{const me=cls==="me",isJ=x.id==="owner",c=mk(!me&&!isJ?"button":"div","mn "+(cls||""));if(c.tagName==="BUTTON"){c.type="button";c.title="Ouvrir sa fiche";c.onclick=()=>open(x.id)}
  c.style.setProperty("--c",isJ?"#d4a84b":color);if(isJ)c.append(mk("span","mj",(QG.owner||"?")[0].toUpperCase()));else c.append(pic(x.id,isEmp(x.id)?(x.pole||x.id):x.id));
  const t=mk("span");t.append(mk("small",null,lvl),mk("b",null,isJ?QG.owner:me?(!f.lecture?f.poste:label({id:f.id,nom:f.nom})):label(x)));c.append(t);return c};
 const stem=()=>mk("div","ms"),myPole=!f.lecture?f.manager:f.id;
 [...f.org.haut].reverse().forEach(x=>{tree.append(node(x,x.niveau+(x.niveau==="N+1"?" · responsable direct":""),"",C(x.id)),stem())});
 tree.append(node({id:f.id,nom:f.nom,pole:myPole},"N · cette fiche","me",C(myPole)));
 if(f.org.bas.length){tree.append(stem());const d=mk("div","mrow down");f.org.bas.forEach(x=>d.append(node({...x,pole:f.id},"N-1","sub",C(f.id===CEO_ID?x.id:f.id))));tree.append(d)}
 else tree.append(mk("p","mmore","Aucun N-1 : exécutant, il ne délègue pas."));
 b.append(tree);
 if(f.org.pairs.length){const p=mk("div","mpeers");p.append(mk("small",null,"Au même niveau ("+f.org.pairs.length+")"));const l=mk("div","mrow flat");f.org.pairs.forEach(x=>l.append(node({...x,pole:myPole},"Collègue","peer",C(isEmp(x.id)?myPole:x.id))));p.append(l);b.append(p)}
 return b}
function fbBox(f){const b=mk("div","bx w");b.append(mk("h3",null,"Feedback reçu"));
 if(f.feedback){const d=mk("div","said");d.textContent=f.feedback;d.style.maxHeight="180px";mdify(d);b.append(d)}else b.append(mk("p","dim","Pas encore de feedback : il arrivera après sa prochaine tâche ou la revue du vendredi."));return b}
const JT={reunion:"Réunion",automatisation:"Automatisation",ticket:"Ticket IT",delegation:"Tâche déléguée",principale:"Conversation",systeme:"Système",autre:"Autre"};
function extBox(id){const b=mk("div","bx w");b.append(mk("h3",null,"Extensions connectées"));const st=mk("p","dim","Vérification…"),row=mk("div");row.style.cssText="display:flex;flex-wrap:wrap;gap:8px";b.append(st,row);
 const dot={ok:"#35c27a",warn:"#f0a528",ko:"#e5484d"};let tries=0;
 const load=()=>fetch("/extensions/agent?id="+encodeURIComponent(id),{cache:"no-store"}).then(r=>r.json()).then(j=>{if(!b.isConnected&&tries)return;
  row.replaceChildren(...j.items.map(x=>{const c=mk("span");c.title=x.groupe+" · "+x.detail;c.style.cssText="display:inline-flex;align-items:center;gap:7px;border:1px solid #2c3550;border-radius:10px;padding:5px 10px;font-size:13px";
   const l=mk("span");l.style.cssText="width:22px;height:22px;border-radius:6px;background:#fff;color:#1a1f2b;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:12px;overflow:hidden";
   const i=mk("img");i.alt="";i.referrerPolicy="no-referrer";i.width=i.height=16;i.onerror=()=>{l.textContent=x.nom[0]};i.src="https://www.google.com/s2/favicons?sz=64&domain="+x.domaine;l.append(i);
   const d=mk("i");d.style.cssText="width:9px;height:9px;border-radius:50%;background:"+(dot[x.etat]||"#6b7488");d.setAttribute("aria-label",x.etat==="ok"?"connecté":"à vérifier");c.append(l,mk("span",null,x.nom),d);return c}));
  st.textContent=j.en_cours?"Vérification en cours…":j.items.length?"Point vert : connecté. Orange : à vérifier. Rouge : en panne.":"Aucune extension pour cet agent.";
  if(j.en_cours&&tries++<30)setTimeout(load,4000)}).catch(()=>{st.textContent="Le serveur du QG ne répond pas."});load();return b}
function journalBox(id){const b=mk("div","bx w");b.append(mk("h3",null,"Journal de travail (toutes ses conversations OpenClaw)"));const st=mk("p","dim","Chargement…");const lk=mk("a",null,"📁 Voir ses livrables (vidéos, photos, documents)");lk.href="/livrables?agent="+encodeURIComponent(id);lk.style.color="#9fd4ff";lk.dataset.livrables="1";lk.onclick=e=>{if(typeof openLivrables!=="function")return;e.preventDefault();dlg.close();openLivrables(id)};b.append(lk,st);
 const view=mk("div","jv");view.hidden=true;
 fetch("/journal?id="+encodeURIComponent(id),{cache:"no-store"}).then(r=>r.json()).then(j=>{
  if(j.error){st.textContent=j.error;return}
  const all=j.sessions;if(!all.length){st.textContent="Aucune conversation enregistrée : cet agent n'a encore reçu aucune tâche.";return}
  const types=[...new Set(all.map(x=>x.type))],bar=mk("div","jf"),ul=mk("ul","jl");let cur="tout";
  const draw=()=>{ul.replaceChildren();all.filter(x=>cur==="tout"?x.type!=="systeme":x.type===cur).forEach(x=>{const li=mk("li"),bt=mk("button");bt.type="button";
    bt.append(mk("span","jt",JT[x.type]||x.type),mk("b",null,x.titre),mk("small",null,when(x.at)+" · "+x.messages+" msg"+(x.etat==="failed"?" · échec":x.etat==="running"?" · en cours":"")));bt.title=x.titre;bt.onclick=()=>show(x);li.append(bt);ul.append(li)});
   if(!ul.children.length)ul.append(mk("li",null,"Rien dans cette catégorie."))};
  const chip=(k,l)=>{const c=mk("button",null,l);c.type="button";c.setAttribute("aria-pressed",k===cur);c.onclick=()=>{cur=k;bar.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed",x===c));draw()};bar.append(c)};
  chip("tout","Tout ("+all.filter(x=>x.type!=="systeme").length+")");types.forEach(t=>chip(t,(JT[t]||t)+" ("+all.filter(x=>x.type===t).length+")"));
  st.textContent=all.length+" conversations. Clique sur une ligne pour lire l'échange.";b.append(bar,ul,view);draw()}).catch(()=>{st.textContent="Le serveur du QG ne répond pas."});
 async function show(x){view.hidden=false;view.replaceChildren(mk("p","dim","Chargement de « "+x.titre+" »…"));
  let j;try{j=await(await fetch("/journal?id="+encodeURIComponent(id)+"&key="+encodeURIComponent(x.key),{cache:"no-store"})).json()}catch(_){j={error:"Le serveur du QG ne répond pas."}}
  view.replaceChildren(mk("h3",null,x.titre));if(j.error){view.append(mk("p","msg ko",j.error));return}
  j.messages.forEach(m=>{const d=mk("div","jm "+m.role);d.append(mk("small",null,(m.role==="user"?"Consigne reçue":"Réponse de l'agent")+" · "+when(m.at)));
   if(m.texte)d.append(document.createTextNode(m.texte.length>3000?m.texte.slice(0,3000)+"…":m.texte));if(m.outils.length)d.append(mk("i",null,"Outils utilisés : "+m.outils.join(", ")));mdify(d);view.append(d)});
  if(!j.messages.length)view.append(mk("p","dim","Aucun message lisible."));view.scrollTop=view.scrollHeight;view.scrollIntoView({block:"nearest",behavior:"smooth"})}
 return b}
function field(sec,label,el){const l=mk("label",null,label);const id="f-"+Math.random().toString(36).slice(2);l.htmlFor=id;el.id=id;sec.append(l,el);return el}
async function open(id,pole,i){dlg.replaceChildren(mk("p","msg","Chargement de la fiche…"));if(!dlg.open)dlg.showModal();
 let f;try{f=await(await fetch("/fiche?id="+encodeURIComponent(id),{cache:"no-store"})).json()}catch(_){f={error:"Le serveur du QG ne répond pas."}}
 if(f.error){dlg.replaceChildren(mk("p","msg ko",f.error));const c=mk("button",null,"Fermer");c.onclick=()=>dlg.close();dlg.append(c);return}
 const head=mk("div","fh"),t=mk("div");t.append(mk("h2",null,f.poste),mk("p",null,poleName(f.manager)+" · N+1 : "+poleName(f.manager)+" · OpenClaw : "+f.id));
 const fx=mk("div","fx"),bureau=mk("button",null,"Voir au bureau"),close=mk("button",null,"Fermer");bureau.onclick=()=>{dlg.close();if(typeof openPole==="function"&&pole)openPole(pole,i)};close.onclick=()=>dlg.close();fx.append(bureau,close);
 head.append(pic(f.id,f.manager),t,fx);
 const body=mk("div","fb");
 if(f.lecture){t.firstChild.textContent=f.id===CEO_ID?"CEO":"Manager du pôle "+poleName(f.id);t.lastChild.textContent="Identifiant OpenClaw "+f.id+" · modèle "+f.modele;bureau.hidden=true;
  const s=mk("div","bx w");s.append(mk("h3",null,"Fichiers OpenClaw"));const d=mk("dl");d.append(mk("dt",null,"Consignes"),mk("dd",null,f.consignesFichier),mk("dt",null,"Peut déléguer à"),mk("dd",null,f.peutDeleguerA.join(", ")||"personne"));s.append(d);
  body.append(extBox(f.id),journalBox(f.id),orgBox(f),fbBox(f),s);dlg.replaceChildren(head,body);return}
 const s1=mk("div","bx");s1.append(mk("h3",null,"Poste et mission"));
 const poste=field(s1,"Poste",mk("input"));poste.value=f.poste;poste.maxLength=60;
 const mission=field(s1,"Mission (résumé affiché dans le QG)",mk("input"));mission.value=f.mission;mission.maxLength=160;
 const s2=mk("div","bx");s2.append(mk("h3",null,"Expertise"));
 const exp=field(s2,"Compétences et domaine d'expertise",mk("textarea"));exp.value=f.expertise;exp.maxLength=400;
 const liv=field(s2,"Livrable attendu",mk("input"));liv.value=f.livrable;liv.maxLength=200;
 const s3=mk("div","bx w");s3.append(mk("h3",null,"Consignes particulières"));
 const cons=field(s3,"Ajoutées à ses consignes OpenClaw (lues à chaque mission). Elles n'ajoutent aucune autorisation de publier, envoyer ou dépenser.",mk("textarea"));cons.value=f.consignes;cons.maxLength=1200;cons.placeholder="Ex. : toujours proposer 3 options classées, citer ses sources…";
 const s4=mk("div","bx");s4.append(mk("h3",null,"Moteur OpenClaw"));
 const sel=field(s4,"Modèle",mk("select"));for(const m of f.modeles.includes(f.modele)?f.modeles:[f.modele,...f.modeles]){const o=mk("option",null,m);o.value=m;o.selected=m===f.modele;sel.append(o)}
 const dl=mk("dl");const row=(k,v)=>dl.append(mk("dt",null,k),mk("dd",null,v));
 row("Compte ChatGPT",(f.comptes.join(", ")||"hérité du CEO").replace(/^openai:/,""));row("Reçoit ses tâches de",f.deleguePar.map(poleName).join(", ")||"personne");
 row("Peut déléguer à",f.peutDeleguerA.length?f.peutDeleguerA.join(", "):"personne (exécutant)");
 row("Outils",Object.keys(f.outils).length?JSON.stringify(f.outils):"outils standard d'OpenClaw");s4.append(mk("label",null,"Branchements (lecture seule)"),dl);
 const s5=mk("div","bx");s5.append(mk("h3",null,"Activité réelle"));
 const ul=mk("ul");(f.travail.length?f.travail:[{titre:"Aucune mission enregistrée",etat:"",at:0}]).slice(0,6).forEach(w=>ul.append(mk("li",null,w.titre+(w.etat?" · "+({done:"terminée",running:"en cours",failed:"échec"}[w.etat]||w.etat):"")+(w.at?" · "+when(w.at):""))));s5.append(ul);
 if(f.automatisations.length){s5.append(mk("label",null,"Automatisations qui le mobilisent"));const u=mk("ul");f.automatisations.forEach(a=>u.append(mk("li",null,a.nom+(a.active?"":" (en pause)"))));s5.append(u)}
 const said=f.dit.find(x=>!/^#/.test(x.texte));if(said){s5.append(mk("label",null,"Dernier compte rendu ("+when(said.at)+")"),mdify(mk("div","said",said.texte)))}
 const s6=mk("div","bx w");s6.append(mk("h3",null,"Fichiers OpenClaw"));const d2=mk("dl");d2.append(mk("dt",null,"Dossier"),mk("dd",null,f.dossier),mk("dt",null,"Consignes"),mk("dd",null,f.consignesFichier));s6.append(d2);
 body.append(extBox(f.id),journalBox(f.id),orgBox(f),fbBox(f),s1,s2,s3,s4,s5,s6);
 const foot=mk("div","ff"),msg=mk("span","msg"),note=mk("small",null,"Enregistrer réécrit ses consignes dans OpenClaw (une copie de l'ancienne version est gardée)."),save=mk("button","go","Enregistrer dans OpenClaw");
 const left=mk("div");left.append(msg,mk("br"),note);foot.append(left,save);
 save.onclick=async()=>{save.disabled=true;msg.className="msg";msg.textContent="Enregistrement…";
  try{const r=await fetch("/fiche",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify({id:f.id,poste:poste.value,mission:mission.value,expertise:exp.value,livrable:liv.value,consignes:cons.value,modele:sel.value})});
   const o=await r.json();if(!r.ok)throw new Error(o.error||"Refusé");msg.className="msg ok";msg.textContent="Enregistré. OpenClaw l'appliquera dès sa prochaine mission"+(o.modele?" (nouveau modèle actif).":".");t.firstChild.textContent=poste.value}
  catch(e){msg.className="msg ko";msg.textContent=e instanceof TypeError?"Le serveur du QG ne répond pas.":e.message}save.disabled=false};
 dlg.replaceChildren(head,body,foot)}
window.openFiche=open;
// Pôles en détail : clic sur l'icône du manager = sa fiche
document.addEventListener("click",e=>{const top=e.target.closest(".ptop svg.av");if(!top)return;const card=top.closest(".pcard[data-id]");const id=card&&card.dataset.id;if(id){e.stopPropagation();open(id)}},true);
// Onglet Employés : icône cliquable sur chaque ligne, et clic sur la ligne = fiche
function idOf(tr){const a=window.__lastD&&window.__lastD[0].agents[tr.dataset.pole];const r=a&&a.roles[+tr.dataset.i];return r&&r[2]}
function decorate(){document.querySelectorAll("#staff tr[data-pole]").forEach(tr=>{const id=idOf(tr);if(!id||tr.querySelector(".fav"))return;const td=tr.children[1];if(!td)return;
 const b=mk("button","fav");b.type="button";b.title="Ouvrir la fiche";b.setAttribute("aria-label","Ouvrir la fiche de "+td.textContent);b.append(pic(id,tr.dataset.pole));td.prepend(b)})}
const st=document.getElementById("staff");
if(st){new MutationObserver(decorate).observe(st,{childList:true,subtree:true});
 st.addEventListener("click",e=>{const tr=e.target.closest("tr[data-pole]");const id=tr&&idOf(tr);if(!id)return;e.stopImmediatePropagation();open(id,tr.dataset.pole,+tr.dataset.i)},true)}
})();
