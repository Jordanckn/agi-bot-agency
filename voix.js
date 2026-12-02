// Parler en direct, sans changer d'écran : la voix s'écrit dans la conversation affichée
(function(){
const make=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const sphere=()=>{const s=make("span","siri");for(let i=0;i<4;i++)s.append(make("i"));return s};
const css=make("style");css.textContent=`.siri{position:relative;display:block;width:var(--s);height:var(--s);border-radius:50%;overflow:hidden;background:radial-gradient(circle at 50% 55%,#2a1850,#07060f 75%);isolation:isolate;box-shadow:0 0 calc(var(--s)*.35) #7b5cff66}
.siri i{position:absolute;width:66%;height:46%;left:17%;top:27%;border-radius:45% 55% 60% 40%;filter:blur(calc(var(--s)*.065));mix-blend-mode:screen;animation:siri var(--t,5s) ease-in-out infinite alternate}
.siri i:nth-child(1){background:#ff2d8f;--x:-24%;--y:-18%;--t:4.2s}.siri i:nth-child(2){background:#28d8ff;--x:24%;--y:14%;--t:5.3s}.siri i:nth-child(3){background:#7a4bff;--x:-8%;--y:26%;--t:3.6s}.siri i:nth-child(4){background:#3cffb0;--x:18%;--y:-24%;--t:6.1s;opacity:.75}
.siri:after{content:"";position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 50% 50%,#fff4 0,#fff0 16%),linear-gradient(170deg,#fff3 0,#fff0 34%);box-shadow:inset 0 0 calc(var(--s)*.1) #ffffff55}
@keyframes siri{0%{transform:translate(var(--x),var(--y)) rotate(0) scale(1)}50%{transform:translate(0,0) rotate(150deg) scale(1.25,.75)}100%{transform:translate(calc(var(--x)*-1),calc(var(--y)*-1)) rotate(320deg) scale(.85,1.15)}}
.iorb{flex:none;align-self:center;display:flex;align-items:center;justify-content:center;width:36px;height:36px;margin:0;padding:0;border:0;border-radius:50%;background:none;cursor:pointer}#teams .iorb{padding:0;margin:0;border:0;background:none}#teams .iorb .siri{flex:none}#teams .iorb:hover{background:#ffffff12}.iorb .siri{--s:22px;background:#140b2e;box-shadow:0 0 7px #8f6bff99}.iorb .siri i{display:none}
.iorb .siri:before{content:"";position:absolute;inset:-2px;background:conic-gradient(#ff2d8f,#7a4bff,#28d8ff,#3cffb0,#7a4bff,#ff2d8f);filter:blur(2px);animation:siriturn 4s linear infinite}
.iorb .siri:after{background:radial-gradient(circle,#140b2ecc 0,#140b2e55 28%,#0000 55%),linear-gradient(165deg,#fff6 0,#fff0 42%);box-shadow:inset 0 0 3px #fff7}
@keyframes siriturn{to{transform:rotate(360deg)}}@media(prefers-reduced-motion:reduce){.iorb .siri:before{animation:none}}
#voix{position:fixed;inset:0;z-index:70;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:24px;padding:24px;background:#05060bf2;color:#eef1f8;text-align:center}#voix[hidden]{display:none}
#voix .orbe{background:none;border:0;padding:0;border-radius:50%;cursor:pointer;transition:transform .3s}#voix .siri{--s:210px}#voix[data-s=listen] .siri i{animation-duration:1.8s}#voix[data-s=speak] .siri i{animation-duration:1.1s}#voix[data-s=listen] .orbe,#voix[data-s=speak] .orbe{transform:scale(1.08)}#voix[data-s=think] .siri{filter:saturate(.5)}
#voix .etat{font-size:20px}#voix .dit{max-width:640px;max-height:30vh;overflow:auto;color:#c9d0e0}#voix .fin{font:inherit;color:inherit;background:#1d2230;border:1px solid #333b4f;border-radius:20px;padding:8px 20px;cursor:pointer}
#voix .qui{position:absolute;left:24px;top:24px;display:flex;align-items:center;gap:12px;text-align:left}#voix .qui svg.av{width:56px;height:56px}#voix .qui b{display:block;font-size:18px}#voix .qui small{color:#9aa4b8}
#voix .chg{font:inherit;font-size:12px;color:#8fb8ff;background:none;border:0;padding:0;cursor:pointer}
#voix .liste{position:absolute;left:24px;top:96px;display:grid;grid-template-columns:repeat(3,auto);gap:6px;background:#141824;border:1px solid #333b4f;border-radius:14px;padding:10px;z-index:2}#voix .liste[hidden]{display:none}
#voix .liste button{display:flex;align-items:center;gap:8px;font:inherit;font-size:13px;color:inherit;background:none;border:0;border-radius:9px;padding:5px 10px 5px 5px;cursor:pointer;text-align:left}#voix .liste button:hover,#voix .liste button[aria-checked=true]{background:#2a3350}#voix .liste svg.av{width:28px;height:28px}
#voix .bas{display:flex;gap:12px;align-items:center}#voix .micro{width:52px;height:52px;border-radius:50%;border:1px solid #333b4f;background:#1d2230;color:#eef1f8;display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0}#voix .micro svg{width:24px;height:24px}#voix .micro[aria-pressed=true]{background:#b4232c;border-color:#ff6b6b}
#voix[data-muet] .siri{filter:grayscale(.85) brightness(.7)}
@media(prefers-reduced-motion:reduce){.siri i{animation:none}}`;document.head.append(css);
const button=make("button","iorb");button.type="button";button.title="Parler en direct";button.setAttribute("aria-label",button.title);button.append(sphere());
const slot=document.getElementById("send");if(slot)slot.before(button);
const root=make("div");root.id="voix";root.hidden=true;root.setAttribute("role","dialog");root.setAttribute("aria-label","Conversation vocale");
const orb=make("button","orbe");orb.setAttribute("aria-label","Parler");orb.append(sphere());const status=make("div","etat"),said=make("div","dit"),stop=make("button","fin","Terminer");
const qui=make("div","qui"),liste=make("div","liste"),bas=make("div","bas"),mic=make("button","micro");liste.hidden=true;liste.setAttribute("role","radiogroup");liste.setAttribute("aria-label","Avec qui parler");
const MIC='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
 MUET='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M15 9.3V6a3 3 0 0 0-5.7-1.3M9 9v2a3 3 0 0 0 5 2.2M5 11a7 7 0 0 0 11.5 5.4M19 11a7 7 0 0 1-.6 2.8M12 18v3M3 3l18 18"/></svg>';
mic.type="button";bas.append(mic,stop);
let to=localStorage.getItem("voix-avec")||CEO,muted=false;
const nom=id=>(typeof NAMES!=="undefined"&&NAMES[id])||id;
const pic=id=>typeof avatar==="function"?avatar(id):make("span");
const choix=()=>{const m=typeof D!=="undefined"&&D&&D.agents&&Object.keys(D.agents);const l=(m&&m.length?m:[CEO]).filter(x=>x!==PERSO);return l.includes(CEO)?l:[CEO,...l]};
function drawQui(){const t=make("div");t.append(make("b","",nom(to)),make("small","",to===CEO?"Directeur général":"Manager du pôle"),make("br"));
 const c=make("button","chg","Changer d'interlocuteur");c.type="button";c.onclick=()=>{liste.hidden=!liste.hidden;if(!liste.hidden)drawListe()};t.append(c);qui.replaceChildren(pic(to),t);
 button.title="Parler en direct avec "+(to===CEO?"le CEO":nom(to));root.setAttribute("aria-label","Conversation vocale avec "+nom(to))}
function drawListe(){liste.replaceChildren(...choix().map(id=>{const b=make("button");b.type="button";b.setAttribute("role","radio");b.setAttribute("aria-checked",id===to);b.append(pic(id),make("span","",nom(id)));
 b.onclick=()=>{liste.hidden=true;if(id===to)return;to=id;localStorage.setItem("voix-avec",id);turn++;speechSynthesis.cancel();drawQui();if(on&&!muted)listen();else if(on)state("idle","Micro coupé. "+nom(to)+" t'écoutera dès que tu le réactives.","")};return b}))}
function drawMic(){mic.innerHTML=muted?MUET:MIC;mic.setAttribute("aria-pressed",muted);mic.title=muted?"Réactiver le micro":"Couper le micro";mic.setAttribute("aria-label",mic.title);if(muted)root.dataset.muet="";else delete root.dataset.muet}
mic.onclick=()=>{muted=!muted;drawMic();if(muted){if(rec){const r=rec;rec=null;r.abort()}if(root.dataset.s==="listen"||root.dataset.s==="idle")state("idle","Micro coupé.","")}else if(root.dataset.s!=="think"&&root.dataset.s!=="speak")listen()};
root.append(qui,liste,orb,status,said,bas,make("small","dim","Tout est écrit dans la conversation. La reconnaissance vocale de Chrome envoie ta voix à Google."));document.body.append(root);
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let rec=null,on=false,turn=0;
const state=(s,t,c)=>{root.dataset.s=s;status.textContent=t;if(c!=null)said.textContent=c};
const api=async()=>(await fetch("/api",{cache:"no-store"})).json();
const show_=d=>{D.meeting=d.meeting;renderMeeting(D)};
function listen(){if(!on)return;if(muted)return state("idle","Micro coupé. Touche le micro pour reparler.");speechSynthesis.cancel();if(!SR)return state("idle","La reconnaissance vocale demande Chrome ou Safari.","");
 let heard="";const r=rec=new SR();r.lang="fr-FR";r.interimResults=true;
 r.onresult=e=>{heard=[...e.results].map(x=>x[0].transcript).join("");said.textContent=heard};
 r.onerror=e=>{if(e.error==="not-allowed"){heard="";state("idle","Autorise le micro dans le navigateur.")}};
 r.onend=()=>{if(!on||rec!==r)return;rec=null;if(heard.trim())send(heard.trim());else if(root.dataset.s==="listen")state("idle","Je n'ai rien entendu. Touche la sphère.")};
 state("listen","Je t'écoute…","");try{r.start()}catch(_){state("idle","Micro indisponible.")}}
async function send(text){const mine=++turn;const avec=to;state("think",nom(avec)+" réfléchit…",text);
 try{const r=await fetch("/meeting",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify({kind:"ask",agent:avec,text})});if(!r.ok)throw new Error((await r.json()).error);
  while(on&&turn===mine){const d=await api(),m=d.meeting.current;show_(d);
   if(m&&m.status!=="en cours"){const i=m.messages.map(x=>x.who).lastIndexOf("Owner"),after=m.messages.slice(i+1),last=after.filter(x=>x.who!=="système"||!/est informé|Mission validée/.test(x.text)).pop();if(last)return speak(last)}
   await new Promise(f=>setTimeout(f,2000))}
 }catch(e){state("idle",e instanceof TypeError?"Le serveur du QG ne répond pas.":e.message)}}
function speak(m){if(!on)return;const text=m.text.replace(/^\s*(À|IDÉE)\s*:.*$/gm,"").replace(/[*#`|_>]/g," ").trim(),u=new SpeechSynthesisUtterance(text);u.lang="fr-FR";
 u.onend=()=>{if(on&&root.dataset.s==="speak")listen()};state("speak",m.who==="système"?"Un problème est survenu":nom(m.who)+" répond",text);speechSynthesis.speak(u)}
function open(who){if(typeof show==="function")show("meet");if(typeof who==="string")to=who;if(!choix().includes(to))to=CEO;on=true;muted=false;root.hidden=false;liste.hidden=true;drawQui();drawMic();listen()}
function close(){on=false;turn++;if(rec)rec.abort();rec=null;speechSynthesis.cancel();root.hidden=true;api().then(show_).catch(()=>{})}
button.onclick=open;stop.onclick=close;orb.onclick=()=>{const s=root.dataset.s;if(muted){muted=false;drawMic()}if(s==="listen"&&rec)rec.stop();else if(s!=="think")listen()};
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&on){if(!liste.hidden)liste.hidden=true;else close()}});drawQui();
window.openVoice=open;
})();
