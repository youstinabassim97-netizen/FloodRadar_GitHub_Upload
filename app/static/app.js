const LAT0=22.0,LON0=31.5,LAT1=31.52,LON1=36.89;
const cv=document.getElementById('map'),ctx=cv.getContext('2d');
const lmapEl=document.getElementById('leafletMap');
const img=new Image();img.src='/data/risk_overlay.png?v=6';
let events=[],allNewsItems=[],lmap=null,lMarker=null,lEventsLayer=null,lOverlay=null,mapMode='osm',ovOpacity=0.65;
const W=550,H=Math.round(W*(LAT1-LAT0)/(LON1-LON0));
cv.width=W;cv.height=H;
const X=lon=>(lon-LON0)/(LON1-LON0)*W,Y=lat=>(LAT1-lat)/(LAT1-LAT0)*H;
const BAND_AR={high:'عالية',medium:'متوسطة',low:'منخفضة'};
const ALERT_AR={high_watch:'تنبيه مطر متوقع',watch:'مراقبة جوية',quiet:'طقس مستقر',unknown:'غير محدد'};

function draw(mark){
 ctx.fillStyle='#e9f3f4';ctx.fillRect(0,0,W,H);ctx.imageSmoothingEnabled=false;ctx.save();ctx.globalAlpha=ovOpacity;ctx.drawImage(img,0,0,W,H);ctx.restore();
 ctx.fillStyle='#1f7f8a';ctx.strokeStyle='#fff';ctx.lineWidth=.7;
 events.forEach(e=>{if(e.lat>=LAT0&&e.lat<=LAT1&&e.lon>=LON0&&e.lon<=LON1){ctx.beginPath();ctx.arc(X(+e.lon),Y(+e.lat),3,0,7);ctx.fill();ctx.stroke()}});
 if(mark){ctx.strokeStyle='#155e66';ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(mark[0],mark[1],8,0,7);ctx.stroke();ctx.strokeStyle='#1f7f8a';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(mark[0],mark[1],12,0,7);ctx.stroke()}}

function initLeaflet(){
 if(typeof L==='undefined'){setMapMode('canvas',true);return}
 lmap=L.map('leafletMap',{zoomControl:true}).setView([27.1,33.9],6);
 L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:16,attribution:'© OpenStreetMap'}).addTo(lmap);
 lOverlay=L.imageOverlay('/data/risk_overlay.png?v=6',[[LAT0,LON0],[LAT1,LON1]],{opacity:ovOpacity}).addTo(lmap);
 lEventsLayer=L.layerGroup().addTo(lmap);
 lmap.on('click',ev=>selectPoint(ev.latlng.lat,ev.latlng.lng,'',false,null));
 renderLeafletEvents();
}
document.getElementById('opRange').addEventListener('input',e=>{
 ovOpacity=Number(e.target.value)/100;
 if(lOverlay)lOverlay.setOpacity(ovOpacity);
 draw();
});

function renderLeafletEvents(){
 if(!lEventsLayer||typeof L==='undefined')return;
 lEventsLayer.clearLayers();
 events.forEach(e=>{
  const la=+e.lat,lo=+e.lon;
  if(!(la>=LAT0&&la<=LAT1&&lo>=LON0&&lo<=LON1))return;
  const m=L.circleMarker([la,lo],{radius:5,color:'#fff',weight:1,fillColor:'#1f7f8a',fillOpacity:0.95});
  const deathsTxt=(e.deaths!=null&&e.deaths!==''&&+e.deaths>0)?` · وفيات: ${e.deaths}`:'';
  m.bindPopup(`<b>${e.place||e.area}</b> (${e.date})${deathsTxt}<br><small>${e.source||''}</small>`);
  m.on('click',ev=>{L.DomEvent.stopPropagation(ev);selectPoint(la,lo,e.place||e.area,false,e)});
  m.addTo(lEventsLayer);
 });
}

