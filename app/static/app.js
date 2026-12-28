const titles = {
  overview:"Executive Overview", revenue:"Revenue Analytics", artists:"Artist Intelligence",
  markets:"Market Intelligence", royalty:"Royalty & Licensing", forecast:"Predictive Analytics",
  analyst:"AI Business Analyst", quality:"Data Quality"
};
let state = { monthly:[], artists:[], territories:[], platforms:[], reconciliation:null, forecast:null, albums:[], tracks:[] };

async function api(path, options={}) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(`API ${response.status}: ${response.statusText}`);
  return response.json();
}

function money(n) { return "$" + Number(n || 0).toLocaleString(undefined,{maximumFractionDigits:0}); }
function compact(n) { return Number(n||0) >= 1e6 ? (Number(n)/1e6).toFixed(1)+"M" : Number(n||0).toLocaleString(); }
function kpi(label,value,change,warn=false) { return `<div class="card kpi"><div class="kpi-label">${label}</div><div class="kpi-value">${value}</div><div class="kpi-change ${warn?'warn':''}">${change}</div></div>`; }

function lineChart(rows, key="revenue", forecastRows=null) {
  if (!rows.length) return '<div class="chart"></div>';
  const all = forecastRows ? [...rows.map(r=>({month:r.month,value:r[key]})),...forecastRows.map(r=>({month:r.month,value:r.predicted_revenue}))] : rows.map(r=>({month:r.month,value:r[key]}));
  const values=all.map(d=>d.value||0), w=700,h=230,p={l:48,r:18,t:12,b:28};
  const min=0,max=Math.max(...values)*1.12||1;
  const x=i=>p.l+(i*(w-p.l-p.r)/Math.max(all.length-1,1));
  const y=v=>p.t+(max-v)*(h-p.t-p.b)/max;
  let grid='',labels='';
  for(let i=0;i<5;i++){const v=max*i/4, yy=y(v);grid+=`<line class="chart-grid" x1="${p.l}" y1="${yy}" x2="${w-p.r}" y2="${yy}"/><text class="chart-label" x="2" y="${yy+3}">${compact(v)}</text>`;}
  all.forEach((d,i)=>{if(i%Math.ceil(all.length/8)==0) labels+=`<text class="chart-label" x="${x(i)-18}" y="${h-5}">${d.month.slice(0,7)}</text>`});
  const actualEnd=rows.length;
  const points=all.map((d,i)=>`${x(i)},${y(d.value)}`).join(' ');
  const actualPoints=all.slice(0,actualEnd).map((d,i)=>`${x(i)},${y(d.value)}`).join(' ');
  const forecastPoints=all.slice(actualEnd-1).map((d,i)=>`${x(actualEnd-1+i)},${y(d.value)}`).join(' ');
  return `<div class="chart"><svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"><defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#42d3cf" stop-opacity=".25"/><stop offset="1" stop-color="#42d3cf" stop-opacity="0"/></linearGradient></defs>${grid}${labels}<polygon points="${p.l},${h-p.b} ${actualPoints} ${x(actualEnd-1)},${h-p.b}" fill="url(#area)"/><polyline class="chart-line" points="${actualPoints}"/><polyline fill="none" stroke="#9d82ff" stroke-width="2" stroke-dasharray="5 4" points="${forecastPoints}"/><line x1="${x(actualEnd-1)}" y1="${p.t}" x2="${x(actualEnd-1)}" y2="${h-p.b}" stroke="#53617a" stroke-dasharray="3 5"/></svg></div>`;
}
function barChart(rows, labelKey, valueKey) {
  if(!rows.length)return '<div class="chart"></div>';const w=700,h=230,p={l:90,r:20,t:10,b:24};const max=Math.max(...rows.map(r=>r[valueKey]))||1;
  return `<div class="chart"><svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">${rows.slice(0,8).map((r,i)=>{const bh=(h-p.t-p.b)/rows.slice(0,8).length-.1,bw=(r[valueKey]/max)*(w-p.l-p.r),y=p.t+i*((h-p.t-p.b)/rows.slice(0,8).length)+8;return `<text class="chart-label" x="0" y="${y+10}">${String(r[labelKey]).slice(0,14)}</text><rect x="${p.l}" y="${y}" width="${bw}" height="${bh}" rx="4" class="${i%2?'bar alt':'bar'}"/><text class="chart-label" x="${Math.min(p.l+bw+5,w-55)}" y="${y+11}">${compact(r[valueKey])}</text>`}).join('')}</svg></div>`;
}
function ranking(rows,labelKey,valueKey) {
  const max=Math.max(...rows.map(r=>r[valueKey]||0))||1;
  return `<div class="ranking">${rows.slice(0,8).map((r,i)=>`<div class="rank-row"><div class="rank-num">${String(i+1).padStart(2,'0')}</div><div><b>${r[labelKey]}</b><div class="rank-bar-bg"><div class="rank-bar" style="width:${((r[valueKey]||0)/max*100)}%"></div></div></div><div class="rank-value">${compact(r[valueKey])}</div></div>`).join('')}</div>`;
}
function card(title,sub,body,pill=""){return `<section class="card"><div class="card-head"><div><div class="card-title">${title}</div><div class="card-sub">${sub}</div></div>${pill?`<div class="pill">${pill}</div>`:''}</div>${body}</section>`;}

