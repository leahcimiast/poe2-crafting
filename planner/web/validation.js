"use strict";
const validation=(()=>{
 const t=txt;
 const pick=pair=>pair[lang==='zh'?1:0];
 const label=pair=>esc(pick(pair));
 const types={
  guide:['Published guide','已發表攻略'],adapted:['Adapted strategy','改編策略'],mechanic:['Mechanics test','機制驗證'],
  control:['Variant test','基底變體測試'],unavailable:['Disabled class','停用類別']
 };
 const outcomes={
  matched:['Matched','結果相同'],higher:['Higher chance','機率提高'],cheaper:['Lower mean cost','平均成本降低'],
  tradeoff:['More chance, more cost','機率與成本均提高'],gap:['Optimizer gap','規劃器遺漏'],
  unknown:['Unknown odds','機率未知'],partial:['Partial search','搜尋未完成'],unpriced:['Missing prices','報價不足'],
  unavailable:['Disabled','已停用'],review:['Review only','僅供查閱']
 };
 const stamp=iso=>new Date(iso).toLocaleString(t('en-GB','zh-TW'),{year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
 const percent=n=>n==null?'—':n===1?'100%':n===0?'0%':n<.000001?'&lt;0.0001%':n>=.99995?'&lt;100%':(100*n).toFixed(n<.01?4:2)+'%';
 const paired=node=>node.materials.includes('Omen of Greater Exaltation')||node.next.some(b=>paired(b.plan));
 const number=n=>Number(n).toLocaleString('en-US',{maximumFractionDigits:4});
 const money=n=>n==null?'—':(n>0&&n<0.0001?'&lt;0.0001':number(n))+' '+t('ex','崇高石');
 const badge=k=>`<span class="vb-status vb-${k}">${label(outcomes[k])}</span>`;
 const ui=(key,title,css='outline',disabled=false)=>btn('validation:'+key,title,css,'',disabled);
 const categoryName=e=>tc.category(categories.get(e.class));
 const dated=v=>v==='undated'?t('Undated','日期未註明'):esc(v);
 let archive,selected='belt-life-twin-resists',group='',evidence='',status='',search='',objective='best';
 let fresh=null,job=0,busy=false,expiry,info;
 function filter(){
  return archive.entries.filter(e=>(!group||group===e.class)&&(!evidence||evidence===e.evidence)&&(!status||e.status===status)&&
   matches([e.class.replaceAll('_',' '),categoryName(e),tc.profile(e.profile),...e.title,...(e.fixture?.name||[]),...e.strategy,
    ...(e.fixture?.goals||[]).flat().flatMap(v=>v.text)].join(' '),search));
 }
 function resetLive(){
  job++;busy=false;fresh=null;clearTimeout(expiry);
 }
 function list(){
  const filtered=filter();
  if(!filtered.some(e=>e.id===selected)){selected=filtered[0]?.id;resetLive()}
  $('vb-list').innerHTML=`<div class="vb-total">${filtered.length} ${t('cases','個案例')}</div>`+filtered.map(e=>ui('pick:'+e.id,`
    ${e.fixture?artwork(e.fixture,'vb-icon'):`<span class="vb-icon">${icon('lock')}</span>`}
    <span><small>${esc(categoryName(e))} · ${label(types[e.evidence])}</small>
    <b>${label(e.title)}</b>${badge(e.status)}</span>`,e.id===selected?'vb-row current':'vb-row')).join('');
  if(!filtered.length)$('vb-detail').innerHTML=`<div class="empty">${t('No matching cases.','沒有符合的案例。')} ${ui('clear',t('Clear filters','清除篩選'),'text')}</div>`;
  else detail();
 }
 const material=(names,prices)=>names.map(k=>`<span title="${money(prices[k])}">${esc(tc.material(k))}</span>`).join(' + ');
 function policy(node,prices){
  const line=`<b>${material(node.materials,prices)}</b> <small>${money(node.cost)}</small>`;
  if(!node.next.length)return line;
  return line+node.next.map(b=>`<div class="vb-next">${b.chance<1?`<small>${percent(b.chance)} · ${b.effects.length?b.effects.map(label).join(t(' or ',' 或 ')):esc(tc.message(b.outcome))}</small>`:''}${policy(b.plan,prices)}</div>`).join('');
 }
 function totals(name,x){
  return `<tr><th scope="row">${name}</th><td>${percent(x?.success)}</td><td>${money(x?.expected)}</td><td>${money(x?.maximum)}</td></tr>`;
 }
 function compare(r,prices){
  const ref=r.reference,chosen=r[objective],k=objective==='best'?r.status:r.cost_status;
  const heading=t('Optimizer','規劃器');
  if(!ref){
   let text=r.status==='unpriced'?t('Missing price for ','缺少報價 ')+r.missing.map(x=>esc(tc.material(x))).join('、'):
   t('The ordinary weights cannot support a random-roll percentage. The optimizer must withhold unknown odds.','一般詞綴權重不足，無法計算隨機操作的可靠機率。規劃器須保留未知結果。');
   return `<p class="warning">${text}</p>`;
  }
  const delta=chosen?ref.expected-chosen.expected:0;
  const change=chosen&&Math.abs(delta)>1e-7?`<b class="${delta>0?'vb-gain':'risk'}">${delta>0?t('Mean saving','平均節省'):t('Additional spend','平均多花')} ${money(Math.abs(delta))}</b>`:'';
  return `<div class="vb-mode">${ui('best',t('Best chance','最高機率'),objective==='best'?'active':'subtle')}${ui('cheapest',t('Lowest cost at target odds','達標機率下的最低成本'),objective==='cheapest'?'active':'subtle')}</div>
    <table class="vb-table"><thead><tr><th>${t('Route','路線')}</th><th>${t('Success','成功率')}</th><th>${t('Mean spend','平均支出')}</th><th>${t('Maximum','最高支出')}</th></tr></thead>
    <tbody>${totals(t('Reference','參考做法'),ref)}${totals(heading,chosen)}</tbody></table>
    <div class="vb-line">${badge(k)} ${change}</div>
    <p>${objective==='best'?t('Same spend cap. Higher chance wins, then lower mean spend.','相同支出上限，先比較成功率，再比較平均支出。'):t('Minimize mean spend at or above the reference chance, with the same cap.','以參考做法的成功率為下限，在相同預算內降低平均支出。')}
     ${t('Up to','最多')} ${r.steps} ${t('clicks.','次操作。')} ${r.weights==='mixed'?t('Odds use community weights.','機率依社群權重估算。'):t('Only guaranteed effects are scored.','僅評估必定取得的效果。')}</p>
    ${chosen?`<div class="vb-plan"><h3>${t('Optimizer actions','規劃器操作步驟')}</h3>${policy(chosen.policy,prices)}</div>`:''}
    ${chosen&&paired(chosen.policy)?`<p class="vb-note">${t('This route fills two slots in one click. A first-roll hit cannot save the second slot.','這條路線一次填滿兩個空位。即使第一條已命中目標，也無法保留第二個空位。')}</p>`:''}
    ${chosen?.destructive?`<p class="risk">${t('The optimizer sacrifices the selected line. Verify every removable line first.','規劃器會捨棄指定詞綴，請先確認所有可移除的詞綴。')}</p>`:''}
    ${chosen?.exact?`<details class="vb-math"><summary>${t('Check the calculation','查看計算依據')}</summary>
      <p>${t('Independent replay using the same modifier data and prices. The fractions describe the model. Exact rolls inside a tier are excluded.','使用相同詞綴資料與價格獨立重算。分數代表模型計算結果，未計入階級內的指定數值。')}</p>
      <div>${t('Reference','參考做法')} · ${esc(ref.exact)}</div>
      <div>${heading} · ${esc(chosen.exact)}</div>
      ${ref.steps.map((s,i)=>`<p>${t('Reference step','參考步驟')} ${i+1} · ${t('Reach','執行機率')} ${percent(s.reach)} · ${t('Cumulative success','累計成功率')} ${percent(s.success)}${s.pools.length?' · '+t('Eligible total weights','可用權重總和')+' '+s.pools.map(number).join(' / '):''}</p>`).join('')}
      </details>`:''}
    ${k==='partial'?`<p class="warning">${t('The search reached a limit. This is the best route found so far.','已達搜尋上限，僅顯示目前找到的最佳方案。')}</p>`:''}`;
 }
 function items(r){
  const f=r.fixture;
  const line=v=>`<span>${slot(v.side)}${label(v.text)}</span>`;
  return `<div class="vb-columns"><div><h3>${t('Starting modifiers','起始詞綴')}</h3>
   ${f.start.map(v=>`<div>${line(v)} <small class="${v.id===r.case.remove?'risk':''}">${r.case.keep.includes(v.id)?t('Keep','保留'):v.id===r.case.remove?t('May lose','可捨棄'):t('Unlocked','未鎖定')}</small></div>`).join('')}
   </div><div><h3>${t('Required targets','必要目標')}</h3>
   ${f.goals.map(g=>`<div>${g.map(line).join(` <small>${t('or','或')}</small> `)}</div>`).join('')}</div></div>`;
 }
 function detail(){
  const base=archive.entries.find(e=>e.id===selected);
  if(!base||!$('vb-detail'))return;
  const live=fresh?.entry.id===selected&&Date.parse(fresh.expires_at)>Date.now();
  const r=live?fresh.entry:base,book=live?fresh:archive,f=r.fixture;
  $('vb-detail').innerHTML=`<div class="vb-head">${f?artwork(f,'vb-hero'):icon('lock',32)}<div>
   <h3>${esc(categoryName(r))} · ${label(types[r.evidence])}</h3><h2>${label(r.title)}</h2>
   ${f?`<small>${label(f.name)} · ${rarityName(r.case.rarity)} · ${t('Item level','物品等級')} ${r.case.level}</small>`:''}</div></div>
   ${f?`<div class="vb-line vb-pricing"><span>${live?t('Live comparison','即時比較'):t('Price snapshot','報價快照')} · ${esc(tc.league(book.league))} · ${stamp(book.as_of)}</span>
    ${live?ui('restore',t('Show snapshot','還原快照'),'text'):ui('live',icon('reset',14)+t('Reprice','更新報價'),'text',busy)}</div>
    ${compare(r,book.prices)}${items(r)}`:''}
   <h3>${t('Reference strategy','參考策略')}</h3>
   <p>${label(r.strategy)}</p>
   ${f?`<ol class="vb-actions">${r.case.actions.map((click,i)=>`<li><b>${material(click,book.prices)}</b> <small>${money(r.reference?.steps[i]?.cost)}
     ${i&&r.reference?' · '+t('Reach','進入這一步的機率')+' '+percent(r.reference.steps[i].reach):''}</small></li>`).join('')}</ol>`:''}
   <h3>${t('What this verifies','驗證範圍')}</h3><p>${label(r.scope)}</p>
   ${r.sources.some(s=>s.version.startsWith('0.'))?`<p class="risk">${t('An older guide informed this case. Only the listed stage was checked against the current snapshot.','本案例參考舊版攻略，僅依目前資料快照核對列出的步驟。')}</p>`:''}
   <div class="vb-sources">${r.sources.map(s=>`<span>${link(s.url,pick(s.label))} <small>${dated(s.version)}</small></span>`).join('')}</div>
   ${f?`<div class="vb-line vb-open"><a class="outline" href="#trial-${r.id}" target="_blank" rel="noopener">${t('Try in planner','在規劃器試算')} ${icon('external',14)}</a>
   <small>${t('New tab with the starting item and goals. Recheck prices and authorize removals separately.','另開分頁載入起始物品與目標。請核對價格，並另行授權移除詞綴。')}
   ${r.case.rarity==='Rare'?t('Use Check special crafts to inspect additional options.','按「特殊製作試算」查看其他做法。'):''}</small></div>`:''}`;
 }
 async function render(){
  if(!archive){
   $('main').innerHTML=`<p role="status">${t('Loading benchmarks…','載入驗證案例中…')}</p>`;
   archive=await api('validation');
  }
  if(view!=='validation')return;
  const classes=[...new Set(archive.entries.map(e=>e.class))].map(k=>[k,tc.category(categories.get(k))]).sort((a,b)=>a[1].localeCompare(b[1]));
  const n=archive.counts;
  const extra=Object.keys(n).filter(k=>!['matched','cheaper','higher','unknown','unavailable'].includes(k)).map(k=>[n[k],pick(outcomes[k]),k]);
  $('main').innerHTML=`<div class="heading"><h1>${t('Crafting benchmarks','製作驗證庫')}</h1>
   <small>${archive.classes} ${t('equipment classes','種裝備')} · ${archive.profiles} ${t('profiles','個詞綴池')} · ${t('Patch','版本')} ${esc(archive.patch)}</small></div>
   <div class="vb-summary">${[[archive.entries.length,t('Total cases','案例總數'),''],[n.matched||0,t('Matches','相同結果'),'matched'],[n.cheaper||0,t('Lower mean cost','平均成本降低'),'cheaper'],[n.higher||0,t('Higher chance','機率提高'),'higher'],[n.unknown||0,t('Unknown odds','機率未知'),'unknown'],[n.unavailable||0,t('Disabled','已停用'),'unavailable'],...extra].map(([v,k,id])=>ui('filter:'+id,`<strong>${v}</strong>${k}`,status===id?'current':'')).join('')}</div>
   <details class="vb-method"><summary>${t('How to read the snapshot','如何解讀驗證快照')} · ${esc(tc.league(archive.league))} · ${stamp(archive.as_of)}</summary>
   <p>${t('Counts and filters use the saved best-chance results. Published steps, adaptations, mechanics checks and synthetic variants are separate evidence types. Counts are test cases, not a win rate in the game.','統計與篩選以快照的最高機率結果為準。攻略步驟、改編策略、機制驗證和變體測試分開標示。案例數量並非遊戲中的成功率。')}</p>
   <p>${t('The reference and optimizer share a base, keepers, targets and budget. An exact crafted substitute is allowed. Acquiring the base, resale and unused slots are excluded. A double roll uses one click and cannot stop halfway. A weight of one may be a placeholder.','兩種做法使用同一基底、保留詞綴、目標與預算，允許效果完全相同的工藝詞綴。未計入購買基底、轉售或空位價值。一次新增兩條詞綴視為一次操作，中途無法停止。權重一可能是暫填值。')}</p>
   ${link('https://poe2db.tw/us/weightings',t('Weight estimates','權重估算'))} · ${link('https://poe.ninja/docs/api',t('Exchange pricing','市場報價'))}</details>
   <div class="vb-filters">${searchInput('vb-search',search,t('Search cases or target modifiers','搜尋案例或目標詞綴'))}
    ${select('vb-class',[['',t('All equipment','所有裝備')],...classes],group,t('Equipment','裝備'))}
    ${select('vb-type',[['',t('All evidence','全部依據')],...Object.entries(types).map(([k,v])=>[k,pick(v)])],evidence,t('Evidence','依據'))}
    ${select('vb-status',[['',t('All outcomes','全部結果')],...Object.entries(outcomes).filter(([k])=>n[k]).map(([k,v])=>[k,pick(v)])],status,t('Outcome','結果'))}
    ${small('validation:clear','reset',t('Clear filters','清除篩選'),'outline')}</div>
   <div class="vb-layout"><section class="card" id="vb-list"></section><section class="card" id="vb-detail"></section></div>`;
  list();
  const menu=$('vb-list'),active=menu.querySelector('.current');
  if(active)menu.scrollTop=Math.max(0,active.offsetTop-menu.clientHeight/3);
 }
 async function click(key,value){
  if(key==='clear'){resetLive();group=evidence=status=search='';return render()}
  if(key==='filter'){status=value||'';return render()}
  if(key==='pick'){
   resetLive();selected=value;objective='best';list();
   if(innerWidth<800||$('vb-detail').getBoundingClientRect().top<0)$('vb-detail').scrollIntoView({block:'start',behavior:'smooth'});
   return;
  }
  if(key==='best'||key==='cheapest'){objective=key;detail();return}
  if(key==='restore'){resetLive();detail();return}
  if(key==='live'){
   const token=++job;busy=true;detail();
   try{
    info=await api('leagues',{});
    if(token!==job||view!=='validation')return;
    dialog(t('Reprice this case','重新計算此案例'),`<p>${t('Recompute both routes with the selected league’s current quotes. The historical report stays unchanged.','以所選聯盟的目前報價重新計算兩條路線。原始驗證快照將保留。')}</p>
    ${select('vb-league',info.leagues.map((k,i)=>[k,tc.league(k,i)]),info.default,t('League','聯盟'))}
    <div class="dialog-actions">${ui('run',t('Compare','比較'),'primary')}</div>`);
   }finally{if(token===job){busy=false;detail()}}
  }
  if(key==='run'){
   const token=++job,id=selected,league=$('vb-league').value;
   const action=modal.querySelector('[data-do="validation:run"]');
   action.disabled=true;action.textContent=t('Calculating…','試算中…');
   try{
    const data=await api('benchmark',{id,league});
    if(token!==job||!modal.open||!action.isConnected)return;
    fresh=data;modal.close();detail();
    clearTimeout(expiry);
    expiry=setTimeout(()=>{fresh=null;detail()},Math.max(0,Date.parse(data.expires_at)-Date.now()+100));
   }finally{action.disabled=false;action.textContent=t('Compare','比較')}
  }
 }
 document.addEventListener('input',e=>{if(e.target.id==='vb-search'){search=e.target.value;list()}});
 document.addEventListener('change',e=>{
  const {id,value}=e.target;
  if(id==='vb-class')group=value;
  else if(id==='vb-type')evidence=value;
  else if(id==='vb-status')status=value;
  else return;
  render().catch(notice);
 });
 return {render,click};
})();
