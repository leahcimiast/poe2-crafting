"use strict";
// Only the current item and explicit constraints are sent to the local solver.
// Prices come from a server-validated snapshot. Edits never change that snapshot.
const routes=(()=>{
 const t=txt, decimal=(n,digits=3)=>Number(n).toLocaleString('en-US',{maximumFractionDigits:digits});
 const ex=n=>n==null?'—':(Number(n)>0&&Number(n)<.0001?'<0.0001':decimal(n,4))+t(' ex',' 崇高石');
 const pct=n=>n==null?'—':n>0&&n<.000001?'&lt;0.0001%':n<1&&n>=.99995?'&lt;100%':odds(n);
 const time=s=>new Date(s).toLocaleString(lang==='zh'?'zh-TW':'en-GB',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'});
 const action=(key,label,css='outline',disabled=false)=>btn('route:'+key,label,css,'',disabled);
 let goals=[],profile='',sample=false,materials={},info=null,book=null,league='',busy=false,error='',generation=0,marketJob=0;
 let result=null,calculating=false,message='',groupDraft=[],editing=-1,marketSearch='',marketFilter='core',expiry;
 let prices={},stock={},mode='live';
 const settings={budget:'3',unit:'div',reserve:'0',minimum:'0',steps:'3',objective:'chance',sides:false,double:true,essences:false};
 const core=['Divine Orb','Exalted Orb','Greater Exalted Orb','Perfect Exalted Orb',
   'Omen of Dextral Exaltation','Omen of Sinistral Exaltation','Omen of Greater Exaltation','Omen of Catalysing Exaltation',
   'Regal Orb','Greater Regal Orb','Perfect Regal Orb','Orb of Transmutation','Greater Orb of Transmutation',
   'Perfect Orb of Transmutation','Orb of Augmentation','Greater Orb of Augmentation','Perfect Orb of Augmentation',
   'Orb of Annulment','Omen of Sinistral Annulment','Omen of Dextral Annulment','Chaos Orb','Greater Chaos Orb','Perfect Chaos Orb','Omen of Whittling','Omen of Abyssal Echoes'];
 function loadItem(base,demo){
  mechanics.reset();
  invalidate();
  settings.essences=false;
  if(profile!==base.profile||demo||sample)goals=[];
  profile=base.profile;sample=demo;
  if(demo){
   const highest=new Set(report.highest);
   const target=keys=>rows.filter(r=>highest.has(r.id)&&r.families.length===1&&keys.includes(r.families[0])).map(r=>r.id);
   goals=[target(['Dexterity']),target(['FireResistance','ColdResistance','LightningResistance'])].filter(g=>g.length);
  }
 }
 function preset(entry){
  goals=structuredClone(entry.case.goals);sample=true;
  settings.essences=entry.case.rarity==='Magic';
  settings.steps=String(entry.steps||entry.case.actions.length);
  if(entry.cap){settings.unit='ex';settings.budget=String(entry.cap)}
  // Risk consent and historical rates are never imported from a benchmark.
 }
 function invalidate(){
  result=null;message='';calculating=false;generation++;
 }
 function addTarget(id){
  if(!goals.some(g=>g.includes(id))){
   if(sample)goals=[];
   if(goals.length>=6)throw Error(t('Up to six goals.','最多六個目標。'));
   goals.push([id]);sample=false;
  }
  modal.close();invalidate();go('routes');window.scrollTo(0,0);
 }
 const fresh=()=>mode==='live'&&book?.league===league&&Date.parse(book.expires_at)>Date.now()&&!book.stale;
 const quote=name=>fresh()?book.quotes[name]:null;
 const art=(name,css='currency-art')=>artwork({icon:materials[name]||quote(name)?.icon},css);
 const rate=name=>mode==='ssf'?null:name==='Exalted Orb'?'1':prices[name]||quote(name)?.ex;
 const div=n=>n!=null&&rate('Divine Orb')?decimal(Number(n)/Number(rate('Divine Orb')),4)+t(' div',' 神聖石'):'';
 function actionQuote(name){
  if(!fresh()&&!prices[name])return '';
  if(!rate(name))return '';
  const label=prices[name]?t('Manual','手動'):`${tc.league(league)} · ${time(book.as_of)}`;
  return `<span class="action-quote" title="${esc(label)}">${ex(rate(name))} · ${esc(prices[name]?label:tc.league(league))}</span>`;
 }
 function materialQuote(name){
  if(category.role!=='currency')return '';
  return `<div class="material-price">${actionQuote(name)}${action('material',t('Check market price','查詢市價'),'text')}</div>`;
 }
 function rerender(){
  if(view==='routes')render();
  else if(view==='bench'&&item)renderBench();
 }
 async function refresh(){
  if(mode!=='live')return;
  const job=++marketJob;
  busy=true;error='';invalidate();rerender();
  try{
   const list=await api('leagues',{});
   if(job!==marketJob)return;
   info=list;
   if(!league)league=list.default;
   if(!list.leagues.includes(league)){
    league='';throw Error(t('Select an active league.','請選擇目前開放的聯盟。'));
   }
   const data=await api('market',{league});
   if(job!==marketJob)return;
   if(data.league!==league||data.stale)throw Error(t('League or price mismatch. Refresh prices.','聯盟或價格不符，請重新整理。'));
   book=data;
   clearTimeout(expiry);
   expiry=setTimeout(()=>{
    if(book===data&&mode==='live'&&!fresh()){
     invalidate();error=t('Quotes expired. Refresh to compare routes.','報價已過期，請更新後再比較路線。');
     if(modal.open&&$('marketSearch'))modal.close();
     rerender();
    }
   },Math.max(20,Date.parse(data.expires_at)-Date.now()+100));
  }catch(e){
   if(job===marketJob){book=null;error=e.message}
  }finally{
   if(job===marketJob){busy=false;rerender();if(modal.open&&$('marketSearch'))showMarket()}
  }
 }
 function setMarket(nextMode,nextLeague){
  marketJob++;busy=false;error='';book=null;clearTimeout(expiry);
  deals.clearLeague();mode=nextMode;league=nextLeague;
  prices={};stock={};invalidate();
  if(mode!=='live'&&settings.unit==='div'){settings.unit='ex';settings.budget='';settings.reserve='0'}
  if(mode==='live')refresh();
  else render();
 }
 function pricingBar(){
  const manual=mode==='manual',ssf=mode==='ssf',available=fresh();
  const msg=busy?t('Checking poe.ninja…','正在查詢市場行情…'):error?esc(tc.message(error)):
   available?`${count(Object.keys(book.quotes).length)} ${t('quotes','筆報價')} · ${t('Checked','查詢於')} ${time(book.as_of)} · 1 ${t('div','神聖石')} ≈ ${ex(rate('Divine Orb'))}${prices['Divine Orb']?' ('+t('manual','手動')+')':''}`:
   manual?t('Enter per-unit costs in ex. Missing quotes stay unknown.','請輸入每件價格，缺少的報價視為未知。'):
   ssf?t('Use only the materials you own.','只使用庫存中的材料。'):t('Select a league to load prices.','選擇聯盟以載入價格。');
  return `<section class="card price-strip"><div class="price-pick">
    ${select('priceMode',[['live','poe.ninja'],['manual',t('Manual prices','手動價格')],['ssf',t('SSF · stock only','自力模式 · 僅庫存')]],mode,t('Pricing','報價方式'))}
    ${mode==='live'?select('priceLeague',info?.leagues?.length?[...(!league?[['',t('Choose league','選擇聯盟')]]:[]),...info.leagues.map((k,i)=>[k,tc.league(k,i)])]:[['',t('League','聯盟')]],league,'League'):''}
   </div><div class="market-info ${error?'reason':''}" role="status">${msg}
   ${!ssf&&Object.keys(prices).length?`<small> · ${Object.keys(prices).length} ${t('manual','筆手動價')}</small>`:''}
   ${Object.keys(stock).length?`<small> · ${Object.keys(stock).length} ${t('in stock','項庫存')}</small>`:''}</div>
   <div class="tools">${mode==='live'?action('refresh',icon('reset',14)+t('Refresh','更新'),'subtle',busy):''}
   ${action('market',icon('book')+(ssf?t('Inventory','庫存'):t('Prices & stock','價格與庫存')),'outline')}</div>
   ${available&&book.warnings.length?`<details class="price-notes"><summary>${book.warnings.length} ${t('pricing notes','則報價說明')}</summary>${book.warnings.map(w=>`<p>${esc(tc.message(w))}</p>`).join('')}</details>`:''}</section>`;
 }
 function showMarket(){
  marketSearch=marketSearch||'';
  dialog(t('Prices & materials','材料價格與庫存'),`
    <p>${busy?t('Checking poe.ninja…','正在查詢市場行情…'):error?esc(tc.message(error)):fresh()?`${esc(tc.league(league))} · ${time(book.as_of)} · ${link('https://poe.ninja/docs/api','poe.ninja')}`:mode==='ssf'?t('No market purchases.','不會使用市場購買。'):t('Prices in Exalted Orbs.','以崇高石計價。')}</p>
    ${view==='bench'?action('chooseLeague',t('Change pricing mode or league','更換報價方式或聯盟'),'text'):''}
    ${fresh()?`<p>${t('Exchange estimates update roughly hourly. Refresh reuses quotes until','交易所價格約每小時更新。本機報價保留至')} ${time(book.expires_at)}.</p>`:''}
    <p>${t('Manual prices replace quotes per unit. Owned stock is used first. Changes apply immediately and clear on league or mode change.','手動價格會取代每件報價，優先使用已有材料。變更即時生效，切換聯盟或模式將清除設定。')}</p>
    <div class="bar">${searchInput('marketSearch',marketSearch,t('Find a crafting material…','搜尋材料…'))}${select('marketFilter',[['core',t('Relevant','常用')],['all',t('All materials','全部材料')],['edited',t('My edits','已設定')],...[...new Set(Object.values(fresh()?book.quotes:{}).map(q=>q.category))].sort().map(k=>[k,k])],marketFilter,'Price category')}</div>
    <div id="priceRows"></div>
    <div class="dialog-actions">${action('done',t('Done','完成'),'primary')}</div>`);
  drawPrices();
 }
 function drawPrices(){
  const pool=fresh()?book.quotes:{};
  const relevant=new Set([...core,...report.actions.map(a=>a.name),...(result?.special||[]).flatMap(x=>x.materials),...rows.filter(r=>['essence','perfect_essence'].includes(r.source)).map(r=>r.name)]);
  const names=[...new Set([...Object.keys(pool),...Object.keys(materials),...core,...Object.keys(prices),...Object.keys(stock)])]
   .filter(name=>matches(name+' '+tc.material(name),marketSearch)&&(marketFilter==='all'||(marketFilter==='core'?(marketSearch.trim()||relevant.has(name)):marketFilter==='edited'?(prices[name]||stock[name]):pool[name]?.category===marketFilter)))
   .sort((a,b)=>((marketFilter==='core'?(core.includes(a)?core.indexOf(a):99)-(core.includes(b)?core.indexOf(b):99):0)||a.localeCompare(b)));
  const ssf=mode==='ssf';
  $('priceRows').innerHTML=`<div class="price-row price-head ${ssf?'stock-only':''}"><span>${count(names.length)} ${t('materials','項材料')}</span>${ssf?'':`<span>${t('ex','崇高石')}</span><span>${t('Override','手動價')}</span>`}<span>${t('Owned','已有')}</span></div>
   ${!names.length?`<p>${t('No matching materials. Try another name or category.','找不到符合的材料，請更換名稱或類別。')}</p>`:''}
   ${names.slice(0,100).map(name=>{
    const q=pool[name],volume=q?.volume==null?'':t('Volume ','成交量 ')+decimal(q.volume,1)+' '+esc(tc.material(q.primary));
    return `<div class="price-row ${ssf?'stock-only':''}"><div class="price-name">${art(name)}<div>${esc(tc.material(name))}${q?`<small>${link(q.source,q.category)} ${volume}</small>`:''}</div></div>
    ${ssf?'':`<span>${name==='Exalted Orb'?'1':q?decimal(q.ex,6):'—'}</span><input aria-label="${esc(tc.material(name))} ${t('price','價格')}" data-price="${esc(name)}" type="number" min="0" step="any" placeholder="—" value="${esc(prices[name])}" ${name==='Exalted Orb'?'disabled':''}>`}
    <input aria-label="${esc(tc.material(name))} ${t('owned','庫存')}" data-stock="${esc(name)}" type="number" min="0" max="1000000" step="1" placeholder="0" value="${esc(stock[name])}"></div>`;
   }).join('')}
   ${names.length>100?`<p>${t('Showing 100. Narrow your search.','顯示前 100 筆，請縮小範圍。')}</p>`:''}`;
 }
 function editGoal(index){
  editing=index;groupDraft=[...(goals[index]||[])];
  dialog(t('Choose accepted modifiers','選擇可接受的詞綴'),`
    <p>${t('Pick one row for an exact tier, or several alternatives. Any one selected row satisfies this target. A number within the displayed range is not guaranteed.','單選指定階級，也可以複選可接受的替代詞綴。任一符合即達成此目標，實際數值不保證。')}</p>
    <div class="bar">${searchInput('targetSearch','',t('Search modifiers, names or tags','搜尋詞綴、名稱或標籤'))}
    ${select('targetScope',[['top',t('Highest per stat','各屬性最高等級')],['all',t('All tiers','所有階級')],['selected',t('Selected','已選取')]],editing>=0?'selected':'top','Eligible tiers')}</div>
    <div id="targetRows"></div>
    <div class="dialog-actions"><span id="targetTotal"></span>${action('clearDraft',t('Clear','清除'),'subtle')}${action('setGoal',t('Save target','儲存目標'),'primary')}</div>`);
  drawDraft();$('targetSearch').focus();
 }
 function drawDraft(){
  const scope=$('targetScope').value;
  const pool=rows.filter(r=>r.source==='normal'&&['P','S'].includes(r.side));
  const highest=new Map();
  const shape=r=>JSON.stringify([r.side,r.families,r.text.replace(/\(\d+(?:\.\d+)?[—–-]\d+(?:\.\d+)?\)|\d+(?:\.\d+)?/g,'#')]);
  for(const r of pool)if(r.level<=state.level)highest.set(shape(r),Math.max(highest.get(shape(r))||0,r.level));
  const available=pool.filter(r=>(scope==='selected'?groupDraft.includes(r.id):scope==='all'||highest.get(shape(r))===r.level)
   &&matches(tc.statSearch(r),$('targetSearch').value)).sort((a,b)=>b.level-a.level||a.text.localeCompare(b.text));
  $('targetRows').innerHTML=available.map(r=>{
   const current=state.mods.some(m=>m.id===r.id);
   const blocked=state.mods.some(m=>m.families.some(k=>r.families.includes(k)));
   return `<label class="target-row"><input type="checkbox" data-tier="${esc(r.id)}" ${groupDraft.includes(r.id)?'checked':''}>${slot(r.side)}
    <span>${esc(tc.effect(r))}<small>${esc(tc.modName(r))} · ${t('L','等級 ')}${r.level} ${current?t('· already on item','· 已有'):r.level>state.level?t('· level too low','· 物品等級不足'):blocked?t('· occupied family','· 詞綴族已佔用'):''}</small></span></label>`;
  }).join('')||`<p>${t('No matching tiers. Try all tiers.','沒有符合的階級，請嘗試所有階級。')}</p>`;
  draftCount();
 }
 function draftCount(){
  $('targetTotal').textContent=groupDraft.length+' '+t('selected','已選取');
 }
 function goalSummary(group,i){
  return `<div class="goal-summary"><b>${i+1}</b><div>${group.map(k=>{
   const r=sourceMap.get(k);
   return r?`<span>${esc(tc.effect(r))} ${state.mods.some(m=>m.id===k)?icon('check',14):''}</span>`:'';
  }).join(` <em>${t('or','或')}</em> `)}</div><div class="tools">${small('route:edit:'+i,'tune',t('Edit target','修改目標'))}${small('route:remove:'+i,'close',t('Remove target','移除目標'))}</div></div>`;
 }
 function controls(){
  const ssf=mode==='ssf';
  const field=(k,label,max='999999999')=>`<label>${label}<input id="rt-${k}" type="number" min="0" max="${max}" step="any" value="${esc(settings[k])}" required></label>`;
  const pick=(k,label,list)=>`<label>${label}${select('rt-'+k,list,settings[k],label)}</label>`;
  return `<section class="card route-inputs">
    <div class="route-item">${artwork(item,'tile-icon')}<div><h2>${esc(tc.itemName(item))}</h2><small>${rarityName(state.rarity)} · ${t('Level','等級')} ${esc(state.level??'—')} · ${report.open.P??'—'}${t('P','前綴')} / ${report.open.S??'—'}${t('S','後綴')} ${t('open','空位')}</small></div>
     <a class="text" href="#bench">${t('Edit item','編輯物品')}${icon('next',14)}</a></div>
    ${state.mods.length?`<div class="route-keepers">${state.mods.map((m,i)=>btn('protect:'+i,icon(m.keep?'lock':'unlock',14)+esc(tc.effect(m)),'keeper-toggle '+(m.keep?'kept':''),m.keep?t('Unprotect modifier','取消保護'):t('Protect modifier','保護詞綴'))).join('')}</div>`:''}
    <div class="between"><h3>${t('Required targets','必要目標')} ${sample?' · '+t('Example','範例'):''}</h3>${action('new',icon('plus',15)+t('Add target','新增目標'),'text',goals.length>=6||!report.rolls.length)}</div>
    <div class="route-goals">${goals.map(goalSummary).join('')||`<p>${t('Choose an ordinary modifier to start.','先選擇一般詞綴。')}</p>`}</div>
    <div class="route-settings">
     ${ssf?'':field('budget',t('Budget','預算'))+field('reserve',t('Reserve','保留金額'))+pick('unit',t('Unit','單位'),[['div','Divine'],['ex','Exalted']])}
    </div>
    <div class="grid-2">
     ${pick('objective',t('Optimize for','優先目標'),[['chance',t('Best chance','最高機率')],['cheapest',t('Lowest mean spend','最低平均支出')]])}
     ${pick('steps',t('Max clicks','最多操作次數'),[1,2,3,4,5,6].map(n=>[n,n]))}
    </div>
    ${field('minimum',t('Minimum success chance (%)','最低成功機率 (%)'),'100')}
    ${state.rarity==='Magic'&&rows.some(r=>r.source==='essence')?checkbox('essences',t('Allow Essence upgrades and equivalent crafted tiers','允許精髓升級與相同範圍的工藝詞綴'),settings.essences)+`<small>${t('Consumes the crafted slot. A guaranteed line can also block its family.','佔用工藝詞綴空位。必出詞綴也會封鎖該詞綴族。')}</small>`:''}
    ${deals.hasPermission()&&state.rarity==='Rare'&&rows.some(r=>r.source==='perfect_essence')?checkbox('essences',t('Compare targeted Essences and Mystic Alloy','比較指定移除的精髓與秘能合金'),settings.essences):''}
    ${state.rarity==='Magic'&&settings.essences||state.rarity==='Rare'&&(report.open.P>1||report.open.S>1)?checkbox('pair',t('Compare a double Exalt with Greater Exaltation','比較使用大幅提升之兆一次新增兩條詞綴'),settings.double):''}
    ${checkbox('unforced',t('Model unforced rolls as 50/50 prefix or suffix','假設未指定時前後綴各 50%'),settings.sides)}
    <small>${t('Optional assumption when both sides are open. Actual side odds are unknown.','兩側都有空位時的選用假設。實際機率未知。')}</small>
    ${profileEvidence()}
    ${deals.controls(goals,mode,league)}
    <div id="runArea"></div>
   </section>`;
 }
 function runArea(){
  const ready=(goals.length||deals.canValue(mode))&&report.rolls.length&&!calculating&&(mode!=='live'||(fresh()&&!busy));
  $('runArea').innerHTML=action('solve',icon('route')+(calculating?t('Comparing routes…','正在比較路線…'):!goals.length&&deals.canValue(mode)?t('Value current rare','評估目前稀有物品'):t('Compare routes','比較路線'))+icon('arrow'),'primary',!ready);
  if(category.role==='equipment'&&state.rarity==='Rare')$('runArea').innerHTML+=action('mechanics',icon('tune',15)+t('Check special crafts','特殊製作試算'),'outline mx-launch',calculating||mode==='live'&&(!fresh()||busy));
 }
 function render(){
  if(!Object.keys(materials).length)api('materials').then(data=>{materials=data;if(modal.open&&$('priceRows'))drawPrices()}).catch(notice);
  const need=mode==='live'&&!busy&&!fresh()&&!error;
  $('main').innerHTML=`<div class="heading"><h1>${t('Route planner','製作路線規劃')}</h1>${link('https://poe.ninja/docs/api','poe.ninja')}</div>
   ${pricingBar()}<div class="route-layout">${controls()}<div id="routeOutput" aria-live="polite"></div></div>`;
  drawResult();if(need)refresh();
 }
 function bill(materials){
  return `<div class="bill">${materials.map(m=>typeof m==='string'?`<span>${art(m)}${esc(tc.material(m))}</span>`:
   `<span>${art(m.name)}${m.quantity>1?esc(m.quantity)+' × ':''}${esc(tc.material(m.name))} <b>${m.owned?t('Owned','庫存'):ex(m.ex)}</b></span>`).join('')}</div>`;
 }
 function branches(route,depth=0){
  if(!route.branches?.length||depth>5)return '';
  return `<div class="steps">${route.branches.map(b=>{
   const sub=b.continuation, show=sub?.branches?.length;
   const text=`<div><span class="branch-odds">${pct(b.chance)}</span> ${esc(tc.message(b.outcome))}
    <p>${esc(tc.message(b.next))} ${sub?' · '+ex(sub.cost):''}</p></div>`;
   return show?`<details class="fork"><summary>${text}</summary>${bill(sub.materials)}${branches(sub,depth+1)}</details>`:`<div class="fork">${text}</div>`;
  }).join('')}</div>`;
 }
 const noteList=notes=>notes?.length?`<div class="warning">${[...new Set(notes)].map(s=>esc(tc.message(s))).join('<br>')}</div>`:'';
 function bestCard(best){
  const fields=[[t('Success','成功機率'),pct(best.success)],[t('Next click','下次操作'),ex(best.cost)],
   [t('Mean spend','平均支出'),ex(best.expected)],[t('Maximum','支出上限'),ex(best.maximum)]];
  return `<section class="card route-result"><h3>${result.status==='partial'?t('Best route found · partial search','目前最佳結果 · 搜尋未完'):t('Next action','下一步')} ${best.assumed?' · '+t('50/50 model','50/50 模型'):''}</h3>
   ${best.destructive?`<div class="warning">${t('Permanent removal','永久移除')} · ${esc(tc.effect(sourceMap.get(best.removed_id)))}</div>`:''}<h2>${esc(tc.message(best.action))}</h2>${bill(best.materials)}
   <div class="route-totals">${fields.map(([k,v],i)=>`<div><small>${k}</small><strong>${v}</strong>${i&&rate('Divine Orb')?`<small>${div([null,best.cost,best.expected,best.maximum][i])}</small>`:''}</div>`).join('')}</div>
   <p>${esc(tc.message(best.strategy))}${lang==='zh'||best.strategy.endsWith('.')?'':'.'} ${t('One base. All targets must be met. Cash spend uses owned materials first.','以一件基底為限，須達成所有目標。現金支出優先扣除庫存。')} ${best.source?link(best.source,t('Mechanics','機制來源')):''}</p>
   ${Object.keys(stock).length?`<p>${t('Mean material value including stock','含庫存平均耗材價值')} · ${ex(best.value)}</p>`:''}
   <h3>${t('After the roll','操作結果與後續步驟')}</h3>${branches(best)}
   <small>${t('Branch chances are conditional on reaching each step. Check your new item before continuing.','每個分支機率皆以到達該步驟為前提。繼續前請確認物品狀態。')}</small></section>`;
 }
 function secondary(){
  const all=[result.best,...(result.alternatives||[])].filter(Boolean);
  const other=result.special||[];
  return `${all.length>(result.best?1:0)?`<section class="card route-result"><h2>${t('Route comparison','路線比較')}</h2>
   ${result.minimum>0?`<p>${t('Minimum chance','最低成功率')} · ${pct(result.minimum)}</p>`:''}
   <div class="comparison"><h3>${t('First action','首次操作')}</h3><h3>${t('Success','成功率')}</h3><h3>${t('Mean','平均')}</h3><h3>${t('Max','最高')}</h3>
   ${all.map(r=>`<span>${esc(tc.message(r.action))}<small>${esc(tc.message(r.strategy))}${r.assumed?' · 50/50':''}${r.success<result.minimum?' · '+t('Below minimum','低於門檻'):''}</small></span><strong>${pct(r.success)}</strong><span>${ex(r.expected)}</span><span>${ex(r.maximum)}</span>`).join('')}</div></section>`:''}
   ${other.length?`<section class="card route-result"><h2>${t('Other options to review','其他可考慮的做法')}</h2>
   <p>${t('Single setups, outside the ranking. Prices account for owned stock. Outcome odds or restrictions need confirmation.','僅列單次操作，不參與排名。支出已扣除庫存，效果機率或限制需確認。')}</p>
   ${other.map(c=>`<details class="setup"><summary>${esc(tc.message(c.name))} <b>${c.cost==null?t('Unpriced','缺報價'):ex(c.cost)}${c.status==='unfunded'?' · '+t('Over budget','超出預算'):''}</b></summary>
   ${bill(c.materials.map(name=>({name,quantity:1,owned:c.owned?.[name],ex:rate(name)})))}<p>${esc(tc.message(c.reason))}</p>${c.missing?.length?`<p>${t('Missing','缺少')} · ${esc(c.missing.map(tc.material).join(', '))}</p>`:''}${link(c.source,t('Source','資料來源'))}</details>`).join('')}</section>`:''}
   ${result.rejected?.length?`<details class="card route-result"><summary>${t('Why some branches stopped','部分分支停止原因')} · ${result.rejected.length}</summary>
   ${result.rejected.map(a=>`<p><b>${esc(tc.message(a.action||a.code))}</b> · ${esc(tc.message(a.reason))}</p>`).join('')}</details>`:''}`;
 }
 function drawResult(){
  const out=$('routeOutput');
  runArea();
  if(message){out.innerHTML=noteList([message]);return}
  if(result?.preview){out.innerHTML=mechanics.render(result.preview);return}
  if(!result){
   const supported=Boolean(report.rolls.length);
   const title=!supported?t('Inspection only','僅供查閱'):calculating?t('Comparing funded branches…','比較預算內的路線…'):t('Compare before spending','先比較再製作');
   out.innerHTML=`<section class="card route-intro"><h2>${title}</h2>
    <p>${!supported?t('This item has no ordinary affix model. Choose an eligible base in the catalogue.','此物品沒有適用的一般詞綴模型，請從圖鑑選擇基底。'):t('Compare grades, directional Omens and roll orders on this item. The search checks whether each path stays within your budget, including misses.','比較此物品的通貨階級、指定前後綴預兆及操作順序。每個分支都會檢查預算，包括未命中的結果。')}</p>
    ${supported?`<div class="intro-step">${icon('lock',20)}<div><b>${t('Keep existing modifiers','保留現有詞綴')}</b><p>${t('Removals are off by default. Only explicitly selected lines can be lost. Locked lines must also exist on replacement bases.','預設不移除詞綴，僅能捨棄明確選取的詞綴。替代基底也須具備已鎖定的詞綴。')}</p></div></div>
    <div class="intro-step">${icon('layers',20)}<div><b>${t('Meet every target','達成所有目標')}</b><p>${t('Select acceptable tiers or alternatives within each goal. A hit means the listed tier, at any value in its range.','每個目標可選擇多個可接受的階級。只要符合階級即視為命中，不保證數值頂滿。')}</p></div></div>
    <div class="intro-step">${icon('route',20)}<div><b>${t('Check the next decision','檢查下一步')}</b><p>${t('Compare success, average spend and the most expensive funded outcome. Special mechanics with unknown odds stay separate.','比較成功率、平均支出及最高支出。機率未知的特殊做法分開列出。')}</p></div></div>`:`<a href="#library" class="text">${t('Browse items','瀏覽物品')}${icon('arrow')}</a>`}
    </section>${noteList(report.warnings.filter(w=>!w.startsWith('Community')&&!w.startsWith('Floor exception')))}`;
   return;
  }
  const r=result;
  const reason=r.rejected?.find(a=>['NO_STOCK','UNFUNDED','GOAL_CONFLICT','NO_SLOT','BIAS_ACTIVE','UNPRICED'].includes(a.code))?.reason||r.rejected?.[0]?.reason;
  out.innerHTML=deals.results(r.comparison,ex,pct,bill,branches)+(r.status==='inspect'?'':r.best?`${r.comparison?`<h3>${t('Route on the current item','目前物品的製作路線')}</h3>`:''}${bestCard(r.best)}`:`<section class="card route-result"><h2>${r.status==='complete'?t('Targets already met','已達成所有目標'):t('Stop before spending','先停止投入')}</h2>
    <p>${r.status==='complete'?t('Keep this item. No further addition is required.','請保留物品，無須繼續新增詞綴。'):esc(tc.message(r.rejected?.find(a=>a.code==='BELOW_MINIMUM')?.reason||reason)||t('No qualifying route found.','找不到符合條件的路線。'))}</p></section>`)+
   noteList([...(r.warnings||[]),...(r.missing?.length?[t('Missing prices · ','缺少報價 · ')+r.missing.map(tc.material).join(t(', ','、'))]:[])])+
   secondary()+`<div class="route-meta">${count(r.states)} ${t('states evaluated','個狀態')} · ${t('Spendable','可動用')} ${ex(r.context.spendable)} · ${t('Reserve','保留')} ${ex(r.reserve)}
    ${r.market.as_of?` · ${esc(tc.league(r.market.league))} · ${time(r.market.as_of)}`:''} · ${link('https://poe2db.tw/us/weightings',t('Weight source','權重來源'))}
    ${action('export',icon('save',14)+t('Save comparison','下載比較結果'),'text')}</div>`;
 }
 async function solve(preview=false,settingsOverride=null){
  const inputs=goals.length||preview?[...document.querySelectorAll('.route-inputs input')]:[];
  if(inputs.some(e=>!e.reportValidity()))return;
  if(mode==='live'&&!fresh())throw Error(t('Refresh market prices first.','請先更新價格。'));
  const payload={id:item.id,state:cleanInput(state),goals,budget:mode==='ssf'?'0':settings.budget,reserve:mode==='ssf'?'0':settings.reserve,
   unit:mode==='ssf'?'ex':settings.unit,prices,inventory:stock,mode:mode==='live'?'live':'manual',ssf:mode==='ssf',
   objective:settings.objective,minimum:(Number(settings.minimum)/100).toFixed(12),equal_sides:settings.sides,double:settings.double,essences:Boolean($('f-essences')?.checked),steps:Number(settings.steps)};
  if(!goals.length&&!preview)Object.assign(payload,{unit:'ex',budget:'0',reserve:'0',minimum:'0'});
  Object.assign(payload,deals.payload(mode,league,goals));
  if(preview){delete payload.comparison;payload.settings=settingsOverride||mechanics.options()}
  if(new TextEncoder().encode(JSON.stringify(payload)).length>131072)throw Error(t('Too much listing text. Remove some quotes and try again.','報價文字過長，請移除幾筆再試。'));
  if(mode==='live'){payload.league=league;payload.snapshot=book.id}
  invalidate();const task=generation;
  calculating=true;drawResult();
  try{
   const r=await api(preview?'mechanics':'optimize',payload);
   if(task!==generation)return;
   result=preview?{preview:r}:r;
  }catch(e){if(task===generation)message=e.message}
  finally{if(task===generation){
   calculating=false;
   if(view==='routes'){drawResult();if(window.innerWidth<800)$('routeOutput').scrollIntoView({block:'start'})}
  }}
 }
 function editPrice(e){
  const key=e.dataset.price||e.dataset.stock;
  const isStock=Boolean(e.dataset.stock);
  const map=isStock?stock:prices;
  const n=Number(e.value);
  const value=e.value.replace(/^\./,'0.');
  if(!e.checkValidity()||(value!==''&&(!Number.isFinite(n)||(!isStock&&n<=0)||!/^\d{1,12}(?:\.\d{1,12})?$/.test(value)))){
   e.setCustomValidity(t('Enter a positive price or a whole inventory count.','請輸入正價格或整數庫存。'));return;
  }
  if(!n)delete map[key];else map[key]=isStock?n:value;
  invalidate();
 }
 function changeSetting(e){
  const el=e.target,id=el.id;
  if(id==='priceMode'){setMarket(el.value,'');return}
  if(id==='priceLeague'){setMarket('live',el.value);return}
  if(id==='marketFilter'){marketFilter=el.value;drawPrices();return}
  if(id==='targetScope'){drawDraft();return}
  if(el.dataset.tier){
   const key=el.dataset.tier;
   groupDraft=el.checked?[...groupDraft,key]:groupDraft.filter(k=>k!==key);draftCount();return;
  }
  if(id.startsWith('rt-')&&el.tagName==='SELECT'){
   settings[id.slice(3)]=el.value;invalidate();drawResult();
  }
  if(id==='f-unforced'){settings.sides=el.checked;invalidate();drawResult()}
  if(id==='f-pair'){settings.double=el.checked;invalidate();drawResult()}
  if(id==='f-essences'){settings.essences=el.checked;invalidate();render()}
 }
 function onInput(e){
  const el=e.target,id=el.id;
  if(id==='targetSearch'){
   if($('targetScope').value==='selected')$('targetScope').value='all';
   drawDraft();
  }
  if(id==='marketSearch'){marketSearch=el.value;drawPrices()}
  if(el.dataset.price||el.dataset.stock){el.setCustomValidity('');editPrice(el)}
  if(id.startsWith('rt-')&&el.tagName==='INPUT'){settings[id.slice(3)]=el.value.replace(/^\./,'0.');invalidate();drawResult()}
 }
 document.addEventListener('change',changeSetting);
 document.addEventListener('input',onInput);
 modal.addEventListener('close',()=>{if($('priceRows'))rerender()});
 async function handle(key,param){
  switch(key){
   case 'refresh':return refresh();
   case 'chooseLeague':modal.close();go('routes');return;
   case 'rates':case 'material':
    marketSearch=key==='material'?tc.itemName(item):'';marketFilter=key==='material'?'all':'core';
    if(!Object.keys(materials).length)materials=await api('materials');
    if(mode==='live'&&!fresh()&&!busy)refresh();
    showMarket();return;
   case 'market':marketSearch='';marketFilter='core';showMarket();return;
   case 'done':
    for(const el of modal.querySelectorAll('input'))if(!el.reportValidity())return;
    modal.close();return;
   case 'new':editGoal(-1);return;
   case 'edit':editGoal(Number(param));return;
   case 'clearDraft':groupDraft=[];$('targetScope').value='top';drawDraft();return;
   case 'setGoal':
    if(!groupDraft.length||groupDraft.length>128)throw Error(t('Choose 1 to 128 acceptable tiers.','選擇 1 至 128 個可接受的階級。'));
    if(goals.some((g,i)=>editing!==i&&g.length===groupDraft.length&&g.every(k=>groupDraft.includes(k))))throw Error(t('That target is already selected.','已選擇相同目標。'));
    goals[editing<0?goals.length:editing]=groupDraft;modal.close();sample=false;break;
   case 'remove':goals.splice(Number(param),1);sample=false;break;
   case 'solve':return solve();
   case 'mechanics':return solve(true);
   case 'tuning':return solve(true,mechanics.readSettings());
   case 'export':{
    if(!result)return;
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
    link.download='craft-atlas-comparison.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000);return;
   }
  }
  invalidate();render();
 }
 return {loadItem,preset,invalidate,render,compare:(key,param)=>deals.handle(key,param,goals,mode,league),click:handle,addTarget,actionQuote,materialQuote};
})();
