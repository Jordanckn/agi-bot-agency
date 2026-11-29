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
@media(prefers-reduced-motion:reduce){.siri i{animation:none}}`;document.head.append(css);
const button=make("button","iorb");button.type="button";button.title="Parler en direct avec le CEO";button.setAttribute("aria-label",button.title);button.append(sphere());
const slot=document.getElementById("send");if(slot)slot.before(button);
const root=make("div");root.id="voix";root.hidden=true;root.setAttribute("role","dialog");root.setAttribute("aria-label","Conversation vocale avec le CEO");
const orb=make("button","orbe");orb.setAttribute("aria-label","Parler");orb.append(sphere());const status=make("div","etat"),said=make("div","dit"),stop=make("button","fin","Terminer");
root.append(orb,status,said,stop,make("small","dim","Tout est écrit dans la conversation. La reconnaissance vocale de Chrome envoie ta voix à Google."));document.body.append(root);
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let rec=null,on=false,turn=0;
const state=(s,t,c)=>{root.dataset.s=s;status.textContent=t;if(c!=null)said.textContent=c};
const api=async()=>(await fetch("/api",{cache:"no-store"})).json();
const show_=d=>{D.meeting=d.meeting;renderMeeting(D)};
function listen(){if(!on)return;speechSynthesis.cancel();if(!SR)return state("idle","La reconnaissance vocale demande Chrome ou Safari.","");
 let heard="";const r=rec=new SR();r.lang="fr-FR";r.interimResults=true;
 r.onresult=e=>{heard=[...e.results].map(x=>x[0].transcript).join("");said.textContent=heard};
 r.onerror=e=>{if(e.error==="not-allowed"){heard="";state("idle","Autorise le micro dans le navigateur.")}};
 r.onend=()=>{if(!on||rec!==r)return;rec=null;if(heard.trim())send(heard.trim());else if(root.dataset.s==="listen")state("idle","Je n'ai rien entendu. Touche la sphère.")};
 state("listen","Je t'écoute…","");try{r.start()}catch(_){state("idle","Micro indisponible.")}}
async function send(text){const mine=++turn;state("think","Le CEO réfléchit…",text);
 try{const r=await fetch("/meeting",{method:"POST",headers:{"Content-Type":"application/json","X-QG":"1"},body:JSON.stringify({kind:"ask",agent:CEO,text})});if(!r.ok)throw new Error((await r.json()).error);
  while(on&&turn===mine){const d=await api(),m=d.meeting.current;show_(d);
   if(m&&m.status!=="en cours"){const last=m.messages[m.messages.length-1];if(last.who!=="Owner")return speak(last)}
   await new Promise(f=>setTimeout(f,2000))}
 }catch(e){state("idle",e instanceof TypeError?"Le serveur du QG ne répond pas.":e.message)}}
function speak(m){if(!on)return;const text=m.text.replace(/^\s*(À|IDÉE)\s*:.*$/gm,"").replace(/[*#`|_>]/g," ").trim(),u=new SpeechSynthesisUtterance(text);u.lang="fr-FR";
 u.onend=()=>{if(on&&root.dataset.s==="speak")listen()};state("speak",m.who==="système"?"Un problème est survenu":"Le CEO répond",text);speechSynthesis.speak(u)}
function open(){if(typeof show==="function")show("meet");on=true;root.hidden=false;listen()}
function close(){on=false;turn++;if(rec)rec.abort();rec=null;speechSynthesis.cancel();root.hidden=true;api().then(show_).catch(()=>{})}
button.onclick=open;stop.onclick=close;orb.onclick=()=>{const s=root.dataset.s;if(s==="listen"&&rec)rec.stop();else if(s!=="think")listen()};
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&on)close()});
window.openVoice=open;
})();
