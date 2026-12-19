# -*- coding: utf-8 -*-
"""生成手机端课表网页（单文件，无依赖，可安装成 App）。

两种视图：
- 今天：5 个大节固定占位，没课的留空；
- 本周：5 行 × 7 列网格，和教务系统那张表一个意思。
"""

import json
from datetime import date, datetime

from .periods import PERIODS


def _course_dict(c):
    weeks = sorted(c.weeks) if c.weeks else list(range(1, 19))
    return {
        "name": c.name,
        "teacher": c.teacher,
        "room": c.room,
        "weekday": c.weekday,
        "start": c.slots[0],
        "end": c.slots[1],
        "weeks": weeks,
        "kind": c.kind,
        "note": c.note,
    }


def render_html(courses, term_start, title="郑航课表", gate=None, updated=None, exams=None):
    if isinstance(term_start, str):
        term_start = date.fromisoformat(term_start)

    data = {
        "termStart": term_start.isoformat(),
        "title": title,
        "gate": gate,
        "updated": updated or datetime.now().strftime("%Y-%m-%d %H:%M"),
        "periods": {str(k): list(v) for k, v in PERIODS.items()},
        "courses": [_course_dict(c) for c in courses],
        "exams": exams or [],
    }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("/*__DATA__*/", payload)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0d6efd">