function setMapMode(mode,hideToggle){
 const hasL=typeof L!=='undefined';
 if(mode==='osm'&&!hasL)mode='canvas';
 mapMode=mode;
 lmapEl.style.display=mode==='osm'?'block':'none';
 cv.style.display=mode==='canvas'?'block':'none';
 document.querySelectorAll('#mapMode button').forEach(b=>b.classList.toggle('on',b.dataset.mode===mode));
 if(hideToggle)document.getElementById('mapMode').style.display='none';
 if(mode==='osm'&&lmap)setTimeout(()=>lmap.invalidateSize(),80);
}
document.querySelectorAll('#mapMode button').forEach(b=>b.addEventListener('click',()=>setMapMode(b.dataset.mode,false)));

function findNearestEvent(lat,lon){
 let best=null,bestD=999;
 events.forEach(e=>{
  const d=Math.hypot(+e.lat-lat,+e.lon-lon);
  if(d<bestD){bestD=d;best=e}
 });
 return bestD<=0.12?best:null;
}

function selectPoint(lat,lon,label,doScroll,evObj){
 const inBox=lat>=LAT0&&lat<=LAT1&&lon>=LON0&&lon<=LON1;
 draw(inBox?[X(lon),Y(lat)]:null);
 if(lmap&&typeof L!=='undefined'){
  if(lMarker)lmap.removeLayer(lMarker);
  lMarker=L.circleMarker([lat,lon],{radius:8,color:'#155e66',weight:2.5,fillColor:'#1f7f8a',fillOpacity:0.4}).addTo(lmap);
  if(doScroll)lmap.setView([lat,lon],Math.max(lmap.getZoom(),8),{animate:true});
 }
 if(doScroll)(mapMode==='osm'?lmapEl:cv).scrollIntoView({behavior:'smooth',block:'center'});
 document.querySelectorAll('#quickLocs button').forEach(b=>b.classList.toggle('on',b.textContent===label));
 const ptEl=document.getElementById('pt'),fcEl=document.getElementById('fc');
 const prefix=label?`<b>${label}</b> · `:'';
 const evMatch=evObj||findNearestEvent(lat,lon);
 const evInfo=evMatch?`<div class="evbox">📍 أقرب سيل مسجل: <b>${evMatch.place||evMatch.area}</b> (${evMatch.date})${+evMatch.deaths>0?' · وفيات: '+evMatch.deaths:''} <small>${evMatch.source||''}</small></div>`:'';
 fetch(`/api/risk/point?lat=${lat}&lon=${lon}`).then(r=>r.ok?r.json():Promise.reject()).then(d=>{
  const t=BAND_AR[d.band]||d.band;
  const evTxt=d.nearby_historical_events?` · أحداث تاريخية قريبة: ${d.nearby_historical_events}`:'';
  const popTxt=d.pop_2020_km2!=null?` · السكان: ~${d.pop_2020_km2} نسمة/كم²`:'';
  ptEl.innerHTML=`${prefix}<span class="badge ${d.band}">${t}</span> أعلى من ${d.risk_percentile}% من الخلايا<br><small>${lat.toFixed(3)}, ${lon.toFixed(3)} · ارتفاع فوق أقرب مجرى: ${d.hand_m} م · المسافة للمجرى: ${d.dist_channel_km} كم${popTxt}${evTxt}</small>${evInfo}`})
  .catch(()=>{ptEl.innerHTML=`${prefix}خارج نطاق خريطة الشبكة التفصيلية (${lat.toFixed(3)}, ${lon.toFixed(3)}).${evInfo}`});
 fcEl.style.display='block';fcEl.innerHTML='<small>جاري تحميل توقع المطر (7 أيام)…</small>';
 fetch(`/api/risk/forecast?lat=${lat}&lon=${lon}`).then(r=>r.ok?r.json():Promise.reject()).then(f=>{
  if(!f.live_weather_available){fcEl.innerHTML=`<small>توقع المطر الحي غير متاح حاليًا (${f.weather_note||'offline'}).</small>`;return}
  const fc=f.forecast,al=ALERT_AR[f.dynamic_alert]||f.dynamic_alert;
  const days=fc.days||[],maxP=Math.max(...days.map(d=>d.precip_mm),5);
  const barsHtml=days.slice(0,7).map(d=>{
   const h=Math.max(3,Math.round((d.precip_mm/maxP)*32));
   const cls=d.precip_mm>=8?'heavy':d.precip_mm>0?'wet':'';
   return `<div class="fcday" title="${d.date}: ${d.precip_mm} مم"><span>${d.precip_mm>0?d.precip_mm:''}</span><div class="fcbar ${cls}" style="height:${h}px"></div><span>${d.date.slice(5)}</span></div>`;
  }).join('');
  fcEl.innerHTML=`<div><span class="badge ${f.dynamic_alert=='high_watch'?'high':f.dynamic_alert=='watch'?'medium':'low'}">${al}</span> توقع 7 أيام: أقصى يوم <b>${fc.max_daily_rain_mm} مم</b> · إجمالي ${fc.sum_7d_rain_mm} مم</div><div class="fcbars">${barsHtml}</div><small>${fc.source}</small>`})
  .catch(()=>{fcEl.style.display='none'});
}

