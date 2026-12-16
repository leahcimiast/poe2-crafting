"use strict";
// A listing is an observation, never an API trade order. Only these local
// controls can authorize a removal, and permission never follows a new item.
const deals=(()=>{
 const t=txt;
 let offers=[],savedLeague='',manualLeague='',fees='0',salvage='0',allowed=[],labels=[],lastKind='base';
 const kinds=()=>({base:t('Replacement base or ready item','替代基底或成品'),now:t('Rare like the current item','與現況相符的稀有物品'),finished:t('Rare with targets met','達成目標的稀有物品')});
 const button=(key,label,css='outline',disabled=false)=>btn('compare:'+key,label,css,'',disabled);
 const activeLeague=(mode,league)=>mode==='live'?league:manualLeague;
 const modeLabel=(mode,league)=>mode==='live'?tc.league(league):manualLeague;
 const localItems=()=>saved().filter(v=>v.state?.profile&&tc.classOf(v.id)===item.category&&v.patch===catalog.patch&&v.captured===catalog.date&&!v.example);
 const leagueSaved=(mode,league)=>savedLeague!==''&&savedLeague===activeLeague(mode,league);
 const eligible=goals=>state.mods.filter(m=>state.rarity==='Rare'&&goals.length&&!m.keep&&!m.fractured&&sourceMap.has(m.id)&&!goals.flat().includes(m.id));
 const reset=()=>{allowed=[]};
 const clearSaved=()=>{savedLeague=''};
 const clearLeague=()=>{clearSaved();reset()};
 const choices=(mode,league)=>{
  const list=offers.filter(x=>mode!=='ssf'||x.owned);
  const room=Math.min(100-list.length,12-list.filter(x=>x.kind==='base').length);
  if(leagueSaved(mode,league)){
   for(const v of localItems().slice(0,room)){
    list.push({kind:'base',league:savedLeague,owned:true,id:v.id,state:cleanInput(v.state),label:v});
   }
  }
  return list;
 };
 function controls(goals,mode,league){
  const pool=eligible(goals);
  allowed=allowed.filter(k=>pool.some(m=>m.id===k));
  const n=choices(mode,league).length;
  return `<div class="deal-controls">
   ${state.rarity==='Rare'&&state.mods.length?button('permit',icon('lock',15)+t('Allow removals','允許移除詞綴')+` · ${allowed.length}`,allowed.length?'outline risk':'outline',!pool.length):''}
   ${button('open',icon('swap',15)+t('Bases & resale','替代基底與轉售估價')+(n?' · '+n:''))}
   </div>${allowed.length?`<small class="risk">${t('May lose one selected modifier','可能失去一條指定詞綴')} · ${allowed.map(k=>esc(tc.effect(sourceMap.get(k)))).join(' / ')}</small>`:''}`;
 }
 function permit(goals){
  dialog(t('Allow destructive routes','允許移除詞綴的製作路線'),`
   <p>${t('Choose lines you can afford to lose. A route may remove one selected line. If the next roll misses, the original line is still lost.','請勾選可以捨棄的詞綴。每條路線最多移除一條勾選的詞綴。即使下一次未命中，原詞綴也無法復原。')}</p>
   ${eligible(goals).map(m=>checkbox('drop-'+m.id,esc(tc.effect(m)),allowed.includes(m.id))).join('')}
   <p>${t('Locked, fractured and target lines are excluded. Editing the item clears this permission.','鎖定、破裂和目標詞綴均不可移除。編輯物品後會清除授權。')}</p>
   <div class="dialog-actions">${button('clear',t('Allow none','全部保留'))}${button('apply',t('Apply selection','套用選擇'),'primary')}</div>`);
 }
 function describe(x){
  const v=x.label;
  return v?`${esc(tc.itemName(v))} · ${rarityName(v.state.rarity)} · ${t('Level','等級')} ${esc(v.state.level??'—')}`:t('Item','物品');
 }
 const numeric=(id,label,value,max='999999999')=>`<label>${label}<input id="dl-${id}" type="number" min="0" max="${max}" step="any" required value="${esc(value)}"></label>`;
 function open(mode,league){
  const own=mode==='ssf',manual=mode!=='live',items=localItems();
  const leagueName=modeLabel(mode,league);
  dialog(t('Bases & resale','替代基底與轉售估價'),`<div class="deal-form">
    ${manual?`<label>${t('League for new observations','新增報價所屬聯盟')}<input id="dl-league" maxlength="100" required value="${esc(leagueName)}"></label>`:`<b>${esc(leagueName)}</b>`}
    ${items.length?checkbox('include',t('I own these saved bases in this league','這些已儲存的基底是我在此聯盟擁有的物品')+' · '+items.length,leagueSaved(mode,league))+`<small>${t('Automatically compare the newest matching saves, up to 12 starts including pasted bases. Skip examples and saves from other patches.','自動比較最近儲存、物品類別相同的基底，含貼上的基底最多 12 件。排除範例與其他版本的存檔。')}</small>`:''}
    ${own?`<p>${t('Only owned bases qualify. Save one on the workbench first.','僅比較自有基底，請先在工作台儲存。')}</p>`:`
    <p>${t('Copy the advanced tooltip from a listing. Use only asks observed in this league in the last 24 hours. Your entries stay in this tab.','請複製交易物品的進階說明，僅使用過去 24 小時內在此聯盟看到的開價。資料只保留在這個分頁。')} ${link('https://www.pathofexile.com/trade2',t('Official trade','官方交易市集'))}</p>
    <label>${t('Use listing as','報價用途')}${select('dl-kind',Object.entries(kinds()),lastKind,t('Use listing as','報價用途'))}</label>
    <textarea id="dl-text" rows="6" maxlength="24000" placeholder="${t('Paste one advanced item tooltip','貼上一件物品的進階說明')}"></textarea>
    <div class="grid-2">${numeric('price',t('Asking price','開價'),'')}<label>${t('Unit','單位')}${select('dl-unit',[['ex',t('Exalted','崇高石')],['div',t('Divine','神聖石')]],'ex',t('Unit','單位'))}</label>
    ${numeric('age',t('Hours ago · 0 for now','幾小時前看到，現在填 0'),'0','24')}
    <label>${t('Listing ID (optional)','刊登編號（選填）')}<input id="dl-id" maxlength="200"></label></div>
    ${button('add',icon('plus',14)+t('Add listing','加入報價'),'outline')}
    <details><summary>${t('Resale assumptions','轉售估價假設')}</summary><div class="grid-2">${numeric('fees',t('Selling costs (%)','出售成本（％）'),fees,'99.999')}${numeric('salvage',t('Net recovery on miss (ex)','失敗後可回收淨額（崇高石）'),salvage)}</div></details>`}
    ${offers.map((v,i)=>`<div class="deal-list"><div><b>${i+1} · ${kinds()[v.kind]}</b><br>${describe(v)}<small>${esc(tc.league(v.league))} · ${esc(v.amount)} ${v.unit==='div'?t('div','神聖石'):t('ex','崇高石')} · ${new Date(v.as_of).toLocaleString(lang==='zh'?'zh-TW':'en-GB')}</small></div>${small('compare:delete:'+i,'close',t('Delete quote','刪除報價'))}</div>`).join('')}
    <div class="dialog-actions">${button('done',t('Done','完成'),'primary')}</div></div>`);
 }
 function apply(mode,league){
  if($('dl-league'))manualLeague=$('dl-league').value.trim();
  if($('dl-fees')){
   for(const el of [$('dl-fees'),$('dl-salvage')])if(!el.checkValidity())throw Error(t('Check selling costs and recovery.','請檢查出售成本及回收金額。'));
   fees=$('dl-fees').value;salvage=$('dl-salvage').value;
  }
  savedLeague=$('f-include')?.checked?activeLeague(mode,league):'';
  if($('f-include')?.checked&&!savedLeague)throw Error(t('Enter a league.','請輸入聯盟。'));
 }
 async function handle(action,param,goals,mode,league){
  if(action==='open')return open(mode,league);
  if(action==='permit')return permit(goals);
  if(action==='clear'||action==='apply'){
   allowed=action==='clear'?[]:eligible(goals).filter(m=>$('f-drop-'+m.id)?.checked).map(m=>m.id);
  }else if(action==='delete'){
   offers.splice(Number(param),1);
  }else{
   if(action==='done'&&$('dl-text')?.value.trim())throw Error(t('Add the listing or clear the item text first.','請先加入報價或清除物品說明。'));
   if(action==='add'){
    const text=$('dl-text').value.trim(),kind=$('dl-kind').value,amount=$('dl-price').value,unit=$('dl-unit').value;
    const age=$('dl-age'),listing=$('dl-id').value.trim();
    const current=mode==='live'?league:$('dl-league').value.trim();
    if(!current||!text||!age.checkValidity()||!$('dl-price').checkValidity()||!(Number(amount)>0))throw Error(t('Enter a league, tooltip, positive price and valid age.','請填入聯盟、物品說明、正數價格及有效時間。'));
    if(offers.length>=100||kind==='base'&&offers.filter(v=>v.kind==='base').length>=12)throw Error(t('Limit of 12 bases and 100 total listings.','最多 12 件替代基底，報價總數上限 100 筆。'));
    const draft={kind,text,amount,unit,league:current,listing,as_of:new Date(Date.now()-Number(age.value)*3600000).toISOString()};
    const field=$('dl-text'),parsed=await api('parse',{text});
    if(!modal.open||field!==$('dl-text')||field.value.trim()!==text)return;
    if(!parsed.item_id||parsed.unresolved.length)throw Error(t('Use a uniquely identified base with every explicit modifier resolved.','請貼上基底及所有隨機詞綴均可辨識的物品。'));
    draft.label={...parsed.choices.find(v=>v.id===parsed.item_id),state:parsed.state};
    apply(mode,league);lastKind=kind;offers.push(draft);
   }else apply(mode,league);
  }
  routes.invalidate();routes.render();
  if(['add','delete'].includes(action))open(mode,league);
  else modal.close();
 }
 function payload(mode,league,goals){
  const list=choices(mode,league);
  labels=list;
  const result={expendable:goals.length?allowed:[]};
  if(list.length)result.comparison={league:activeLeague(mode,league),fee_percent:fees,salvage_ex:salvage,
   offers:list.map(({label,...data})=>data)};
  return result;
 }
 const reasons={
  PROXY:['Different successful results may have different prices. The estimate uses one median ask for every success.','不同成功結果的售價可能不同。此試算假設所有成功結果都以相同的開價中位數售出。'],
  INVALID:['Invalid item or price','物品或價格無效'],DUPLICATE:['Repeated listing','重複刊登'],WRONG_LEAGUE:['Different league','聯盟不符'],STALE:['Expired or future quote','報價已過期或時間錯誤'],BAD_PRICE:['Invalid price','價格無效'],
  NO_RATE:['Missing Divine rate','缺少神聖石匯率'],SSF:['Owned items only','僅限自有物品'],UNRESOLVED:['Missing or ambiguous item data','物品資料不足或無法辨識'],INCOMPATIBLE:['Different class or target pool','類別或目標詞綴池不符'],MISSING_KEEPER:['Missing a protected tier','缺少指定保留的詞綴階級'],
  NO_GOALS:['No targets','尚未設定目標'],UNFUNDED:['Over budget','超出預算'],NO_ROUTE:['No qualifying route','無符合條件的路線'],SEARCH_LIMIT:['Search incomplete','搜尋未完成'],RARE_ONLY:['Requires rare items','僅限稀有物品'],MISMATCH:['Different modifiers or remaining tiers','詞綴或可取得的階級不符'],WRONG_BASE:['Different base','基底不同'],SNAPSHOT:['Price snapshot changed','報價已變更'],LOCKED:['Item cannot be modified','無法改造此物品'],
  ASKS_ONLY:['Asking prices only. Actual sales, within-tier rolls, implicits and enchants are unknown.','僅供參考開價，無法確認成交價、階級內數值、固定詞綴及附魔的價值。'],
  THIN:['Sparse or dispersed quotes. No profit projection.','報價太少或價差過大，不估算收益。'],OUTLIERS:['Outlier prices excluded.','已排除離群價格。'],PARTIAL:['Incomplete search. No overall winner.','搜尋未完成，不選出最佳方案。'],
  UNPRICED:['Some materials have no price.','部分耗材無報價。'],SALVAGE_ZERO:['Assuming zero recovery on a miss.','假設失敗後無法回收任何金額。'],DIFFERENT_BASE:['Check base requirements and implicits before buying.','購買前請確認不同基底的需求及固定詞綴。']
 };
 const explain=code=>t(...(reasons[code]||['Check comparison data','請檢查比較資料']));
 function results(c,ex,pct,bill,branches){
  if(!c)return '';
  const name=i=>i===-1?t('Current item','目前物品'):`${i+1} · ${describe(labels[i])}`;
  const r=c.resale;
  const stats=(key,title)=>{
   const s=r[key];
   const confidence={low:t('Low','低'),medium:t('Medium','中'),high:t('High','高')};
   return `<div><small>${title}</small><strong>${s?ex(s.median):'—'}</strong>${s?`<small>${ex(s.low)} – ${ex(s.high)}<br>${s.count} ${t('matching asks','筆相符開價')} · ${t('Confidence','可信度')} ${confidence[s.confidence]}${s.outliers?' · '+s.outliers+t(' excluded',' 筆離群值'):''}</small>`:`<small>${t('No matching asks','無相符開價')}</small>`}</div>`;
  };
  const bases=c.candidates.filter(x=>x.status!=='excluded').sort((a,b)=>Number(b.index===c.winner)-Number(a.index===c.winner));
  const showStarts=c.candidates.some(x=>x.index!==-1);
  const showValues=labels.some(x=>x.kind!=='base');
  return `<section class="card route-result comparisons">
   <h2>${t('Bases & resale','替代基底與轉售估價')} ${button('open',t('Edit','編輯'),'text')}</h2>
   ${showStarts?`<p>${t('Purchase price is included in mean and maximum spend. Owned bases cost zero cash.','平均和最高支出均包含購入價，自有基底的購入支出為零。')}</p>
   ${bases.map(x=>`<div class="deal-option ${c.winner===x.index?'winner':''}">
    <b>${c.winner===x.index?t('Best option · ','最佳選擇 · '):''}${name(x.index)}</b>
    <small>${x.index===-1?t('Current','目前物品'):labels[x.index].owned?t('Owned','已擁有'):t('Purchase','購入')+' '+ex(x.price)} · ${t('Success','成功率')} ${pct(x.success)} · ${t('Mean','平均')} ${ex(x.expected)} · ${t('Max','最高')} ${ex(x.maximum)}</small>
    ${x.index!==-1&&x.route?`<details><summary>${esc(tc.message(x.route.action))}</summary>${bill(x.route.materials)}${branches(x.route)}</details>`:!x.route?t('Targets already met','已達成所有目標'):''}</div>`).join('')}`:''}
   ${showValues?`<h3>${t('Current item · median asking price','目前物品 · 開價中位數')}</h3><div class="grid-2 deal-stats">${stats('now',t('As it is','現況'))}${stats('finished',t('With targets','完成目標後'))}</div>
    <p>${t('Break-even asking price','損益兩平開價')} <b>${ex(r.break_even)}</b> · ${t('Expected gain vs selling now','相較立即出售的預期淨收益')} <b>${ex(r.incremental)}</b></p>
    <small>${t('Selling costs','出售成本')} ${esc(r.fee_percent)}% · ${t('Recovery on failure','失敗後回收')} ${ex(r.salvage_ex)}</small>
    <small>${t('Same base, quality, modifier tiers and remaining tier access. Includes the value of owned materials. A dash means insufficient evidence.','比較相同基底、品質、詞綴階級及其餘可取得階級。成本含自有耗材價值。橫線代表資料不足。')}</small>`:''}
   ${c.excluded.length?`<details><summary>${t('Excluded','已排除')} · ${c.excluded.length}</summary>${c.excluded.map(x=>`<p>${name(x.index)} · ${explain(x.reason)}</p>`).join('')}</details>`:''}
   ${c.warnings.map(code=>`<small>${explain(code)}</small>`).join('')}</section>`;
 }
 return {hasPermission:()=>allowed.length>0,handle,payload,controls,results,reset,clearLeague,clearSaved,canValue:mode=>mode!=='ssf'&&offers.some(x=>x.kind==='now')};
})();