<link rel="manifest" href="manifest.json">
<link rel="apple-touch-icon" href="icon-192.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="课表">
<title>郑航课表</title>
<style>
  :root{
    --bg:#f5f6f8; --card:#fff; --text:#1c1f23; --muted:#8a9099;
    --line:#e8eaed; --accent:#0d6efd; --today:#e8f0ff; --danger:#dc3545;
  }
  @media (prefers-color-scheme: dark){
    :root{ --bg:#16181c; --card:#1f2227; --text:#e9ecef; --muted:#8b929c;
           --line:#2b2f36; --accent:#4c8dff; --today:#1d2a44; }
  }
  *{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
  body{margin:0;background:var(--bg);color:var(--text);width:100%;overflow-x:hidden;
       font:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
       padding:0 0 30px;}
  header{position:sticky;top:0;z-index:9;background:var(--bg);padding:12px 14px 8px;
         border-bottom:1px solid var(--line)}
  .row{display:flex;align-items:center;justify-content:space-between;gap:10px}
  h1{font-size:18px;margin:0;font-weight:650}
  .sub{color:var(--muted);font-size:12px;margin-top:2px}
  .seg{display:flex;background:var(--card);border:1px solid var(--line);border-radius:11px;padding:3px}
  .seg button{border:0;background:transparent;color:var(--muted);font-size:13px;
              padding:6px 14px;border-radius:8px;cursor:pointer}
  .seg button.on{background:var(--accent);color:#fff;font-weight:600}
  .wknav{display:flex;align-items:center;gap:8px;margin-top:8px}
  .wknav button{flex:0 0 auto;background:var(--card);border:1px solid var(--line);color:var(--text);
                border-radius:9px;padding:6px 11px;font-size:13px;cursor:pointer}
  .wknav .grow{flex:1;text-align:center;color:var(--muted);font-size:12px}
  main{padding:10px 12px 0}

  .daycard{background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
  .slot{display:flex;gap:10px;border-top:1px solid var(--line);min-height:62px}
  .slot:first-child{border-top:none}
  .slot .lab{flex:0 0 70px;padding:9px 0 9px 12px;border-right:1px solid var(--line)}
  .slot .lab .p{font-size:10px;color:var(--muted)}
  .slot .lab .n{font-size:12px;font-weight:600;margin-top:1px}
  .slot .lab .t{font-size:10px;color:var(--muted);margin-top:2px;line-height:1.35}
  .slot .cont{flex:1;min-width:0;padding:8px 12px 8px 0;display:flex;flex-direction:column;
              justify-content:center;gap:6px}
  .cls{padding:1px 0}
  .cls .nm{font-size:14px;font-weight:600;line-height:1.35;word-break:break-word}
  .cls .mt{color:var(--muted);font-size:11px;margin-top:2px;line-height:1.4;word-break:break-word}
  .badge{display:inline-block;border-radius:5px;padding:0 5px;font-size:10px;background:rgba(220,53,69,.12);
         color:var(--danger);margin-left:5px;vertical-align:1px}
  .badge.lab{background:rgba(25,135,84,.12);color:#198754}
  .labitem .cn{border-left:2px solid #198754;padding-left:2px}
  /* 考试：蓝色填充，和正课/实验区分 */
  .cls.exam{background:#1a73e8;color:#fff;border-radius:8px;padding:6px 9px;margin:2px 0}
  .cls.exam .nm{color:#fff}
  .cls.exam .mt{color:rgba(255,255,255,.9)}
  .badge.exam{background:rgba(255,255,255,.22);color:#fff}
  .examitem{background:#1a73e8;color:#fff;border-radius:4px;padding:2px 3px;margin-bottom:2px}
  .examitem .cn{color:#fff}
  .examitem .cr{color:rgba(255,255,255,.88)}

  .grid-wrap{background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
  table{border-collapse:collapse;width:100%;table-layout:fixed}
  th,td{border:1px solid var(--line);padding:0;vertical-align:top}
  th{font-weight:500;font-size:10px;color:var(--muted);background:var(--bg);padding:5px 1px;text-align:center}
  th .d{display:block;font-size:9px;opacity:.8}
  th.today-col{color:var(--accent);font-weight:700}
  td.lab{width:30px;background:var(--bg);text-align:center;font-size:9px;color:var(--muted);
         vertical-align:middle;line-height:1.2;padding:2px 0}
  td.lab b{display:block;color:var(--text);font-size:10px}
  td.c{height:56px;padding:3px 2px;cursor:pointer}
  td.c.empty{background:transparent}
  td.c.today-col{background:var(--today)}
  .cn{font-size:10px;line-height:1.25;font-weight:600;word-break:break-all;overflow:hidden;
      display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical}
  .cr{font-size:9px;color:var(--muted);line-height:1.2;margin-top:2px;word-break:break-all}

  .mask{position:fixed;inset:0;background:rgba(0,0,0,.35);display:none;z-index:50}
  .mask.on{display:block}
  .sheet{position:fixed;left:0;right:0;bottom:0;background:var(--card);border-radius:16px 16px 0 0;
         padding:16px 18px calc(18px + env(safe-area-inset-bottom));z-index:51;
         transform:translateY(110%);transition:transform .22s ease}
  .sheet.on{transform:translateY(0)}
  .sheet h3{margin:0 0 8px;font-size:16px}
  .sheet .kv{font-size:13px;color:var(--muted);line-height:1.9}
  .sheet .kv b{color:var(--text);font-weight:500}
  .sheet button{margin-top:12px;width:100%;padding:10px;border-radius:10px;border:1px solid var(--line);
                background:var(--bg);color:var(--text);font-size:14px}
  .gate{position:fixed;inset:0;z-index:100;background:var(--bg);display:flex;align-items:center;
        justify-content:center;padding:24px}
  .gate.off{display:none}
  .gatebox{width:100%;max-width:320px;text-align:center}
  .gatebox .gt{font-size:17px;font-weight:650}
  .gatebox .gs{color:var(--muted);font-size:12px;margin:6px 0 18px}
  .gatebox input{width:100%;padding:12px;border-radius:10px;border:1px solid var(--line);
                 background:var(--card);color:var(--text);font-size:16px;text-align:center;outline:none}
  .gatebox button{margin-top:12px;width:100%;padding:12px;border-radius:10px;border:0;
                  background:var(--accent);color:#fff;font-size:15px}
  .gatebox .ge{color:var(--danger);font-size:12px;margin-top:10px;min-height:16px}
  .tip{text-align:center;color:var(--muted);font-size:11px;padding:8px 0 0}
</style>
</head>
<body>

<div class="gate off" id="gate">
  <div class="gatebox">
    <div class="gt">课表已加密</div>
    <div class="gs" id="ghint">输入口令查看</div>
    <input id="gpw" type="password" autocomplete="current-password" placeholder="口令">
    <button id="gok">进入</button>
    <div class="ge" id="gerr"></div>
  </div>
</div>
<header>
  <div class="row">
    <div>
      <h1 id="title">今天</h1>
      <div class="sub" id="sub"></div>
    </div>
    <div class="seg">
      <button id="tabDay" class="on">今天</button>
      <button id="tabWeek">本周</button>
    </div>
  </div>
  <div class="wknav" id="wknav" style="display:none">
    <button id="prev">‹</button>
    <div class="grow" id="wktext"></div>
    <button id="next">›</button>
  </div>
</header>

<main id="main"></main>
<div class="tip" id="tip"></div>
<div class="tip" id="pending"></div>
<div class="tip" id="updated"></div>
<div class="tip" id="lockwrap" style="display:none"><a href="#" id="lock" style="color:inherit">锁定本页</a></div>

<div class="mask" id="mask"></div>
<div class="sheet" id="sheet">
  <h3 id="sName"></h3>
  <div class="kv" id="sBody"></div>
  <button id="sClose">关闭</button>
</div>

<script>
const D = /*__DATA__*/;
const DAY = 86400000;
const WD = ["周一","周二","周三","周四","周五","周六","周日"];
const BIG = [
  {p:"上午", s:1,  e:2},
  {p:"上午", s:3,  e:4},
  {p:"下午", s:5,  e:6},
  {p:"下午", s:7,  e:8},
  {p:"晚上", s:9,  e:10},
];

const termStart = parseDate(D.termStart);
const today = startOfDay(new Date());
const curWeek = Math.max(1, Math.floor((today - termStart) / (7*DAY)) + 1);

const qs = new URLSearchParams(location.search);
let mode = qs.get("view") === "week" ? "week" : "day";
let week = Number(qs.get("week")) || Math.max(1, curWeek);
let items = [];

function parseDate(s){ const [y,m,d]=s.split("-").map(Number); return new Date(y,m-1,d); }
function startOfDay(d){ return new Date(d.getFullYear(),d.getMonth(),d.getDate()); }
function fmt(d){ return (d.getMonth()+1)+"月"+d.getDate()+"日"; }
function isoWd(d){ return (d.getDay()+6)%7 + 1; }
function dateOf(w, wd){ return new Date(termStart.getTime() + ((w-1)*7 + (wd-1))*DAY); }
function sameDay(a,b){ return a.getFullYear()===b.getFullYear() && a.getMonth()===b.getMonth() && a.getDate()===b.getDate(); }
function bigOf(c){ return Math.min(4, Math.floor((c.start-1)/2)); }
function esc(s){ return String(s==null?"":s).replace(/[&<>"']/g, m=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[m])); }

function weeksText(arr){
  const a = (arr||[]).slice().sort((x,y)=>x-y);
  if (!a.length) return "";
  const out = []; let s = a[0], p = a[0];
  for (let i=1;i<a.length;i++){
    if (a[i]===p+1){ p=a[i]; continue; }
    out.push(s===p ? String(s) : s+"-"+p); s=p=a[i];
  }
  out.push(s===p ? String(s) : s+"-"+p);
  return out.join(",")+"周";
}

function examItems(){
  return (D.exams || []).filter(function(e){ return e.arranged; }).map(function(e){
    return {
      name: e.name, teacher: "", room: e.room, note: e.form || "",
      weekday: e.weekday, start: e.start, end: e.end, weeks: [e.week],
      kind: "考试", exam: e
    };
  });
}

function allItems(){
  return (D.courses || []).concat(examItems());
}

function listFor(w, wd){
  return allItems().filter(c => c.weekday===wd && c.weeks.includes(w))
                   .sort((a,b)=> a.start-b.start);
}

function clashes(arr){
  const s = new Set();
  for (let i=0;i<arr.length;i++) for (let j=i+1;j<arr.length;j++)
    if (arr[i].start<=arr[j].end && arr[j].start<=arr[i].end){ s.add(i); s.add(j); }
  return s;
}

function renderDay(){
  const wd = isoWd(today);
  const w = Math.max(1, Math.floor((today - termStart)/(7*DAY)) + 1);
  document.getElementById("title").textContent = "今天";
  document.getElementById("sub").textContent = "第 " + w + " 周 · " + WD[wd-1] + " · " + fmt(today);
  document.getElementById("wknav").style.display = "none";

  const day = listFor(w, wd);
  const clash = clashes(day);
  items = [];
  let html = '<div class="daycard">';
  BIG.forEach(function(b, i){
    const s1 = D.periods[String(b.s)][0], e1 = D.periods[String(b.e)][1];
    const list = day.filter(c => bigOf(c)===i);
    html += '<div class="slot">';
    html += '<div class="lab"><div class="p">'+b.p+'</div><div class="n">第'+b.s+'-'+b.e+'节</div>'
         +  '<div class="t">'+s1+'<br>'+e1+'</div></div>';
    html += '<div class="cont">';
    if (!list.length) html += '<div class="cls">&nbsp;</div>';
    list.forEach(function(c){
      const idx = items.push(c) - 1;
      const ci = day.indexOf(c);
      const isExam = c.kind === "考试";
      html += '<div class="cls'+(isExam?' exam':'')+'" data-i="'+idx+'">'
           +  '<div class="nm">'+esc(c.name)
           +  (isExam?'<span class="badge exam">考试</span>':(c.kind?'<span class="badge lab">'+esc(c.kind)+'</span>':''))
           +  (clash.has(ci)?'<span class="badge">冲突</span>':'')+'</div>'
           +  '<div class="mt">'+esc(isExam
                 ? [c.exam.room, c.exam.seat ? ("座位 " + c.exam.seat) : "", c.exam.startTime + "–" + c.exam.endTime].filter(Boolean).join(" · ")
                 : [c.room, c.teacher].filter(Boolean).join(" · "))+'</div>'
           +  '</div>';
    });
    html += '</div></div>';
  });
  html += '</div>';
  document.getElementById("main").innerHTML = html;
  document.getElementById("tip").textContent = day.length ? "点课程看详情" : "今天没课";
}

function renderWeek(){
  document.getElementById("title").textContent = "第 " + week + " 周";
  document.getElementById("sub").textContent = fmt(dateOf(week,1)) + " – " + fmt(dateOf(week,7));
  document.getElementById("wknav").style.display = "flex";
  document.getElementById("wktext").textContent = week===curWeek ? "本周" : "第"+week+"周";

  items = [];
  let html = '<div class="grid-wrap"><table><thead><tr><th></th>';
  for (let wd=1; wd<=7; wd++){
    const d = dateOf(week, wd);
    const isT = sameDay(d, today);
    html += '<th class="'+(isT?"today-col":"")+'">'+WD[wd-1]+'<span class="d">'+(d.getMonth()+1)+'/'+d.getDate()+'</span></th>';
  }
  html += '</tr></thead><tbody>';

  BIG.forEach(function(b, i){
    html += '<tr><td class="lab"><b>'+b.s+'-'+b.e+'</b>'+b.p+'</td>';
    for (let wd=1; wd<=7; wd++){
      const d = dateOf(week, wd);
      const isT = sameDay(d, today);
      const list = listFor(week, wd).filter(c => bigOf(c)===i);
      html += '<td class="c'+(isT?" today-col":"")+(list.length?"":" empty")+'">';
      list.forEach(function(c){
        const idx = items.push(c) - 1;
        const cls = c.kind === "考试" ? "examitem" : (c.kind ? "labitem" : "");
        html += '<div data-i="'+idx+'"'+(cls?' class="'+cls+'"':'')+'><div class="cn">'+esc(c.name)+'</div>'
             +  (c.room ? '<div class="cr">'+esc(c.room)+'</div>' : '')
             +  '</div>';
      });
      html += '</td>';
    }
    html += '</tr>';
  });
  html += '</tbody></table></div>';
  document.getElementById("main").innerHTML = html;
  document.getElementById("tip").textContent = "点格子看详情 · 左右切换周次";
}

function render(){
  if (mode === "day") renderDay(); else renderWeek();
  var el = document.getElementById("updated");
  el.textContent = "课表数据更新于 " + D.updated + "（课表有变化才会更新）";
  var pend = (D.exams || []).filter(function(e){ return !e.arranged; }).map(function(e){ return e.name; });
  document.getElementById("pending").textContent = pend.length ? "时间未安排的考试：" + pend.join("、") : "";
  document.getElementById("tabDay").className = mode==="day" ? "on" : "";
  document.getElementById("tabWeek").className = mode==="week" ? "on" : "";
}

document.getElementById("tabDay").onclick = function(){ mode="day"; render(); };
document.getElementById("tabWeek").onclick = function(){ mode="week"; render(); };
document.getElementById("prev").onclick = function(){ week=Math.max(1,week-1); render(); };
document.getElementById("next").onclick = function(){ week=week+1; render(); };

document.getElementById("main").addEventListener("click", function(e){
  const el = e.target.closest("[data-i]");
  if (!el) return;
  const c = items[Number(el.dataset.i)];
  if (!c) return;
  document.getElementById("sName").textContent = c.name;
  const rows = [];
  if (c.kind === "考试" && c.exam) {
    const e = c.exam;
    rows.push("类型　<b>考试</b>");
    if (e.category) rows.push("考试类别　<b>"+esc(e.category)+"</b>");
    if (e.form) rows.push("考试形式　<b>"+esc(e.form)+"</b>");
    rows.push("日期　<b>"+esc(e.date)+" "+WD[c.weekday-1]+"</b>");
    rows.push("时间　<b>"+esc(e.startTime)+" - "+esc(e.endTime)+"</b>");
    if (e.room) rows.push("考场　<b>"+esc(e.room)+"</b>");
    if (e.seat) rows.push("座位号　<b>"+esc(e.seat)+"</b>");
    if (e.status) rows.push("状态　<b>"+esc(e.status)+"</b>");
    if (e.note) rows.push("备注　<b>"+esc(e.note)+"</b>");
  } else {
    if (c.room) rows.push("教室　<b>"+esc(c.room)+"</b>");
    if (c.note) rows.push("地点　<b>"+esc(c.note)+"</b>");
    if (c.teacher) rows.push("教师　<b>"+esc(c.teacher)+"</b>");
    if (c.kind) rows.push("类型　<b>"+esc(c.kind)+"</b>");
    rows.push("时间　<b>"+D.periods[String(c.start)][0]+" - "+D.periods[String(c.end)][1]+"</b>");
    rows.push("节次　<b>第"+c.start+"-"+c.end+"节</b>");
    rows.push("周次　<b>"+weeksText(c.weeks)+"</b>");
  }
  document.getElementById("sBody").innerHTML = rows.join("<br>");
  document.getElementById("mask").classList.add("on");
  document.getElementById("sheet").classList.add("on");
});

function closeSheet(){
  document.getElementById("mask").classList.remove("on");
  document.getElementById("sheet").classList.remove("on");
}
document.getElementById("mask").onclick = closeSheet;
document.getElementById("sClose").onclick = closeSheet;

/* ---------- 口令门 ---------- */
function sha256(ascii) {
  function rr(v, a) { return (v >>> a) | (v << (32 - a)); }
  var mp = Math.pow, maxWord = mp(2, 32), result = "";
  var words = [], asciiBitLength = ascii.length * 8;
  var hash = sha256.h = sha256.h || [];
  var k = sha256.k = sha256.k || [];
  var primeCounter = k.length, isComposite = {};
  for (var candidate = 2; primeCounter < 64; candidate++) {
    if (!isComposite[candidate]) {
      for (var i = 0; i < 313; i += candidate) isComposite[i] = candidate;
      hash[primeCounter] = (mp(candidate, .5) * maxWord) | 0;
      k[primeCounter++] = (mp(candidate, 1 / 3) * maxWord) | 0;
    }
  }
  ascii += "\x80";
  while (ascii.length % 64 - 56) ascii += "\x00";
  for (i = 0; i < ascii.length; i++) {
    var j = ascii.charCodeAt(i);
    if (j >> 8) return "";
    words[i >> 2] |= j << ((3 - i) % 4) * 8;
  }
  words[words.length] = (asciiBitLength / maxWord) | 0;
  words[words.length] = asciiBitLength;
  for (j = 0; j < words.length;) {
    var w = words.slice(j, j += 16), oldHash = hash;
    hash = hash.slice(0, 8);
    for (i = 0; i < 64; i++) {
      var w15 = w[i - 15], w2 = w[i - 2], a = hash[0], e = hash[4];
      var temp1 = hash[7]
        + (rr(e, 6) ^ rr(e, 11) ^ rr(e, 25))
        + ((e & hash[5]) ^ ((~e) & hash[6]))
        + k[i]
        + (w[i] = (i < 16) ? w[i] : (
            w[i - 16] + (rr(w15, 7) ^ rr(w15, 18) ^ (w15 >>> 3))
            + w[i - 7] + (rr(w2, 17) ^ rr(w2, 19) ^ (w2 >>> 10))) | 0);
      var temp2 = (rr(a, 2) ^ rr(a, 13) ^ rr(a, 22))
        + ((a & hash[1]) ^ (a & hash[2]) ^ (hash[1] & hash[2]));
      hash = [(temp1 + temp2) | 0].concat(hash);
      hash[4] = (hash[4] + temp1) | 0;
    }
    for (i = 0; i < 8; i++) hash[i] = (hash[i] + oldHash[i]) | 0;
  }
  for (i = 0; i < 8; i++) {
    for (j = 3; j + 1; j--) {
      var b = (hash[i] >> (j * 8)) & 255;
      result += ((b < 16) ? 0 : "") + b.toString(16);
    }
  }
  return result;
}

var GATE = D.gate;

function gateOk() {
  return !GATE || localStorage.getItem("kebiao_gate") === GATE.hash;
}

function applyGate() {
  var g = document.getElementById("gate");
  if (gateOk()) {
    g.classList.add("off");
    render();
    return;
  }
  g.classList.remove("off");
  if (GATE.hint) document.getElementById("ghint").textContent = GATE.hint;
  var pw = document.getElementById("gpw");
  pw.value = "";
  setTimeout(function () { pw.focus(); }, 150);
}

function tryUnlock() {
  var v = document.getElementById("gpw").value;
  var h = sha256(unescape(encodeURIComponent(v)));
  if (h === GATE.hash) {
    localStorage.setItem("kebiao_gate", GATE.hash);
    document.getElementById("gerr").textContent = "";
    applyGate();
  } else {
    document.getElementById("gerr").textContent = "口令不对，再试一次";
  }
}

if (GATE) {
  document.getElementById("gok").addEventListener("click", tryUnlock);
  document.getElementById("gpw").addEventListener("keydown", function (e) {
    if (e.key === "Enter") tryUnlock();
  });
  var lw = document.getElementById("lockwrap");
  lw.style.display = "block";
  document.getElementById("lock").addEventListener("click", function (e) {
    e.preventDefault();
    localStorage.removeItem("kebiao_gate");
    location.reload();
  });
}

applyGate();

if ("serviceWorker" in navigator) {
  window.addEventListener("load", function(){
    navigator.serviceWorker.register("sw.js").catch(function(){});
  });
}
</script>
</body>
</html>
"""
