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
Promise.all([cfgP,fetch("history.json?"+Date.now()).then(r=>{if(!r.ok)throw 0;return r.json()})]).then(([_,d])=>{
  const rows=Array.isArray(d)?d:(d&&Array.isArray(d.rows)?d.rows:[]);if(d&&d.demo)$("#demo").hidden=false;
  const box=$("#list");
  if(!rows.length){box.appendChild(el("div","empty","No picks logged yet. They will show up here after the first game night."));ping();return}
  const w=el("div","hscroll");const t=el("table","hist");const th=el("tr");["Date","Game","Pick","Price","Our %","Type","Result"].forEach(h=>th.appendChild(el("th",null,h)));
  const hd=el("thead");hd.appendChild(th);t.appendChild(hd);const tb=el("tbody");
  rows.forEach(r=>{const tr=el("tr");[r.date,r.game,r.pick,Number(r.price).toFixed(2),(Number(r.p)*100).toFixed(0)+"%",(r.tier||"")+(r.favorite?" fav":" dog")].forEach(v=>tr.appendChild(el("td",null,v)));
    const res=r.result==="W"||r.result==="L"?r.result:"Pending";tr.appendChild(el("td",res==="W"?"W":res==="L"?"L":"P",res));tb.appendChild(tr)});
  t.appendChild(tb);w.appendChild(t);box.appendChild(w);ping()
}).catch(()=>{$("#list").appendChild(el("div","empty","History is loading. Check back soon."));ping()});
stats();window.addEventListener("load",ping);
