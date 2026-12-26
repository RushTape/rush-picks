const $=s=>document.querySelector(s);
const embed=new URLSearchParams(location.search).get("embed")==="1";if(embed)document.body.classList.add("embed");
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function ping(){document.body.classList.add("ready");if(embed&&parent!==window)parent.postMessage({rushPicksHeight:document.documentElement.scrollHeight},"*")}
let DATA={},SF="all",Q="";
const cls=s=>{s=(s||"").toLowerCase();return s==="out"?"dn":(s==="doubtful"||s==="questionable"||s==="day-to-day")?"amb":"ok"};
function match(s,f){s=(s||"").toLowerCase();return f==="all"||(f==="out"&&s==="out")||(f==="q"&&(s==="questionable"||s==="doubtful"||s==="day-to-day"))}
function render(){
  const box=$("#list");box.replaceChildren();let n=0;
  Object.keys(DATA).sort().forEach(t=>{
    const rows=DATA[t].filter(r=>match(r.status,SF)&&(!Q||(t+" "+r.player).toLowerCase().includes(Q)));
    if(!rows.length)return;n++;
    const c=el("section","card team");c.appendChild(el("h2",null,t));
    rows.forEach(r=>{const x=el("div","inj");const top=el("div","irow");
      top.appendChild(el("b",null,r.player));if(r.pos)top.appendChild(el("span","mut",r.pos));top.appendChild(el("span","pill st "+cls(r.status),String(r.status).toUpperCase()));
      x.appendChild(top);if(r.note)x.appendChild(el("div","mut",r.note));c.appendChild(x)});
    box.appendChild(c)});
  if(!n)box.appendChild(el("div","empty",Object.keys(DATA).length?"No players match this filter.":"No injury reports right now."));ping()}
[["all","All"],["out","Out"],["q","Questionable"]].forEach(([k,t])=>{const b=el("button","chip"+(k==="all"?" on":""),t);b.type="button";b.setAttribute("aria-pressed",k==="all");
  b.onclick=()=>{SF=k;$("#sf").querySelectorAll("button").forEach(z=>{z.classList.toggle("on",z===b);z.setAttribute("aria-pressed",z===b)});render()};$("#sf").appendChild(b)});
$("#q").addEventListener("input",e=>{Q=e.target.value.trim().toLowerCase();render()});
fetch("injuries.json?"+Date.now()).then(r=>{if(!r.ok)throw 0;return r.json()}).then(d=>{
  DATA=(d&&typeof d.teams==="object"&&d.teams)||{};
  if(Object.values(DATA).some(a=>Array.isArray(a)&&a.some(x=>/^Demo/.test(x.note||""))))$("#demo").hidden=false;
  Object.keys(DATA).forEach(k=>{if(!Array.isArray(DATA[k]))delete DATA[k]});
  if(d&&d.updated_utc){const t=new Date(d.updated_utc);if(!isNaN(t))$("#upd").textContent="Updated "+t.toLocaleString([],{month:"short",day:"numeric",hour:"numeric",minute:"2-digit"})+". Status can change right up to tip-off."}
  render()}).catch(()=>{$("#list").appendChild(el("div","empty","Injury report is loading. Check back soon."));ping()});
window.addEventListener("load",ping);