document.querySelectorAll('#quickLocs button').forEach(b=>b.addEventListener('click',()=>selectPoint(parseFloat(b.dataset.lat),parseFloat(b.dataset.lon),b.textContent,true,null)));
window.focusPlace=(lat,lon,name)=>selectPoint(lat,lon,name,true,null);
img.onload=()=>fetch('/api/events').then(r=>r.json()).then(e=>{events=e;draw();renderLeafletEvents()});
cv.addEventListener('click',ev=>{
 const b=cv.getBoundingClientRect(),px=(ev.clientX-b.left)*W/b.width,py=(ev.clientY-b.top)*H/b.height;
 const lon=LON0+px/W*(LON1-LON0),lat=LAT1-py/H*(LAT1-LAT0);
 selectPoint(lat,lon,'',false,null);
});
initLeaflet();

let cvAccuracy=null;
function renderCvTab(tab){
 const $=id=>document.getElementById(id);
 document.querySelectorAll('#cvTabs button').forEach(b=>b.classList.toggle('on',b.dataset.tab===tab));
 const s=(cvAccuracy&&cvAccuracy.cv&&cvAccuracy.cv.find(x=>x.site=='Sharm El Sheikh'))||{flood_pct:3.344,control_pct:0.889,ratio:3.8};
 const cb=(cvAccuracy&&cvAccuracy.cv_bench)||{};
 if(tab==='sharm'){
  $('cvSub').textContent='Sentinel-1 SAR، شرم الشيخ، سيول نوفمبر 2023: قبل (1 نوفمبر) وبعد (13 نوفمبر). الرادار يرى من خلال السحب.';
  $('cvImg').src='/data/cv/s0_sharm_el_sheikh.png';$('cvLink').href='/data/cv/s0_sharm_el_sheikh.png';
  $('cvf').textContent=s.flood_pct+'%';$('cvfLbl').textContent='مساحة مُعلَّمة (حدث)';
  $('cvc').textContent=s.control_pct+'%';$('cvcLbl').textContent='فترة جافة للمقارنة';
  $('cvr').textContent=s.ratio+'×';$('cvrLbl').textContent='النسبة (مقابل متوسط الجافة)';
  $('cvWarn').textContent='دليل ضعيف على حدث واحد. أعلى فترة جافة تعطي مساحة قريبة من مساحة السيل، وبإضافة قناع التضاريس (DEM) تصل نسبة الحدث للأقصى إلى 1.2×. لا توجد حدود فيضان مرجعية بمصر.';
 }else if(tab==='abusimbel'){
  $('cvSub').textContent='Sentinel-2 بصري (10م، خالٍ من السحب SCL)، أبو سمبل، أمطار أغسطس 2024: قبل (28 يوليو) وبعد (7 أغسطس).';
  $('cvImg').src='/data/cv/abu_simbel_2024_ndwi.png';$('cvLink').href='/data/cv/abu_simbel_2024_ndwi.png';
  $('cvf').textContent='5.019%';$('cvfLbl').textContent='مياه جديدة (NDWI+)';
  $('cvc').textContent='89.5%';$('cvcLbl').textContent='سماء صافية (بدون سحب)';
  $('cvr').textContent='+6 أيام';$('cvrLbl').textContent='بعد الحدث (أغسطس 2024)';
  $('cvWarn').textContent='رصد بصري واضح (باللون السماوي) لامتلاء الأخوار والمنخفضات الصحراوية حول أبو سمبل بالمياه بعد سيول أغسطس 2024 — مثال قوي على تجمع المياه السطحية بالجنوب.';
 }else if(tab==='marsa'){
  $('cvSub').textContent='Sentinel-2 بصري (مؤشر الماء NDWI)، مرسى علم، مقارنة قبل (24 أكتوبر) وبعد (8 نوفمبر 2023).';
  $('cvImg').src='/data/cv/marsa_alam_before_after.png';$('cvLink').href='/data/cv/marsa_alam_before_after.png';
  $('cvf').textContent='0.003%';$('cvfLbl').textContent='رصد SAR بعد الحدث (2019)';
  $('cvc').textContent='ساعات';$('cvcLbl').textContent='عمر السيل الصحراوي';
  $('cvr').textContent='6–12 يوم';$('cvrLbl').textContent='إعادة زيارة Sentinel-1';
  $('cvWarn').textContent='مثال واضح على صعوبة رصد السيول الخاطفة بالصحراء: المياه تجف وتتسرب خلال ساعات قبل مرور القمر الصناعي، فلا يظهر أثر مائي دائم في صورة "بعد".';
 }else{
  const ensIou=(cb.pixel_test_iou&&cb.pixel_test_iou['Ensemble (LightUNet + HGB)'])||0.6368;
  const uIou=cb.unet_test_iou||0.6357;
  const f1=cb.best_pixel_f1||0.7781;
  $('cvSub').textContent='نموذج LightUNet (5 قنوات SAR) على الاختبار الرسمي الكامل لبيانات Sen1Floods11 العالمية (60 مقطعًا بحدود مرسومة يدويًا).';
  $('cvImg').src='/data/cv/sen1floods11_unet_demo.png';$('cvLink').href='/data/cv/sen1floods11_unet_demo.png';
  $('cvf').textContent=ensIou.toFixed(3);$('cvfLbl').textContent='Ensemble IoU (اختبار 60 مقطع)';
  $('cvc').textContent=uIou.toFixed(3);$('cvcLbl').textContent='LightUNet IoU منفردًا';
  $('cvr').textContent=f1.toFixed(3);$('cvrLbl').textContent='Micro-F1 على الاختبار';
  $('cvWarn').textContent='الأخضر = تطابق (TP)، البرتقالي = زيادة (FP)، الوردي = مفقود (FN). هذه أرقام دقيقة على معيار Sen1Floods11 العالمي (أحداث نهرية/ساحلية)، وليس على مصر.';
 }
}
document.querySelectorAll('#cvTabs button').forEach(b=>b.addEventListener('click',()=>renderCvTab(b.dataset.tab)));
fetch('/api/accuracy').then(r=>r.json()).then(a=>{cvAccuracy=a;renderCvTab('sharm')});