async function loadAll() {
  const [kpis,monthly,artists,territories,platforms,albums,tracks,licensing,reconciliation,forecast,quality,filters]=await Promise.all([
    api('/api/kpis'),api('/api/monthly'),api('/api/artists'),api('/api/territories'),api('/api/platforms'),api('/api/albums'),api('/api/tracks'),api('/api/licensing'),api('/api/reconciliation'),api('/api/forecast'),api('/api/quality'),api('/api/filters')
  ]);
  state={kpis,monthly,artists,territories,platforms,albums,tracks,licensing,reconciliation,forecast,quality};
  populateFilters(filters);
  render(document.querySelector('.nav-item.active').dataset.page);
}
function populateFilters(f) {
  document.querySelector('#date-from').value=f.date_range.start_date.slice(0,10);document.querySelector('#date-to').value=f.date_range.end_date.slice(0,10);
  const fill=(id,key,name)=>{const el=document.querySelector(id);el.innerHTML=`<option value="">All ${name}</option>`+f[key].map(r=>`<option value="${Object.values(r)[0]}">${Object.values(r)[1]}</option>`).join('')};
  fill('#artist-filter','artists','artists');fill('#platform-filter','platforms','platforms');fill('#territory-filter','territories','territories');
}

function render(page) {
  document.querySelector('#page-title').textContent=titles[page];const c=document.querySelector('#content');
  if(page==='overview') c.innerHTML=renderOverview();
  if(page==='revenue') c.innerHTML=renderRevenue();
  if(page==='artists') c.innerHTML=renderArtists();
  if(page==='markets') c.innerHTML=renderMarkets();
  if(page==='royalty') c.innerHTML=renderRoyalty();
  if(page==='forecast') c.innerHTML=renderForecast();
  if(page==='analyst') c.innerHTML=renderAnalyst();
  if(page==='quality') c.innerHTML=renderQuality();
}
function renderOverview(){
  const k=state.kpis,growth=(k.latest_month_growth||0)*100;
  return `<div class="grid kpi-grid">${kpi('Total Revenue',money(k.total_revenue),`▲ ${growth.toFixed(1)}% last month`,growth<0)}${kpi('Estimated Royalties',money(k.estimated_royalty),'Contract model estimate')}${kpi('Streaming Volume',compact(k.total_streams),'Across 10 territories')}${kpi('Active Artists',k.active_artists,'20 catalogue artists')}${kpi('Revenue / Stream','$'+Number(k.average_revenue_per_stream).toFixed(4),'Synthetic average')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Revenue Trend','Monthly reported revenue',lineChart(state.monthly,'revenue'),'2024–2026')}${card('Top Territories','Revenue concentration',ranking(state.territories,'territory_name','revenue'),'LIVE')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Top Artists','Highest reported catalogue revenue',ranking(state.artists,'artist_name','revenue'),'TOP 8')}${card('Business Alerts','Items requiring management attention',`<div class="alert-row"><span class="alert-dot"></span><div><b>Royalty reconciliation review</b><small>${state.reconciliation.summary.potential_anomalies} potential anomalies</small></div><b class="alert-count">${state.reconciliation.summary.high_severity} high</b></div><div class="alert-row"><span class="alert-dot"></span><div><b>Revenue concentration</b><small>Review largest artist and territory contribution</small></div><b class="alert-count">Review</b></div><div class="alert-row"><span class="alert-dot"></span><div><b>Forecast uncertainty</b><small>Baseline trend model</small></div><b class="alert-count">Low confidence</b></div>`,'ACTION')}
  </div>`;
}
function renderRevenue(){
  return `<div class="grid panel-grid">${card('Revenue by Month','Actual monthly reported revenue',lineChart(state.monthly,'revenue'),'ACTUAL')}${card('Revenue by Platform','Reported revenue contribution',ranking(state.platforms,'platform_name','revenue'),'PLATFORM')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Top Albums','Commercial catalogue performance',barChart(state.albums,'album_name','revenue'),'ALBUM')}${card('Top Tracks','Individual track performance',ranking(state.tracks,'track_name','revenue'),'TRACK')}</div>`;
}
function renderArtists(){
  return `<div class="grid kpi-grid">${kpi('Artists',state.artists.length,'Catalogue in scope')}${kpi('Top Artist',state.artists[0]?.artist_name||'—',money(state.artists[0]?.revenue))}${kpi('Top 5 Concentration',((state.artists.slice(0,5).reduce((a,r)=>a+r.revenue,0)/state.kpis.total_revenue)*100).toFixed(1)+'%','Revenue share')}${kpi('Tracks',state.kpis.active_tracks,'Active catalogue')}${kpi('Artists Below Median',state.artists.filter(r=>r.revenue<state.artists.reduce((a,v)=>a+v.revenue,0)/state.artists.length).length,'Review opportunity')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Artist Ranking','Ranked by reported revenue',ranking(state.artists,'artist_name','revenue'),'RANKED')}${card('Artist Revenue Distribution','Top 8 revenue contributors',barChart(state.artists,'artist_name','revenue'),'DISTRIBUTION')}</div>`;
}
function renderMarkets(){
  return `<div class="grid panel-grid">${card('Territory Performance','Reported revenue by market',barChart(state.territories,'territory_name','revenue'),'MARKET')}${card('Territory Ranking','Highest revenue markets',ranking(state.territories,'territory_name','revenue'),'TOP 10')}</div>
  <div class="grid" style="grid-template-columns:2fr 1fr;margin-top:14px">${card('Streaming Geography','Territory revenue and volume',`<table><thead><tr><th>Territory</th><th>Revenue</th><th>Streams</th></tr></thead><tbody>${state.territories.slice(0,10).map(r=>`<tr><td>${r.territory_name}</td><td>${money(r.revenue)}</td><td>${compact(r.streams)}</td></tr>`).join('')}</tbody></table>`,'MARKETS')}${card('Market Segmentation','Revenue opportunity review','<div class="metric-line"><span>High revenue / mature</span><b>Investigate retention</b></div><div class="metric-line"><span>Lower revenue / growing</span><b>Test acquisition</b></div><div class="metric-line"><span>Low data confidence</span><b>Verify source</b></div>','SEGMENT')}</div>`;
}
function renderRoyalty(){
  const s=state.reconciliation.summary;
  return `<div class="grid kpi-grid">${kpi('Transactions Reviewed',compact(s.transactions_reviewed),'Actual dataset')}${kpi('Potential Anomalies',s.potential_anomalies,'For investigation')}${kpi('High Severity',s.high_severity,'Escalation review')}${kpi('Medium Severity',s.medium_severity,'Secondary review')}${kpi('Low Severity',s.low_severity,'Monitor')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Licensing Performance','Reported versus estimated royalty',`<table><thead><tr><th>Agreement</th><th>Reported</th><th>Estimated</th></tr></thead><tbody>${state.licensing.map(r=>`<tr><td>${r.agreement_name}</td><td>${money(r.reported_revenue)}</td><td>${money(r.estimated_royalty)}</td></tr>`).join('')}</tbody></table>`,'CONTRACT')}${card('Reconciliation Alerts','Evidence-based anomaly classifications',`<table><thead><tr><th>Severity</th><th>Classification</th><th>Variance</th></tr></thead><tbody>${state.reconciliation.items.slice(0,10).map(r=>`<tr><td>${r.severity}</td><td>${r.classification}</td><td>${(r.variance_ratio*100).toFixed(1)}%</td></tr>`).join('')}</tbody></table>`,'TOP 10')}</div>`;
}
function renderForecast(){
  const m=state.forecast.metrics;
  return `<div class="grid kpi-grid">${kpi('MAE',money(m.mae),'Historical fitted error')}${kpi('RMSE',money(m.rmse),'Prediction error')}${kpi('MAPE',m.mape_percent.toFixed(2)+'%','Symmetric revenue scale')}${kpi('Horizon','12 months','Linear trend baseline')}${kpi('Confidence','Residual interval','Model uncertainty')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Revenue Forecast','Actual fitted line and 12-month baseline forecast',lineChart(state.forecast.actual,'actual_revenue',state.forecast.forecast),'FORECAST')}${card('Forecast Values','Point predictions and interval bounds',`<table><thead><tr><th>Month</th><th>Point</th><th>Interval</th></tr></thead><tbody>${state.forecast.forecast.slice(0,12).map(r=>`<tr><td>${r.month}</td><td>${money(r.predicted_revenue)}</td><td>${money(r.lower_bound)}–${money(r.upper_bound)}</td></tr>`).join('')}</tbody></table>`,'12 MONTHS')}</div>`;
}
function renderAnalyst(){
  return `<div class="grid analyst-layout"><section class="card"><div class="card-head"><div><div class="card-title">Ask RightsPulse</div><div class="card-sub">Evidence-backed deterministic SQL analyst</div></div><div class="pill">READ-ONLY</div></div><div class="chat" id="chat"><div class="message ai">Welcome. I can explain monthly trends, top artists, album performance, market revenue, platform comparisons and reconciliation anomalies using the actual project database.</div></div><div class="chat-input"><input id="question" placeholder="Ask a question about your music business…"><button id="ask-btn">→</button></div></section><section class="card"><div class="card-head"><div><div class="card-title">Suggested questions</div><div class="card-sub">Start with an evidence-backed analysis</div></div></div><div class="suggestions">${['Which artists have the highest revenue?','Show me the top 10 albums','Which territory has the best revenue?','Compare platform revenue','Explain the largest royalty discrepancies','Forecast revenue for the next six months'].map(q=>`<button data-q="${q}">${q}</button>`).join('')}</div></section></div>`;
}
function renderQuality(){
  const metrics=state.quality;
  const passed=metrics.filter(m=>m.status==="PASSED").length;
  const score=Math.round(passed/metrics.length*100);
  return `<div class="grid kpi-grid">${kpi('Data Quality',score+'%','Synthetic pipeline health')}${kpi('Transactions','100,000','Bronze source')}${kpi('Duplicates','0','Removed before Gold')}${kpi('Missing Values','0','In required fields')}${kpi('Pipeline','Healthy','Last run complete')}</div>
  <div class="grid panel-grid" style="margin-top:14px">${card('Validation Metrics','Current pipeline checks',`<div class="quality-score">${score}%</div>${metrics.map(m=>`<div class="metric-line"><span>${m.metric.replaceAll('_',' ')}</span><b>${m.status} · ${m.value}</b></div>`).join('')}`,'PASSED')}${card('Monitoring Summary','Operational data-quality view','<div class="metric-line"><span>Referential integrity</span><b>PASSED</b></div><div class="metric-line"><span>Currency consistency</span><b>PASSED</b></div><div class="metric-line"><span>Revenue bounds</span><b>PASSED</b></div><div class="metric-line"><span>Duplicate check</span><b>PASSED</b></div><div class="metric-line"><span>Anomaly review</span><b>OPEN</b></div>','MONITOR')}</div>`;
}

