#pragma once
#include <Arduino.h>

// Web UI stored in flash. Served at http://192.168.4.1/  (AP "Jojo-Charger")
static const char PAGE_HTML[] PROGMEM = R"HTML(
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Jojo Charger</title>
<style>
:root{
  --bg:#0b100e;--card:#152019;--card2:#1c2a22;--line:#2a3b32;
  --text:#e7f1ea;--muted:#8aa090;--dim:#5c6f64;
  --green:#3dcc6f;--amber:#f0b429;--red:#e85d4c;--blue:#4db8e8;
  --empty:#2a3530;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--text);
  font-family:ui-sans-serif,system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
body{min-height:100vh;padding:18px 16px 28px}
.wrap{max-width:920px;margin:0 auto}
header{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin-bottom:18px;flex-wrap:wrap}
h1{font-size:1.35rem;letter-spacing:.06em;margin:0;font-weight:700}
h1 span{color:var(--green)}
.sub{color:var(--muted);font-size:.85rem}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
@media(max-width:720px){.grid{grid-template-columns:repeat(2,1fr)}}
@media(max-width:420px){.grid{grid-template-columns:1fr}}
.card{background:linear-gradient(180deg,var(--card2),var(--card));
  border:1px solid var(--line);border-radius:16px;padding:14px 14px 12px;
  box-shadow:0 8px 24px rgba(0,0,0,.28);transition:border-color .2s,box-shadow .2s;cursor:pointer}
.card.sel{border-color:var(--green);box-shadow:0 0 0 1px var(--green),0 8px 24px rgba(61,204,111,.15)}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.ch{font-weight:700;letter-spacing:.08em;font-size:.92rem}
.badge{font-size:.68rem;font-weight:700;letter-spacing:.08em;padding:3px 8px;border-radius:999px;background:var(--empty);color:var(--muted)}
.badge.charging{background:rgba(240,180,41,.18);color:var(--amber)}
.badge.done{background:rgba(61,204,111,.16);color:var(--green)}
.badge.empty,.badge.reversed{background:rgba(255,255,255,.04);color:var(--dim)}
.badge.reversed{color:var(--red)}
.batt-row{display:flex;align-items:center;gap:14px}
.batt{width:36px;height:64px;border:2px solid #9aab9f;border-radius:6px;position:relative;flex:none;background:#0e1512}
.batt:before{content:"";position:absolute;top:-7px;left:11px;width:10px;height:6px;background:#9aab9f;border-radius:2px 2px 0 0}
.fill{position:absolute;left:3px;right:3px;bottom:3px;border-radius:3px;height:0%;transition:height .6s ease,background .4s}
.fill.charging{background:linear-gradient(180deg,#ffd36a,#e09a14);animation:pulse 1.6s ease-in-out infinite}
.fill.done{background:linear-gradient(180deg,#7ef0a4,#2db85c)}
.fill.low{background:linear-gradient(180deg,#ff9a8a,#d44536)}
.fill.empty{background:transparent}
@keyframes pulse{0%,100%{filter:brightness(1)}50%{filter:brightness(1.25)}}
.nums{flex:1;min-width:0}
.volt{font-size:1.55rem;font-weight:700;letter-spacing:-.02em;line-height:1.1}
.volt small{font-size:.7rem;color:var(--muted);margin-left:2px;font-weight:600}
.pct{font-size:1.05rem;color:var(--muted);margin-top:4px;font-variant-numeric:tabular-nums}
.ctrl{margin-top:12px;padding-top:10px;border-top:1px solid var(--line)}
.ctrl label{display:block;font-size:.7rem;color:var(--muted);letter-spacing:.08em;margin-bottom:6px}
.row{display:flex;align-items:center;gap:8px}
.btn{appearance:none;border:0;background:#2a3b32;color:var(--text);width:32px;height:32px;border-radius:8px;
  font-size:1.15rem;line-height:1;cursor:pointer}
.btn:active{transform:scale(.96);background:#33463c}
.stop{flex:1;text-align:center;font-weight:700;font-variant-numeric:tabular-nums}
input[type=range]{width:100%;margin-top:8px;accent-color:var(--green)}
.cal{margin-top:6px;font-size:.72rem;color:var(--dim);cursor:pointer;text-decoration:underline;text-underline-offset:2px}
.calbox{display:none;gap:6px;margin-top:6px}
.calbox.on{display:flex}
.calbox input{flex:1;min-width:0;background:#0e1512;border:1px solid var(--line);color:var(--text);
  border-radius:8px;padding:6px 8px;font-size:.85rem}
footer{margin-top:18px;color:var(--dim);font-size:.75rem;text-align:center}
.err{color:var(--red);text-align:center;margin:8px 0;font-size:.85rem;min-height:1em}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>JOJO <span>CHARGER</span></h1>
      <div class="sub">6-channel 18650 &nbsp;·&nbsp; live from this board</div>
    </div>
    <div class="sub" id="age">connecting…</div>
  </header>
  <div class="err" id="err"></div>
  <div class="grid" id="grid"></div>
  <footer>Stop voltages are saved on the ESP32 and stay in sync with the SELECT / SET buttons.</footer>
</div>
<script>
const grid=document.getElementById('grid');
const age=document.getElementById('age');
const err=document.getElementById('err');
const cards=[];

function colorClass(c){
  if(c.status==='charging') return 'charging';
  if(c.status==='done') return 'done';
  if(c.status==='empty'||c.status==='reversed') return 'empty';
  if(c.pct!=null && c.pct<20) return 'low';
  return 'done';
}
function badge(st){
  return st==='charging'?'CHARGING':st==='done'?'DONE':st==='reversed'?'REVERSED':'EMPTY';
}
function voltText(c){
  if(c.status==='empty'||c.status==='reversed'||c.v==null) return '—';
  return c.v.toFixed(2);
}

function build(){
  grid.innerHTML='';
  for(let i=0;i<6;i++){
    const el=document.createElement('div');
    el.className='card';
    el.innerHTML=`
      <div class="top"><div class="ch">CH${i+1}</div><div class="badge" id="bd${i}">—</div></div>
      <div class="batt-row">
        <div class="batt"><div class="fill" id="fl${i}"></div></div>
        <div class="nums">
          <div class="volt" id="vt${i}">—<small>V</small></div>
          <div class="pct" id="pc${i}">— %</div>
        </div>
      </div>
      <div class="ctrl">
        <label>STOP VOLTAGE</label>
        <div class="row">
          <button class="btn" type="button" data-ch="${i}" data-d="-1">−</button>
          <div class="stop" id="st${i}">4.2 V</div>
          <button class="btn" type="button" data-ch="${i}" data-d="1">+</button>
        </div>
        <input type="range" id="rg${i}" min="35" max="42" step="1" value="42">
        <div class="cal" data-ch="${i}">Calibrate…</div>
        <div class="calbox" id="cb${i}">
          <input type="number" step="0.01" min="2.5" max="4.3" placeholder="DMM volts">
          <button class="btn" type="button" style="width:auto;padding:0 10px;font-size:.8rem" data-cal="${i}">Set</button>
        </div>
      </div>`;
    el.addEventListener('click',e=>{
      if(e.target.closest('button,input,.cal,.calbox')) return;
      fetch('/api/select?ch='+(i+1),{method:'POST'}).catch(()=>{});
    });
    grid.appendChild(el);
    cards.push(el);
  }
  grid.addEventListener('click',e=>{
    const b=e.target.closest('button[data-d]');
    if(b){ e.stopPropagation(); bump(+b.dataset.ch, +b.dataset.d); }
    const c=e.target.closest('.cal');
    if(c){ e.stopPropagation(); document.getElementById('cb'+c.dataset.ch).classList.toggle('on'); }
    const s=e.target.closest('button[data-cal]');
    if(s){
      e.stopPropagation();
      const box=document.getElementById('cb'+s.dataset.cal);
      const v=parseFloat(box.querySelector('input').value);
      if(!isNaN(v)) fetch('/api/cal?ch='+(+s.dataset.cal+1)+'&v='+v.toFixed(3),{method:'POST'});
    }
  });
  grid.addEventListener('input',e=>{
    if(e.target.type==='range'){
      const i=+e.target.id.slice(2);
      const v=(+e.target.value)/10;
      document.getElementById('st'+i).textContent=v.toFixed(1)+' V';
    }
  });
  grid.addEventListener('change',e=>{
    if(e.target.type==='range'){
      const i=+e.target.id.slice(2);
      setStop(i, (+e.target.value)/10);
    }
  });
}
function bump(i,d){
  const rg=document.getElementById('rg'+i);
  let v=Math.min(42, Math.max(35, (+rg.value)+d));
  rg.value=v;
  document.getElementById('st'+i).textContent=(v/10).toFixed(1)+' V';
  setStop(i, v/10);
}
function setStop(i,v){
  fetch('/api/stop?ch='+(i+1)+'&v='+v.toFixed(1),{method:'POST'}).catch(()=>{});
}
function paint(data){
  err.textContent='';
  age.textContent='live';
  (data.cells||[]).forEach((c,i)=>{
    if(i>5) return;
    cards[i].classList.toggle('sel', (data.selected||0)===(i+1));
    const st=c.status||'empty';
    const bd=document.getElementById('bd'+i);
    bd.textContent=badge(st);
    bd.className='badge '+st;
    const present=st==='charging'||st==='done';
    document.getElementById('vt'+i).innerHTML=voltText(c)+'<small>V</small>';
    document.getElementById('pc'+i).textContent=present?((c.pct??0)+' %'):'— %';
    const fl=document.getElementById('fl'+i);
    fl.style.height=present?Math.max(4,Math.min(100,c.pct||0))+'%':'0%';
    fl.className='fill '+colorClass(c);
    const stop=typeof c.stop==='number'?c.stop:4.2;
    document.getElementById('st'+i).textContent=stop.toFixed(1)+' V';
    document.getElementById('rg'+i).value=Math.round(stop*10);
  });
}
async function tick(){
  try{
    const r=await fetch('/api/status',{cache:'no-store'});
    if(!r.ok) throw new Error('HTTP '+r.status);
    paint(await r.json());
  }catch(e){ err.textContent='Waiting for the charger…'; age.textContent='offline'; }
}
build();
tick();
setInterval(tick,1000);
</script>
</body>
</html>

)HTML";
