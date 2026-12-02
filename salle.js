// Salle de réunion en grand : les managers arrivent, la caméra zoome, le tableau résume qui dit quoi à qui
(function(){
const make=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const css=make("style");css.textContent=`#salle{position:fixed;inset:0;z-index:60;background:#10141d;display:grid;grid-template-columns:minmax(0,1fr) 380px;grid-template-rows:auto minmax(0,1fr) auto;transform-origin:50% 35%;animation:zoomin .9s cubic-bezier(.2,.8,.2,1)}#salle[hidden],#rejoindre[hidden]{display:none}
@keyframes zoomin{from{transform:scale(.15);opacity:0}to{transform:scale(1);opacity:1}}@media(prefers-reduced-motion:reduce){#salle{animation:none}}
#salle header{grid-column:1/-1;display:flex;gap:16px;align-items:center;padding:12px 20px;border-bottom:1px solid var(--line)}#salle header b{flex:1;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}.chrono{font-variant-numeric:tabular-nums;color:#ffd97a}
#salle .scene{min-height:0;padding:10px}#salle .scene svg{width:100%;height:100%}#board{border-left:1px solid var(--line);overflow:auto;padding:14px;background:#f4f6fa;color:#1a1f2b}#board h4{margin:6px 0 8px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#5b6478}
.idea{background:#fff;border-left:5px solid var(--c);border-radius:8px;padding:8px 10px;margin-bottom:8px;box-shadow:0 1px 3px #0002}.idea small{display:block;color:#5b6478}.now{white-space:pre-wrap;background:#fff8dc;border-radius:8px;padding:10px;margin-bottom:12px;font-size:14px}
#salle footer{grid-column:1/-1;display:flex;gap:8px;padding:12px 20px;border-top:1px solid var(--line)}#salle input{flex:1;min-width:0;font:inherit;color:var(--txt);background:#1a2030;border:1px solid var(--line);border-radius:10px;padding:9px 12px}
#salle button,#rejoindre{font:inherit;cursor:pointer;color:var(--txt);background:#252c3b;border:1px solid var(--line);border-radius:10px;padding:8px 13px}#rejoindre{position:fixed;right:24px;bottom:80px;z-index:59;background:#4b53bc}
#salle .qui{cursor:pointer}#salle .qui:hover{stroke:#ffd97a;stroke-width:3}#at-salle{position:absolute;left:20px;bottom:64px;display:flex;flex-direction:column;max-height:45vh;overflow:auto;min-width:210px;padding:6px;background:#1c2231;border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 30px #0009;z-index:2}#at-salle[hidden]{display:none}#salle #at-salle button{text-align:left;background:none;border:0}#salle #at-salle button.on,#salle #at-salle button:hover{background:#2b3346}
#board .ag{list-style:none;margin:0 0 12px;padding:0}#board .ag li{display:flex;gap:8px;align-items:flex-start;padding:6px 8px;border-radius:8px;margin-bottom:4px;background:#fff;font-size:14px}#board .ag li.cur{background:#fff3c4;font-weight:700}#board .ag li .st{flex:none;width:20px;text-align:center}#board .ag li small{display:block;font-weight:400;color:#5b6478}
#board .arb{background:#1f2a44;color:#fff;border-radius:12px;padding:12px;margin-bottom:12px}#board .arb b{display:block;margin-bottom:8px}#board .arb button{display:block;width:100%;text-align:left;margin:6px 0;background:#2c3a5e;color:#fff;border:1px solid #4b5b85;border-radius:9px;padding:8px 10px;font-size:14px;line-height:1.35}#board .arb button.reco{border-color:#ffd97a;box-shadow:0 0 0 1px #ffd97a}#board .arb button:hover{background:#3a4c7a}#board .arb .row2{display:flex;gap:6px}#board .arb .row2 button{text-align:center}
#board .apa{background:#0f1420;color:#cfe3ff;border-radius:10px;padding:10px;margin-bottom:12px;font:13px/1.45 ui-monospace,Menlo,monospace}#board .apa .h{color:#ffd97a;margin-bottom:6px;font-weight:700}#board .apa pre{margin:0;white-space:pre-wrap;font:inherit}
.dots::after{content:"";animation:dots 1.2s steps(4) infinite}@keyframes dots{0%{content:""}25%{content:"."}50%{content:".."}75%{content:"..."}}
#board .act{background:#fff;border-radius:8px;padding:7px 9px;margin-bottom:6px;font-size:13px;border-left:4px solid #35c27a}#board .act small{color:#5b6478;display:block}
#board .prop{background:#e9f7ef;border:1px solid #35c27a;border-radius:10px;padding:10px;margin-bottom:12px}#board .prop button{margin-top:8px;background:#35c27a;color:#fff;border:0}
@media(max-width:820px){#salle{grid-template-columns:1fr;grid-template-rows:auto 45% minmax(0,1fr) auto}#board{border-left:0;grid-column:1}}`;document.head.append(css);
const root=make("div");root.id="salle";root.hidden=true;root.setAttribute("role","dialog");root.setAttribute("aria-label","Salle de réunion");
const head=make("header"),title=make("b"),talk=make("span","chrono"),total=make("span","chrono"),less=make("button","","Réduire"),hear=make("button","","🔊 Écouter la réunion"),trb=make("button","","Transcript");
hear.setAttribute("aria-pressed","false");trb.setAttribute("aria-pressed","false");hear.title="Lire la réunion à voix haute depuis le début, une voix par intervenant, puis suivre en direct";
head.append(title,talk,total,hear,trb,less);
const scene=make("div","scene"),board=make("div");board.id="board";
const foot=make("footer"),input=make("input"),send=make("button","","Intervenir"),wrap=make("button","","Conclure maintenant"),end=make("button","","Clore la réunion"),note=make("span","dim");input.placeholder="Écris à la table, ou @ / clic sur un manager pour lui parler";input.setAttribute("aria-label","Ton intervention");foot.append(input,send,wrap,end,note);
// « @ » comme dans les conversations : clic sur un manager, ou on tape @ et on choisit
const at=make("div");at.id="at-salle";at.hidden=true;root.append(at);let pick=0,choices=[];
const people=()=>[CEO,...D.meeting.managers.filter(id=>id!==CEO)];
const label=id=>typeof who==="function"?who(id)[0]:NAMES[id]||id;const tint=id=>COLORS[id]||(typeof who==="function"?who(id)[2]:"#9aa4b8");
function mention(id){const rest=input.value.replace(/^@\S*\s*/,"");input.value="@"+label(id)+" "+rest;at.hidden=true;input.focus()}
function suggest(){const m=input.value.match(/^@(\S*)$/);if(!m){at.hidden=true;return}
 const q=m[1].toLowerCase();choices=people().filter(id=>label(id).toLowerCase().startsWith(q));pick=Math.min(pick,Math.max(0,choices.length-1));
 at.replaceChildren(...choices.map((id,i)=>{const b=make("button",i===pick?"on":"",label(id));b.type="button";b.onmousedown=e=>{e.preventDefault();mention(id)};return b}));at.hidden=!choices.length}
input.oninput=()=>{pick=0;suggest()};
const addressee=text=>people().slice().sort((a,b)=>label(b).length-label(a).length).find(id=>text.toLowerCase().startsWith("@"+label(id).toLowerCase()));
root.append(head,scene,board,foot);const back=make("button","","Rejoindre la réunion");back.id="rejoindre";back.hidden=true;document.body.append(root,back);
let M=null,dismissed="",since=0,seen="",sig="";
// --- écoute : chaque intervenant a sa voix ; on lit depuis le début puis on suit en direct ---
let audio=false,idx=0,voiceWho="",voiceAt=-1,trMode=false,busy=false;
const hash=t=>[...t].reduce((h,c)=>(h*31+c.charCodeAt(0))>>>0,7);
function voices(){return speechSynthesis.getVoices().filter(v=>/^fr/i.test(v.lang))}
function voiceFor(id){const vs=voices(),h=hash(id);return{v:vs.length?vs[h%vs.length]:null,pitch:id==="système"?1:.82+(h%9)*.05,rate:id==="système"?1.08:.96+(h%5)*.03}}
const spoken=t=>t.replace(/```[\s\S]*?```/g," (voir le schéma) ").replace(/^\s*(À|IDÉE)\s*:.*$/gm,"").replace(/\|/g,", ").replace(/[*#`_>]/g," ").replace(/\s+/g," ").trim();
function next(){if(!audio||busy||!M)return;const all=M.messages;if(idx>=all.length){voiceWho="";return}
 const x=all[idx],i=idx++;if(x.who==="système"&&/n'a pas pu répondre/.test(x.text))return next();
 const text=spoken(x.text);if(!text)return next();const who=x.who==="Owner"?"Toi":name(x.who),u=new SpeechSynthesisUtterance(who+". "+text),p=voiceFor(x.who);
 if(p.v)u.voice=p.v;u.lang="fr-FR";u.pitch=p.pitch;u.rate=p.rate;busy=true;voiceWho=x.who;voiceAt=i;sig="";
 u.onend=u.onerror=()=>{busy=false;voiceWho="";sig="";setTimeout(next,350)};speechSynthesis.speak(u)}
hear.onclick=()=>{audio=!audio;hear.setAttribute("aria-pressed",audio);hear.textContent=audio?"⏹ Arrêter l'écoute":"🔊 Écouter la réunion";speechSynthesis.cancel();busy=false;
 if(audio){idx=0;next()}else{voiceWho="";sig=""}};
trb.onclick=()=>{trMode=!trMode;trb.setAttribute("aria-pressed",trMode);sig=""};
if(speechSynthesis.onvoiceschanged!==undefined)speechSynthesis.onvoiceschanged=()=>{};
async function post(body){note.textContent="";try{const r=await fetch("/meeting",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify(body)}),j=await r.json();if(!r.ok)throw new Error(j.error);return true}catch(e){note.textContent=e.message;return false}}
send.onclick=async()=>{let text=input.value.trim();if(!text||!M)return;const to=addressee(text),live=M.status==="en cours";
 if(text.startsWith("@")&&!to){note.textContent="Nom inconnu après @.";return}
 if(to){text=text.slice(label(to).length+1).trim();if(!text){note.textContent="Écris ta question après le nom.";return}}
 const body=live?{kind:"intervene",text,agent:to}:to?{kind:"ask",agent:to,text}:{kind:"reply",text};
 if(await post(body)){input.value="";at.hidden=true;note.textContent=to?(live?label(to)+" répondra juste après.":"Question posée à "+label(to)+"."):"Remarque transmise."}};
input.onkeydown=e=>{if(e.isComposing)return;
 if(!at.hidden){if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();pick=(pick+(e.key==="ArrowDown"?1:choices.length-1))%choices.length;suggest();return}
  if(e.key==="Enter"||e.key==="Tab"){e.preventDefault();mention(choices[pick]);return}if(e.key==="Escape"){at.hidden=true;return}}
 if(e.key==="Enter")send.click()};
wrap.onclick=()=>post({kind:M.status==="en cours"?"hurry":"conclude"});end.onclick=()=>post({kind:"close"});
less.onclick=()=>{dismissed=M.id;root.hidden=true;back.hidden=false};back.onclick=()=>{dismissed="";root.hidden=false;back.hidden=true};
const name=id=>id==="Owner"?"Toi":id==="système"?"Maître du temps":label(id);
function parse(x){let text=x.text,to="",idea="";const a=text.match(/^\s*À\s*:\s*(.+)$/m),b=text.match(/^\s*IDÉE\s*:\s*(.+)$/m);if(a){to=a[1].replace(/[.*]/g,"").trim();text=text.replace(a[0],"")}if(b){idea=b[1].replace(/\*/g,"").trim();text=text.replace(b[0],"")}return{who:x.who,to,idea,text:text.trim()}}
function draw(){const msgs=M.messages.map(parse),C=M.consult,ids=["Owner",...guests(D)];if(C&&!ids.includes(C.to))ids.push(C.to);const n=ids.length,now=M.status==="en cours"&&M.speaker;
 const last=[...msgs].reverse().find(x=>x.who!=="système")||msgs[0],speaking=now||(voiceWho&&voiceWho!=="système"?voiceWho:"")||last.who;
 const s=document.createElementNS(NS,"svg");s.setAttribute("viewBox","0 0 1000 640");
 sv(s,"rect",{x:10,y:10,width:980,height:620,rx:24,fill:"#232c3d",stroke:"#9fd4ff","stroke-width":4,"stroke-opacity":.6});
 sv(s,"rect",{x:390,y:20,width:220,height:34,rx:6,fill:"#f4f6fa"});sv(s,"text",{x:500,y:43,"text-anchor":"middle",fill:"#1a1f2b","font-size":16,"font-weight":700},"SALLE DE RÉUNION");
 sv(s,"ellipse",{cx:500,cy:335,rx:285,ry:150,fill:"#a98262",stroke:"#7a5a41","stroke-width":8});sv(s,"ellipse",{cx:500,cy:335,rx:245,ry:115,fill:"#b89272"});
 for(const[x,y]of[[16,70],[984,70],[16,570],[984,570]])plant(s,x<500?x+36:x-36,y);
 const pos={};ids.forEach((id,i)=>{const t=i/n*6.283-1.571+3.1416;pos[id]=[500+385*Math.cos(t),335+222*Math.sin(t)]});
 const target=last.to&&ids.find(id=>name(id).toLowerCase()===last.to.toLowerCase()||(id==="Owner"&&last.to.toLowerCase()===QG.owner.toLowerCase()));
 const from=C?C.from:last.who,dest=C?C.to:target,arrow=(C||!now)&&dest&&pos[from]&&pos[dest]&&dest!==from;
 if(arrow){const[a,b]=pos[from],[c,d]=pos[dest],e=a+(c-a)*.82,f=b+(d-b)*.82,ang=Math.atan2(d-b,c-a);sv(s,"line",{x1:a+(c-a)*.14,y1:b+(d-b)*.14,x2:e,y2:f,stroke:"#ffd97a","stroke-width":5,"stroke-dasharray":"10 8"});sv(s,"path",{d:`M${e+14*Math.cos(ang)} ${f+14*Math.sin(ang)}L${e-12*Math.sin(ang)} ${f+12*Math.cos(ang)}L${e+12*Math.sin(ang)} ${f-12*Math.cos(ang)}Z`,fill:"#ffd97a"})}
 for(const id of ids){const[x,y]=pos[id],on=id===speaking,color=id==="Owner"?"#6ea8ff":tint(id);if(C&&id===C.to&&!guests(D).includes(id))sv(s,"circle",{cx:x,cy:y+4,r:58,fill:"none",stroke:"#ffd97a","stroke-width":2,"stroke-dasharray":"6 6"});
  sv(s,"circle",{cx:x,cy:y+4,r:on?52:42,fill:on?"#ffd97a":"#39435a",opacity:on?.35:1});
  robot(s,x,y,color,on&&now?"run":"idle",on?1.25:1);
  sv(s,"text",{x,y:y+52,"text-anchor":"middle",fill:on?"#ffd97a":"#e8ecf4","font-size":15,"font-weight":700},name(id));
  if(id!=="Owner"){const hit=sv(s,"circle",{cx:x,cy:y+8,r:56,fill:"transparent",class:"qui",tabindex:0,role:"button","aria-label":"Parler à "+name(id)});sv(hit,"title",{},"Parler à "+name(id));hit.onclick=()=>mention(id);hit.onkeydown=e=>{if(e.key==="Enter")mention(id)}}
  const own=msgs.some(m=>m.who===id&&m.idea);if(own){sv(s,"circle",{cx:x+30,cy:y-30,r:11,fill:"#35c27a"});sv(s,"text",{x:x+30,y:y-25,"text-anchor":"middle",fill:"#fff","font-size":13,"font-weight":800},"✓")}}
 const said=C?name(C.from)+" consulte "+name(C.to)+"…":now?name(now)+" prend la parole…":name(last.who)+(last.to?" → "+last.to:"");
 sv(s,"text",{x:500,y:325,"text-anchor":"middle",fill:"#1a1f2b","font-size":22,"font-weight":800},said);
 sv(s,"text",{x:500,y:358,"text-anchor":"middle",fill:"#3a2c1f","font-size":15},!now&&last.idea?(last.idea.length>62?last.idea.slice(0,61)+"…":last.idea):"");
 scene.replaceChildren(s);queueMicrotask(()=>mdify(board));
 title.textContent="Sujet : "+M.reason;title.title=M.reason;
 board.replaceChildren();if(trMode){board.append(make("h4","","Transcript complet · "+msgs.length+" interventions"));
  msgs.forEach((x,i)=>{const sys=x.who==="système",c=make("div","tr"+(sys?" sys":x.who==="Owner"?" me":"")+(i===voiceAt&&voiceWho?" lit":""));c.style.setProperty("--c",x.who==="Owner"?"#6ea8ff":COLORS[x.who]||"#9aa4b8");
   const at=M.messages[i]&&M.messages[i].at;c.append(make("small","",name(x.who)+(x.to?" → "+x.to:"")+(at?" · "+new Date(at).toLocaleTimeString("fr-FR",{hour:"2-digit",minute:"2-digit"}):"")),make("div","",x.text+(x.idea?"\n💡 "+x.idea:"")));board.append(c)});
  const lit=board.querySelector(".lit");(lit||board.lastChild)&&(lit||board.lastChild).scrollIntoView({block:"nearest"});
 }else{agendaBoard();if(M.pourquoi&&!M.agenda){board.append(make("h4","","Convoqués · "+(M.managers||[]).length+" pôles"),make("div","now",M.pourquoi))}if(last.text){board.append(make("h4","","Dernière intervention · "+name(last.who)));board.append(make("div","now",last.text))}
 board.append(make("h4","","Idées au tableau"));const ideas=msgs.filter(m=>m.idea).reverse();
 for(const m of ideas){const c=make("div","idea");c.style.setProperty("--c",COLORS[m.who]||"#9aa4b8");c.append(make("small","",name(m.who)+(m.to?" → "+m.to:"")),make("div","",m.idea));board.append(c)}
 if(!ideas.length)board.append(make("div","","Les idées s'afficheront ici."));
 if(M.missions&&M.missions.length){board.append(make("h4","","Missions proposées (à valider dans Conversations)"));for(const x of M.missions){const c=make("div","idea");c.style.setProperty("--c",COLORS[x.agent]||"#9aa4b8");c.append(make("small","",name(x.agent)),make("div","",x.titre));board.append(c)}}}
 wrap.textContent=M.agenda&&M.status==="en cours"?"Passer à la décision":"Conclure la réunion";wrap.disabled=!["en cours","à toi"].includes(M.status);end.disabled=M.status==="en cours"}
const ICON={"à venir":"·","en discussion":"▶","arbitrage":"⚖","décidé":"✓","traité":"✓","reporté":"⏸","non traité":"–"};
function agendaBoard(){const C=M.consult;
 if(C){const b=make("div","apa");b.append(make("div","h","📞 Aparté : "+name(C.from)+" → "+name(C.to)));const pre=make("pre","",C.question);b.append(pre);
  const ans=[...M.messages].reverse().find(x=>x.kind==="reponse"&&x.at>C.at);b.append(ans?make("pre","","↩ "+name(ans.who)+" : "+ans.text):make("div","dots",name(C.to)+" réfléchit"));board.append(b)}
 if(M.proposal&&M.status!=="en cours"){const p=make("div","prop");p.append(make("div","",name(M.proposal.by)+" propose de faire entrer "+M.proposal.with.map(name).join(", ")+"."));const b=make("button","","👥 Les faire entrer");b.onclick=()=>post({kind:"expand"});p.append(b);board.append(p)}
 if(!M.agenda)return;
 if(M.objectif)board.append(make("h4","","Objectif"),make("div","now",M.objectif));
 board.append(make("h4","","Ordre du jour"));const ol=make("ul","ag");
 M.agenda.forEach((p,i)=>{const li=make("li",i===M.point&&!["décidé","traité","reporté","non traité"].includes(p.etat)?"cur":"");const t=make("div","",(i+1)+". "+p.titre);t.append(make("small","",p.decision?"Décision : "+p.decision:p.retenu?p.retenu:p.etat+(p.type?" · "+p.type:"")));li.append(make("span","st",ICON[p.etat]||"·"),t);ol.append(li)});board.append(ol);
 const p=M.agenda[M.point];
 if(p&&p.etat==="arbitrage"&&M.status==="à toi"){const a=make("div","arb");a.append(make("b","","⚖ À toi de trancher : "+p.titre));
  for(const o of p.options||[]){const reco=(p.reco||"").trim().toUpperCase().startsWith(o.id);const b=make("button",reco?"reco":"",(reco?"★ ":"")+"Option "+o.id+" : "+o.texte);b.onclick=()=>post({kind:"decide",choice:o.id});a.append(b)}
  if(p.reco)a.append(make("small","","Recommandation : "+p.reco));
  const r=make("div","row2"),own=make("button","","✍ Ma décision"),later=make("button","","⏸ Reporter");own.onclick=()=>{const t=input.value.trim();if(!t){note.textContent="Écris ta décision dans le champ, puis clique « Ma décision ».";input.focus();return}post({kind:"decide",text:t}).then(ok=>{if(ok)input.value=""})};later.onclick=()=>post({kind:"defer"});r.append(own,later);a.append(r);
  a.append(make("small","","Tu peux aussi poser une question (@nom) ou faire une remarque : le point sera recadré."));board.append(a)}
 const acts=M.agenda.flatMap(p=>(p.actions||[]).map(x=>[p,x]));
 if(acts.length){board.append(make("h4","","Plan d'action"));for(const[,x]of acts){const c=make("div","act");c.append(make("div","",name(x.agent)+" — "+x.quoi),make("small","","Pour : "+(x.echeance||"?")+" · Indicateur : "+(x.indicateur||"?")));board.append(c)}}}
const clock=ms=>{const s=Math.max(0,Math.round(ms/1000));return Math.floor(s/60)+":"+String(s%60).padStart(2,"0")};
setInterval(()=>{const cur=typeof D!=="undefined"&&D&&meetingOn(D)?D.meeting.current:null;
 if(!cur){root.hidden=back.hidden=true;since=0;seen="";sig="";if(audio){audio=false;speechSynthesis.cancel();busy=false;hear.setAttribute("aria-pressed","false");hear.textContent="🔊 Écouter la réunion"}return}M=cur;
 if(seen!==M.id){seen=M.id;sig="";const fresh=Date.now()-M.started<60000;since=fresh?Date.now()+8000:Date.now();if(fresh&&typeof show==="function")show("bureau")}
 if(dismissed===M.id){back.hidden=false;return}
 if(Date.now()<since)return;  // on laisse d'abord les managers sortir de leur bureau
 root.hidden=false;back.hidden=true;
 const live=M.status==="en cours"&&M.deadline;talk.textContent=live&&M.since?"Parole : "+clock(M.since+M.speak*1000-Date.now()):"";total.textContent=live?"Réunion : "+clock(M.deadline-Date.now()):M.status;
 if(audio&&!busy)next();const k=M.id+M.status+M.speaker+M.messages.length+(M.missions||[]).length+voiceWho+trMode+(M.consult?M.consult.at:"")+(M.proposal?M.proposal.at:"")+(M.agenda||[]).map(p=>p.etat).join();if(k!==sig){sig=k;draw()}},500);
})();
