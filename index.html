<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>이너뷰티 글로벌 동향</title>
<style>
:root{--bg:#f6f4ef;--card:#fff;--ink:#1d2227;--sub:#69727b;--line:#e6e1d8;--acc:#2f7d6d;--accbg:#e4f1ed}
@media (prefers-color-scheme:dark){:root{--bg:#14171a;--card:#1d2125;--ink:#eceff1;--sub:#9fa9b1;--line:#2f353a;--acc:#6cc4b0;--accbg:#1c3a33}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:"Pretendard","Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",sans-serif;line-height:1.6;font-size:16px}
.wrap{max-width:1080px;margin:0 auto;padding:32px 20px 70px}
h1{font-size:30px;margin:0 0 4px;letter-spacing:-.03em}
.sub{color:var(--sub);font-size:14px;margin:0}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:16px 0 12px;margin-top:8px;border-bottom:1px solid var(--line)}
.tabs,.chips{display:flex;gap:8px;flex-wrap:wrap}
.tabs button{font:inherit;font-weight:600;border:0;background:transparent;color:var(--sub);padding:8px 16px;border-radius:999px;cursor:pointer}
.tabs button[aria-selected="true"]{background:var(--ink);color:var(--bg)}
.tabs small{font-weight:400;opacity:.7;margin-left:4px}
.tools{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:10px}
.tools input{font:inherit;flex:1;min-width:180px;max-width:320px;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:10px;padding:8px 12px}
.chips button{font:inherit;font-size:13.5px;border:1px solid var(--line);background:var(--card);color:var(--ink);padding:6px 12px;border-radius:999px;cursor:pointer}
.chips button[aria-pressed="true"]{border-color:var(--acc);background:var(--accbg);color:var(--acc);font-weight:600}
.count{color:var(--sub);font-size:13.5px;margin:18px 0 12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px}
.card{display:flex;flex-direction:column;background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;color:inherit;text-decoration:none;transition:transform .15s,box-shadow .15s}
.card:hover{transform:translateY(-3px);box-shadow:0 10px 24px rgba(0,0,0,.10)}
.thumb{aspect-ratio:16/9;background:var(--accbg);display:flex;align-items:center;justify-content:center;overflow:hidden}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.thumb span{font-size:34px;font-weight:700;color:#fff;letter-spacing:-.02em}
.body{padding:14px 16px 16px;display:flex;flex-direction:column;gap:6px;flex:1}
.meta{font-size:12.5px;color:var(--sub)}
.meta b{color:var(--acc);font-weight:600}
.t{font-size:17px;font-weight:700;line-height:1.45;letter-spacing:-.01em;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.o{font-size:13px;color:var(--sub);line-height:1.5;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.go{margin-top:auto;padding-top:6px;font-size:13px;color:var(--acc);font-weight:600}
.empty{color:var(--sub);padding:40px 0;text-align:center}
.foot{margin-top:36px;font-size:12.5px;color:var(--sub)}
@media (max-width:560px){h1{font-size:25px}.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">
<h1>이너뷰티 글로벌 동향</h1>
<p class="sub" id="updated">불러오는 중…</p>
<div class="bar">
<div class="tabs" id="tabs"></div>
<div class="tools">
<input id="q" type="search" placeholder="제목·언론사 검색">
<div class="chips" id="chips"></div>
</div>
</div>
<div class="count" id="count"></div>
<div class="grid" id="grid"></div>
<p class="foot">기사 제목·대표 이미지·링크만 자동 수집해 보여주며, 저작권은 각 언론사에 있습니다. 카드를 누르면 원문으로 이동합니다. 한국어 제목은 자동 번역이라 부정확할 수 있습니다.</p>
</div>
<script>
var ORDER=["global","us","jp","cn","tw"],DATA=null,CUR="global",DAYS=0,Q="";
var PERIODS=[[0,"전체"],[7,"최근 7일"],[30,"최근 30일"]];
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function ago(iso){var d=Math.floor((Date.now()-new Date(iso))/864e5);return d<=0?"오늘":d===1?"어제":d<30?d+"일 전":new Date(iso).toISOString().slice(0,10)}
function hue(s){var h=0;for(var i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))%360;return h}
function card(a){
  var c=el("a","card");c.href=a.link;c.target="_blank";c.rel="noopener noreferrer";
  var th=el("div","thumb"),src=a.source||"기사";
  function ph(){th.innerHTML="";th.style.background="hsl("+hue(src)+",38%,46%)";th.appendChild(el("span",null,src.trim().charAt(0).toUpperCase()))}
  if(a.image&&/^https?:/.test(a.image)){var im=new Image();im.loading="lazy";im.referrerPolicy="no-referrer";im.alt="";im.onerror=ph;im.src=a.image;th.appendChild(im)}else ph();
  var b=el("div","body"),m=el("div","meta");
  var s=el("b",null,src);m.appendChild(s);m.appendChild(document.createTextNode(" · "+ago(a.date)));
  b.appendChild(m);
  b.appendChild(el("div","t",a.title_ko||a.title));
  if(a.title_ko&&a.title_ko!==a.title)b.appendChild(el("div","o",a.title));
  b.appendChild(el("div","go","원문 보기 →"));
  c.appendChild(th);c.appendChild(b);return c;
}
function list(){var a=((DATA.countries[CUR]||{}).articles)||[];
  return a.filter(function(x){
    if(DAYS&&(Date.now()-new Date(x.date))>DAYS*864e5)return false;
    if(Q){var t=((x.title_ko||"")+" "+x.title+" "+(x.source||"")).toLowerCase();if(t.indexOf(Q)<0)return false}
    return true})}
function render(){
  var g=document.getElementById("grid");g.innerHTML="";var r=list();
  document.getElementById("count").textContent=r.length+"건";
  if(!r.length){g.appendChild(el("div","empty","조건에 맞는 기사가 없습니다."));return}
  r.forEach(function(a){g.appendChild(card(a))});
}
function tabs(){var box=document.getElementById("tabs");box.innerHTML="";
  ORDER.forEach(function(c){var d=DATA.countries[c];if(!d)return;
    var b=el("button",null,d.name);b.appendChild(el("small",null,String((d.articles||[]).length)));
    b.setAttribute("aria-selected",c===CUR?"true":"false");
    b.onclick=function(){CUR=c;tabs();render()};box.appendChild(b)})}
function chips(){var box=document.getElementById("chips");box.innerHTML="";
  PERIODS.forEach(function(p){var b=el("button",null,p[1]);b.setAttribute("aria-pressed",p[0]===DAYS?"true":"false");
    b.onclick=function(){DAYS=p[0];chips();render()};box.appendChild(b)})}
document.getElementById("q").addEventListener("input",function(e){Q=e.target.value.trim().toLowerCase();render()});
fetch("data/articles.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(d){
  DATA=d;if(!d.countries[CUR])CUR=ORDER.filter(function(c){return d.countries[c]})[0]||"us";
  var u=new Date(d.updated);document.getElementById("updated").textContent="마지막 업데이트 "+u.getFullYear()+"."+(u.getMonth()+1)+"."+u.getDate()+" · 매일 자동 갱신";
  tabs();chips();render();
}).catch(function(){document.getElementById("updated").textContent="기사 데이터를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."});
</script>
</body>
</html>
