// Historique à gauche de la vue Conversations, comme une messagerie : liste, menu « ⋯ », dossiers, archives
(function(){
const make=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const box=make("aside");box.id="fils";box.setAttribute("aria-label","Historique des conversations");
const fresh=make("button","fnew","✎  Nouvelle conversation"),search=make("input"),mode=make("select"),add=make("button","","＋ Dossier"),list=make("div","flist"),menu=make("div");
search.type="search";search.placeholder="Rechercher";search.setAttribute("aria-label","Rechercher une conversation");mode.setAttribute("aria-label","Classement");
for(const[v,l]of[["recent","Par date"],["week","Par semaine"],["month","Par mois"],["year","Par année"],["folder","Par dossier"]])mode.append(new Option(l,v));
const tools=make("div","ftools");tools.append(mode,add);menu.id="fmenu";menu.hidden=true;box.append(fresh,search,tools,list);document.body.append(box,menu);
let data={items:[],folders:[]},sig="",open=null,archivesOpen=false,note="";
async function post(b){try{const r=await fetch("/fils",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify(b)}),j=await r.json();if(!r.ok)throw new Error(j.error);note="";sig="";await load();return j}catch(e){note=e.message;draw()}}
function group(c){if(mode.value==="folder")return(data.folders.find(f=>f.id===c.folder)||{}).name||"Sans dossier";
 const d=new Date(c.updated);d.setHours(0,0,0,0);const f=o=>d.toLocaleDateString("fr-FR",o),t=new Date();t.setHours(0,0,0,0);const n=Math.round((t-d)/864e5);
 if(mode.value==="year")return String(d.getFullYear());if(mode.value==="month")return f({month:"long",year:"numeric"});
 if(mode.value==="week"){d.setDate(d.getDate()-(d.getDay()+6)%7);return"Semaine du "+f({day:"numeric",month:"long"})}
 return n<=0?"Aujourd'hui":n===1?"Hier":n<=7?"7 derniers jours":n<=30?"30 derniers jours":f({month:"long",year:"numeric"})}
function row(c){const line=make("div","frow"+(open===c.id?" on":"")),b=make("button","ftitle",(c.busy?"● ":"")+c.title),more=make("button","fmore","⋯");b.title=c.title+" · "+c.type;b.onclick=e=>{if(!e.ctrlKey)read(c)};
 more.setAttribute("aria-label","Options de « "+c.title+" »");more.onclick=e=>{e.stopPropagation();options(c,more)};line.append(b,more);
 // clic droit (ou Ctrl+clic) sur la ligne : le même menu, à l'endroit du curseur
 line.oncontextmenu=e=>{e.preventDefault();e.stopPropagation();options(c,{getBoundingClientRect:()=>({left:Math.min(e.clientX,innerWidth-220),bottom:e.clientY})})};
 return line}
function draw(){list.replaceChildren();if(note)list.append(make("p","fnote",note));
 const q=search.value.trim().toLowerCase(),match=data.items.filter(c=>c.title.toLowerCase().includes(q)),live=match.filter(c=>!c.archived),old=match.filter(c=>c.archived),groups=new Map();
 for(const c of live){const g=group(c);groups.set(g,[...(groups.get(g)||[]),c])}
 if(mode.value==="folder"&&!q)for(const f of data.folders)if(!groups.has(f.name))groups.set(f.name,[]);
 for(const[g,items]of groups){list.append(make("h4","",g));items.forEach(c=>list.append(row(c)))}
 if(!live.length)list.append(make("p","fnote","Aucune conversation"));
 const arch=make("button","farch",(archivesOpen||q?"▾":"▸")+"  Archivées ("+old.length+")");arch.onclick=()=>{archivesOpen=!archivesOpen;draw()};list.append(arch);if(archivesOpen||q)old.forEach(c=>list.append(row(c)))}
function options(c,anchor){menu.replaceChildren();const item=(label,run,cls)=>{const b=make("button",cls||"",label);b.onclick=e=>{e.stopPropagation();run(b)};menu.append(b);return b};
 item("Renommer",()=>rename(c));
 item(c.archived?"Désarchiver":"Archiver",()=>{menu.hidden=true;post({kind:"archive",id:c.id,value:!c.archived})});
 item("Déplacer vers…",()=>{menu.replaceChildren();for(const f of[{id:"",name:"Sans dossier"},...data.folders])item((c.folder===f.id?"✓ ":"")+f.name,()=>{menu.hidden=true;post({kind:"move",id:c.id,folder:f.id})})});
 item("Supprimer",b=>{if(!b.dataset.sure){b.dataset.sure=1;b.textContent="Supprimer définitivement ?";return}menu.hidden=true;post({kind:"delete",id:c.id})},"danger");
 const r=anchor.getBoundingClientRect();menu.hidden=false;menu.style.left=r.left+"px";menu.style.top=Math.min(r.bottom+4,innerHeight-menu.offsetHeight-8)+"px"}
function rename(c){menu.replaceChildren();const i=make("input"),ok=make("button","","Enregistrer");i.value=c.title;i.setAttribute("aria-label","Nouveau titre");
 const go=()=>{if(i.value.trim()){menu.hidden=true;post({kind:"rename",id:c.id,text:i.value.trim()})}};ok.onclick=go;i.onkeydown=e=>{if(e.key==="Enter")go()};menu.append(i,ok);i.focus();i.select()}
// même écran pour tout : les bots en haut, le fil en dessous
async function read(c){if(await post({kind:"open",id:c.id})){open=c.id;setTo("");draw();now()}}
fresh.onclick=async()=>{if(await post({kind:"new"})){open=null;draw();D.meeting.current=null;setTo("equipe");now()}};
async function now(){try{const d=await(await fetch("/api",{cache:"no-store"})).json();D.meeting=d.meeting;renderMeeting(D)}catch(_){}}
async function load(){if(!document.body.classList.contains("fullchat")){menu.hidden=true;return}
 open=D&&D.meeting.current?D.meeting.current.id:null;
 try{const j=await(await fetch("/fils",{cache:"no-store"})).json(),s=JSON.stringify(j)+open;if(s!==sig){sig=s;data=j;draw()}}catch(_){}}
add.onclick=e=>{e.stopPropagation();menu.replaceChildren();const i=make("input"),ok=make("button","","Créer le dossier");i.placeholder="Nom du dossier";const go=()=>{if(i.value.trim()){menu.hidden=true;mode.value="folder";post({kind:"folder-new",text:i.value.trim()})}};ok.onclick=go;i.onkeydown=ev=>{if(ev.key==="Enter")go()};menu.append(i,ok);const r=add.getBoundingClientRect();menu.hidden=false;menu.style.left=r.left+"px";menu.style.top=r.bottom+4+"px";i.focus()};
document.addEventListener("click",e=>{if(!e.ctrlKey&&!menu.contains(e.target))menu.hidden=true});document.addEventListener("keydown",e=>{if(e.key==="Escape")menu.hidden=true});
mode.onchange=draw;search.oninput=draw;window.addEventListener("hashchange",load);setInterval(load,4000);load();
// bascule immédiate, sans attendre le prochain rafraîchissement
const css=make("style");css.textContent=`#past{display:none!important}
#fils{display:none}#fmenu[hidden]{display:none}body.fullchat #fils{display:flex;position:fixed;left:210px;top:0;bottom:0;width:260px;z-index:20;flex-direction:column;gap:8px;padding:12px 8px;background:#0b0e14;border-right:1px solid var(--line)}
body.fullchat #teams{left:470px!important}#fils button,#fils select,#fils input,#fmenu button,#fmenu input,#fmenu select{font:inherit;font-size:13.5px;color:var(--txt)}
.fnew{display:block;width:100%;text-align:left;background:none;cursor:pointer;color:var(--txt);text-decoration:none;font-size:14px;font-weight:600;padding:10px 12px;border:1px solid var(--line);border-radius:10px}.fnew:hover,.frow:hover,.farch:hover{background:#1b2130}
#fils input{background:#151a25;border:1px solid var(--line);border-radius:10px;padding:8px 11px}.ftools{display:flex;gap:6px}.ftools select{flex:1;min-width:0}#fils select,.ftools button{background:transparent;border:0;border-radius:8px;padding:4px 6px;color:var(--dim)!important;cursor:pointer}
.flist{overflow:auto;flex:1}.flist h4{margin:16px 10px 4px;font-size:12px;font-weight:600;color:var(--dim)}.fnote{margin:8px 10px;color:var(--dim);font-size:13px}
.frow{display:flex;align-items:center;border-radius:9px}.frow.on{background:#232a3b}#fils .ftitle{flex:1;min-width:0;text-align:left;background:none;border:0;padding:8px 10px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;cursor:pointer}
#fils .fmore{background:none;border:0;padding:4px 9px;cursor:pointer;opacity:0}.frow:hover .fmore,.frow.on .fmore,.fmore:focus-visible{opacity:1}@media(hover:none){#fils .fmore{opacity:1}}
#fils .farch{display:block;width:100%;text-align:left;background:none;border:0;border-top:1px solid var(--line);margin-top:14px;padding:10px;cursor:pointer;color:var(--dim)}
#fmenu{position:fixed;z-index:80;display:flex;flex-direction:column;gap:2px;min-width:200px;max-height:60vh;overflow:auto;padding:6px;background:#1c2231;border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 30px #0009}
#fmenu button{text-align:left;background:none;border:0;border-radius:8px;padding:8px 10px;cursor:pointer}#fmenu button:hover{background:#2b3346}#fmenu .danger{color:#ff8d8d}#fmenu input{background:#10141d;border:1px solid var(--line);border-radius:8px;padding:8px}
@media(max-width:900px){body.fullchat #fils{left:60px;width:170px}body.fullchat #teams{left:230px!important}}`;document.head.append(css)})();
