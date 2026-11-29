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
@media(max-width:820px){#salle{grid-template-columns:1fr;grid-template-rows:auto 45% minmax(0,1fr) auto}#board{border-left:0;grid-column:1}}`;document.head.append(css);
const root=make("div");root.id="salle";root.hidden=true;root.setAttribute("role","dialog");root.setAttribute("aria-label","Salle de réunion");
const head=make("header"),title=make("b"),talk=make("span","chrono"),total=make("span","chrono"),less=make("button","","Réduire");head.append(title,talk,total,less);
const scene=make("div","scene"),board=make("div");board.id="board";
const foot=make("footer"),input=make("input"),send=make("button","","Intervenir"),wrap=make("button","","Conclure maintenant"),end=make("button","","Clore la réunion"),note=make("span","dim");input.placeholder="Ta remarque sera lue par le prochain manager";input.setAttribute("aria-label","Ton intervention");foot.append(input,send,wrap,end,note);
root.append(head,scene,board,foot);const back=make("button","","Rejoindre la réunion");back.id="rejoindre";back.hidden=true;document.body.append(root,back);
let M=null,dismissed="",since=0,seen="",sig="";
async function post(body){note.textContent="";try{const r=await fetch("/meeting",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify(body)}),j=await r.json();if(!r.ok)throw new Error(j.error);return true}catch(e){note.textContent=e.message;return false}}
send.onclick=async()=>{const text=input.value.trim();if(!text||!M)return;if(await post({kind:M.status==="en cours"?"intervene":"reply",text})){input.value="";note.textContent="Remarque transmise."}};
input.onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing)send.click()};
wrap.onclick=()=>post({kind:M.status==="en cours"?"hurry":"conclude"});end.onclick=()=>post({kind:"close"});
less.onclick=()=>{dismissed=M.id;root.hidden=true;back.hidden=false};back.onclick=()=>{dismissed="";root.hidden=false;back.hidden=true};
const name=id=>id==="Owner"?"Toi":id==="système"?"Maître du temps":NAMES[id]||id;
function parse(x){let text=x.text,to="",idea="";const a=text.match(/^\s*À\s*:\s*(.+)$/m),b=text.match(/^\s*IDÉE\s*:\s*(.+)$/m);if(a){to=a[1].replace(/[.*]/g,"").trim();text=text.replace(a[0],"")}if(b){idea=b[1].replace(/\*/g,"").trim();text=text.replace(b[0],"")}return{who:x.who,to,idea,text:text.trim()}}
function draw(){const msgs=M.messages.map(parse),ids=["Owner",...D.meeting.managers],n=ids.length,now=M.status==="en cours"&&M.speaker;
 const last=[...msgs].reverse().find(x=>x.who!=="système")||msgs[0],speaking=now||last.who;
 const s=document.createElementNS(NS,"svg");s.setAttribute("viewBox","0 0 1000 640");
 sv(s,"rect",{x:10,y:10,width:980,height:620,rx:24,fill:"#232c3d",stroke:"#9fd4ff","stroke-width":4,"stroke-opacity":.6});
 sv(s,"rect",{x:390,y:20,width:220,height:34,rx:6,fill:"#f4f6fa"});sv(s,"text",{x:500,y:43,"text-anchor":"middle",fill:"#1a1f2b","font-size":16,"font-weight":700},"SALLE DE RÉUNION");
 sv(s,"ellipse",{cx:500,cy:335,rx:285,ry:150,fill:"#a98262",stroke:"#7a5a41","stroke-width":8});sv(s,"ellipse",{cx:500,cy:335,rx:245,ry:115,fill:"#b89272"});
 for(const[x,y]of[[16,70],[984,70],[16,570],[984,570]])plant(s,x<500?x+36:x-36,y);
 const pos={};ids.forEach((id,i)=>{const t=i/n*6.283-1.571+3.1416;pos[id]=[500+385*Math.cos(t),335+222*Math.sin(t)]});
 const target=last.to&&ids.find(id=>name(id).toLowerCase()===last.to.toLowerCase()||(id==="Owner"&&last.to.toLowerCase()===QG.owner.toLowerCase()));
 const arrow=!now&&target&&pos[last.who]&&target!==last.who;
 if(arrow){const[a,b]=pos[last.who],[c,d]=pos[target],e=a+(c-a)*.82,f=b+(d-b)*.82,ang=Math.atan2(d-b,c-a);sv(s,"line",{x1:a+(c-a)*.14,y1:b+(d-b)*.14,x2:e,y2:f,stroke:"#ffd97a","stroke-width":5,"stroke-dasharray":"10 8"});sv(s,"path",{d:`M${e+14*Math.cos(ang)} ${f+14*Math.sin(ang)}L${e-12*Math.sin(ang)} ${f+12*Math.cos(ang)}L${e+12*Math.sin(ang)} ${f-12*Math.cos(ang)}Z`,fill:"#ffd97a"})}
 for(const id of ids){const[x,y]=pos[id],on=id===speaking,color=id==="Owner"?"#6ea8ff":COLORS[id]||"#9aa4b8";
  sv(s,"circle",{cx:x,cy:y+4,r:on?52:42,fill:on?"#ffd97a":"#39435a",opacity:on?.35:1});
  robot(s,x,y,color,on&&now?"run":"idle",on?1.25:1);
  sv(s,"text",{x,y:y+52,"text-anchor":"middle",fill:on?"#ffd97a":"#e8ecf4","font-size":15,"font-weight":700},name(id));
  const own=msgs.some(m=>m.who===id&&m.idea);if(own){sv(s,"circle",{cx:x+30,cy:y-30,r:11,fill:"#35c27a"});sv(s,"text",{x:x+30,y:y-25,"text-anchor":"middle",fill:"#fff","font-size":13,"font-weight":800},"✓")}}
 const said=now?name(now)+" prend la parole…":name(last.who)+(last.to?" → "+last.to:"");
 sv(s,"text",{x:500,y:325,"text-anchor":"middle",fill:"#1a1f2b","font-size":22,"font-weight":800},said);
 sv(s,"text",{x:500,y:358,"text-anchor":"middle",fill:"#3a2c1f","font-size":15},!now&&last.idea?(last.idea.length>62?last.idea.slice(0,61)+"…":last.idea):"");
 scene.replaceChildren(s);
 title.textContent="Sujet : "+M.reason;title.title=M.reason;
 board.replaceChildren();if(last.text){board.append(make("h4","","Dernière intervention · "+name(last.who)));board.append(make("div","now",last.text))}
 board.append(make("h4","","Idées au tableau"));const ideas=msgs.filter(m=>m.idea).reverse();
 for(const m of ideas){const c=make("div","idea");c.style.setProperty("--c",COLORS[m.who]||"#9aa4b8");c.append(make("small","",name(m.who)+(m.to?" → "+m.to:"")),make("div","",m.idea));board.append(c)}
 if(!ideas.length)board.append(make("div","","Les idées s'afficheront ici."));
 if(M.missions&&M.missions.length){board.append(make("h4","","Missions proposées (à valider dans Conversations)"));for(const x of M.missions){const c=make("div","idea");c.style.setProperty("--c",COLORS[x.agent]||"#9aa4b8");c.append(make("small","",name(x.agent)),make("div","",x.titre));board.append(c)}}
 wrap.disabled=!["en cours","à toi"].includes(M.status);end.disabled=M.status==="en cours"}
const clock=ms=>{const s=Math.max(0,Math.round(ms/1000));return Math.floor(s/60)+":"+String(s%60).padStart(2,"0")};
setInterval(()=>{const cur=typeof D!=="undefined"&&D&&meetingOn(D)?D.meeting.current:null;
 if(!cur){root.hidden=back.hidden=true;since=0;seen="";sig="";return}M=cur;
 if(seen!==M.id){seen=M.id;sig="";const fresh=Date.now()-M.started<60000;since=fresh?Date.now()+8000:Date.now();if(fresh&&typeof show==="function")show("bureau")}
 if(dismissed===M.id){back.hidden=false;return}
 if(Date.now()<since)return;  // on laisse d'abord les managers sortir de leur bureau
 root.hidden=false;back.hidden=true;
 const live=M.status==="en cours"&&M.deadline;talk.textContent=live&&M.since?"Parole : "+clock(M.since+M.speak*1000-Date.now()):"";total.textContent=live?"Réunion : "+clock(M.deadline-Date.now()):M.status;
 const k=M.id+M.status+M.speaker+M.messages.length+(M.missions||[]).length;if(k!==sig){sig=k;draw()}},500);
})();