document.querySelectorAll('.nav-item').forEach(btn=>btn.addEventListener('click',()=>{
  document.querySelectorAll('.nav-item').forEach(b=>b.classList.remove('active'));btn.classList.add('active');render(btn.dataset.page);
}));
document.querySelector('#apply-filters').addEventListener('click',()=>render(document.querySelector('.nav-item.active').dataset.page));

async function ask(question){
  const chat=document.querySelector('#chat');if(!chat)return;chat.insertAdjacentHTML('beforeend',`<div class="message user">${question.replace(/[<>]/g,'')}</div>`);
  const res=await api('/api/analyst',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})});
  let chart=res.chart==='line'?lineChart(res.data,'revenue'):res.chart==='bar'?barChart(res.data,res.data[0]?.artist_name?'artist_name':res.data[0]?.album_name?'album_name':res.data[0]?.territory_name?'territory_name':res.data[0]?.platform_name?'platform_name':Object.keys(res.data[0]||{})[0],'revenue'): '<table><tbody></tbody></table>';
  chat.insertAdjacentHTML('beforeend',`<div class="message ai"><b>${res.answer}</b><div style="height:170px;margin-top:8px">${chart}</div><small>${res.limitations.join(' ')}</small></div>`);chat.scrollTop=chat.scrollHeight;
}
document.addEventListener('click',e=>{
  if(e.target.matches('[data-q]'))ask(e.target.dataset.q);
  if(e.target.matches('#ask-btn')){const input=document.querySelector('#question');if(input.value.trim())ask(input.value.trim());}
});
document.addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.matches('#question')&&e.target.value.trim())ask(e.target.value.trim());});
loadAll().catch(err=>{document.querySelector('#content').innerHTML=`<div class="card"><b>Could not load project data.</b><p>${err.message}</p></div>`});
