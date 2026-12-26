const $=s=>document.querySelector(s);
const embed=new URLSearchParams(location.search).get("embed")==="1";
if(embed){document.body.classList.add("embed");document.querySelectorAll(".nav a").forEach(a=>{a.href+="?embed=1"})}
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function ping(){document.body.classList.add("ready");if(embed&&parent!==window)parent.postMessage({rushPicksHeight:document.documentElement.scrollHeight},"*")}
let CFG={env:"prod",stale_hours:30};
const cfgP=fetch("config.json?"+Date.now()).then(r=>r.ok?r.json():{}).catch(()=>({})).then(c=>{CFG=Object.assign(CFG,c||{});if(CFG.env==="dev"){const b=$("#env");if(b){b.hidden=false;b.textContent="DEV SITE \u00b7 test version"}}});
function stats(){fetch("record.json?"+Date.now()).then(r=>{if(!r.ok)throw 0;return r.json()}).then(s=>{
  const m=[["Record",s.wins+"-"+s.losses],["Hit rate",(s.hit_rate*100).toFixed(0)+"%"],["Graded",s.graded],["Units",(s.units>=0?"+":"")+Number(s.units).toFixed(1)]];
  m.forEach(([k,v])=>{const e=el("div","stat");e.appendChild(el("b",null,v));e.appendChild(el("span",null,k));$("#stats").appendChild(e)});ping()
}).catch(()=>{$("#stats").appendChild(el("div","mut","Record starts with our first graded pick. Every pick is logged before tip-off."));ping()})}
let ALL=[],SKIP=[],FILTER="all";
function when(s){const d=new Date(s);return isNaN(d)?"":d.toLocaleString([],{weekday:"short",hour:"numeric",minute:"2-digit"})}
function card(x,first){
  const side=x.side==="HOME"?x.home:x.away;const p=x.side==="HOME"?x.final_p:1-x.final_p;
  const c=el("article","card"+(first?" top":""));const r=el("div","row");const l=el("div");const tags=el("div","tags");
  if(first)tags.appendChild(el("span","pill gold","PICK OF THE DAY"));
  tags.appendChild(el("span","pill "+(x.tier==="Strong"?"":"amb"),(x.tier||"Strong").toUpperCase()));
  tags.appendChild(el("span","pill dim",x.favorite?"FAVORITE":"UNDERDOG"));l.appendChild(tags);
  l.appendChild(el("div","game",x.away+" @ "+x.home+" \u00b7 "+when(x.commence_utc)));l.appendChild(el("div","pick",side+" to win"));
  const rt=el("div","num");rt.appendChild(el("div","big up mono",(p*100).toFixed(0)+"%"));rt.appendChild(el("div","mut","Rush's number"));
  r.appendChild(l);r.appendChild(rt);c.appendChild(r);
  c.appendChild(el("div","mut mono","Best price "+Number(x.price).toFixed(2)+" ("+x.book+") \u00b7 edge "+(x.edge*100).toFixed(1)+"%"));
  const ul=el("ul","why");(x.reasons||[]).forEach(t=>ul.appendChild(el("li",null,t)));c.appendChild(ul);
  if(x.note){const n=el("div","rush");n.appendChild(el("b",null,"Rush says: "));n.appendChild(document.createTextNode(x.note));c.appendChild(n)}
  return c}
function render(){
  const box=$("#picks");box.replaceChildren();
  const f=ALL.filter(x=>FILTER==="all"||(FILTER==="strong"&&x.tier==="Strong")||(FILTER==="fav"&&x.favorite)||(FILTER==="dog"&&!x.favorite));
  if(!ALL.length)box.appendChild(el("div","empty","No NBA picks right now. Picks post each morning when there are games."));
  else if(!f.length)box.appendChild(el("div","empty","No picks in this filter today."));
  f.forEach((x,i)=>box.appendChild(card(x,FILTER==="all"&&i===0)));
  if(SKIP.length&&ALL.length){const d=el("details","skip");d.appendChild(el("summary",null,"Games we're skipping today ("+SKIP.length+")"));const u=el("ul");SKIP.forEach(s=>u.appendChild(el("li",null,s.away+" @ "+s.home+": "+(s.why_not||"no edge"))));d.appendChild(u);box.appendChild(d)}
  ping()}
const bar=$("#filters");
[["all","All"],["strong","Strong"],["fav","Favorites"],["dog","Underdogs"]].forEach(([k,t])=>{
  const b=el("button","chip"+(k==="all"?" on":""),t);b.type="button";b.setAttribute("aria-pressed",k==="all");
  b.onclick=()=>{FILTER=k;bar.querySelectorAll("button").forEach(z=>{const on=z===b;z.classList.toggle("on",on);z.setAttribute("aria-pressed",on)});render()};bar.appendChild(b)});
Promise.all([cfgP,fetch("picks.json?"+Date.now()).then(r=>{if(!r.ok)throw 0;return r.json()})]).then(([_,d])=>{
  const list=Array.isArray(d)?d:(d&&Array.isArray(d.picks)?d.picks:[]);
  ALL=list.filter(x=>x&&x.flagged!==false&&x.home&&x.away);SKIP=(d&&Array.isArray(d.skipped))?d.skipped:[];
  if(d&&d.demo||ALL.some(x=>x.demo))$("#demo").hidden=false;
  const g=d&&d.generated_at?new Date(d.generated_at):null;
  if(g&&!isNaN(g)){
    const hrs=(Date.now()-g.getTime())/36e5;
    $("#updated").textContent="Updated "+g.toLocaleString([],{month:"short",day:"numeric",hour:"numeric",minute:"2-digit"});
    if(hrs>CFG.stale_hours){ALL=[];SKIP=[];$("#picks").appendChild(el("div","stale","Today's picks haven't posted yet. Check back soon."));$("#filters").hidden=true;ping();return}}
  if(!ALL.length)$("#filters").hidden=true;
  render()
}).catch(()=>{$("#picks").replaceChildren(el("div","empty","Picks are loading. Check back soon."));$("#filters").hidden=true;ping()});
stats();window.addEventListener("load",ping);