let kind='';const names={'':'ذات صلة',event:'حدث',warning:'تحذير',analysis:'تحليل',other:'أخرى'};
function riskTag(n){
 if(n.lat==null||n.lon==null)return '';
 const rBadge=n.risk_percentile!=null?` <span class="badge ${n.risk_band}">${BAND_AR[n.risk_band]||n.risk_band} ${n.risk_percentile}%</span>`:'';
 const safePlace=(n.place||'').replace(/'/g,'');
 return `${rBadge} <button class="locbtn" onclick="focusPlace(${n.lat},${n.lon},'${safePlace}')">📍 على الخريطة</button>`;
}

function renderNewsList(){
 const q=(document.getElementById('newsSearch').value||'').trim().toLowerCase();
 const items=q?allNewsItems.filter(n=>(n.title||'').toLowerCase().includes(q)||(n.place||'').toLowerCase().includes(q)):allNewsItems;
 news.innerHTML=items.length?items.map(n=>`<div class="n"><span class="badge ${n.kind}">${names[n.kind]}</span> <a href="${n.url}" target="_blank" rel="noopener">${n.title}</a><div class="meta">${n.place||'-'} · ${n.published||''} ${riskTag(n)}</div></div>`).join(''):'<div class="sub">لا توجد أخبار مطابقة للبحث.</div>';
}

function loadNews(note){
 Promise.all([fetch('/api/news?kind='+kind).then(r=>r.json()), fetch('/api/health').then(r=>r.json()).catch(()=>({}))]).then(([d,h])=>{
  allNewsItems=d.items||[];
  const total=Object.values(d.counts).reduce((a,b)=>a+b,0);
  const when=h.last_fetch?`آخر سحب: ${h.last_fetch}`:'قاعدة بيانات محلية';
  document.getElementById('nsub').textContent=`${total} عنوانًا محفوظًا · ${when}${note?' · '+note:''}`;
  flt.innerHTML=Object.keys(names).map(k=>`<button class="${k==kind?'on':''}" data-k="${k}">${names[k]}${k?' ('+(d.counts[k]||0)+')':''}</button>`).join('');
  flt.querySelectorAll('button').forEach(b=>b.onclick=()=>{kind=b.dataset.k;loadNews()});
  renderNewsList();
 });
}
document.getElementById('newsSearch').addEventListener('input',renderNewsList);

document.getElementById('refreshBtn').addEventListener('click',()=>{
 const btn=document.getElementById('refreshBtn');
 btn.disabled=true;btn.textContent='جاري التحديث…';
 fetch('/api/news/refresh',{method:'POST'}).then(r=>r.json()).then(res=>{
  const msg=res.ok?`أُضيف ${res.last_new||0} جديد`:(res.note||'أوفلاين');
  loadNews(msg);
 }).catch(()=>loadNews('تعذر التحديث')).finally(()=>{btn.disabled=false;btn.textContent='تحديث الآن'});
});

function runTry(){
 const v=(document.getElementById('tryInput').value||'').trim(),out=document.getElementById('tryOut');
 if(!v)return;
 fetch('/api/news/extract?title='+encodeURIComponent(v)).then(r=>r.json()).then(d=>{
  out.style.display='block';
  const rTxt=d.risk?` · خطورة الموقع: <span class="badge ${d.risk.band}">${BAND_AR[d.risk.band]} ${d.risk.risk_percentile}%</span>`:'';
  const locBtn=d.lat!=null?` <button class="locbtn" onclick="focusPlace(${d.lat},${d.lon},'${(d.place||'').replace(/'/g,'')}')">📍 على الخريطة</button>`:'';
  out.innerHTML=`التصنيف: <span class="badge ${d.ml_kind}">${names[d.ml_kind]}</span> · المكان: <b>${d.place||'غير محدد'}</b> (${d.in_egypt?'مصر':'خارج مصر/عام'})${rTxt}${locBtn}`;
 });
}
document.getElementById('tryBtn').onclick=runTry;
document.getElementById('tryInput').addEventListener('keydown',e=>{if(e.key==='Enter')runTry()});
loadNews();setInterval(()=>loadNews(),300000);
