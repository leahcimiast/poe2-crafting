"use strict";
const mechanics=(()=>{
 const t=txt;
 const opts=()=>({floor:0,applications:20,factor:5,tag:null});
 let config=opts(),data,tab='',wellIndex=0,lichIndex=-1,markIndex=0,catIndex=0;
 const reset=()=>{config=opts();if([35,50].includes(state?.floor))config.floor=state.floor;data=null;tab='';wellIndex=markIndex=catIndex=0;lichIndex=-1};
 const pc=n=>n==null?'—':n===1?'100%':n===0?'0%':n<.000001?'&lt;0.0001%':n>.99995?'&lt;100%':(n*100).toFixed(n<.01?4:2)+'%';
 const ex=n=>n==null?'—':(n>0&&n<.0001?'&lt;0.0001':Number(n).toLocaleString('en-US',{maximumFractionDigits:4}))+t(' ex',' 崇高石');
 const material=name=>esc(tc.material(name));
 const row=k=>esc(tc.effect(sourceMap.get(k)));
 const label=name=>name?tc.material(name):t('Pending reveal','待揭露');
 const option=(id,pairs,value,caption)=>`<label>${caption}${select('mx-'+id,pairs,value,caption)}</label>`;
 const number=(id,v,caption,min,max,step=1)=>`<label>${caption}<input id="mx-${id}" type="number" min="${min}" max="${max}" step="${step}" value="${v}" required></label>`;
 const list=ids=>`<ul class="mx-pool">${ids.map(k=>`<li>${row(k)}</li>`).join('')}</ul>`;
 const evidence=(url,caption)=>link(url,t(...caption));
 const status=b=>b==null?'—':b.status==='missing'?t('Missing quote','報價不足'):b.status==='stock'?t('Insufficient stock','庫存不足'):ex(b.cost)+(b.status==='unfunded'?' · '+t('Over budget','超出預算'):'');
 function bill(b){
  if(!b)return '';
  return `<div class="mx-bill">${Object.entries(b.materials).map(([k,n])=>`<span>${n>1?n+' × ':''}${material(k)}${b.owned[k]?` · ${t('owned','已有')} ${b.owned[k]}`:''}${b.missing.includes(k)?' · '+t('missing','缺少'):''}</span>`).join('')}</div>`;
 }
 function expense(caption,b,more=''){
  if(!b)return '';
  return `<details class="mx-expense"><summary>${caption}<b class="${b.status==='ok'?'':'risk'}">${status(b)}</b></summary>${bill(b)}
    <small>${b.left==null?'':b.left<0?t('Short by ','尚缺 ')+ex(-b.left):t('After reserve and spend ','扣除保留金與支出後剩餘 ')+ex(b.left)}
    ${b.value==null?'':' · '+t('Value including stock ','含庫存價值 ')+ex(b.value)}</small>${more}</details>`;
 }
 function table(head,lines){
  return `<div class="mx-scroll"><table class="vb-table"><thead><tr>${head.map(c=>`<th>${c}</th>`).join('')}</tr></thead>
   <tbody>${lines.map(([name,...values])=>`<tr><th scope="row">${name}</th>${values.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
 }
 function readSettings(){
  const fields=['applications','factor'].map(k=>$('mx-'+k));
  if(fields.some(el=>!el.reportValidity()))throw Error(t('Check the scenario values.','請確認試算數值。'));
  config={floor:Number($('mx-floor').value),tag:$('mx-tag').value||null,applications:fields[0].valueAsNumber,factor:fields[1].valueAsNumber};
  return config;
 }
 const followups=(split,bills)=>{
  const choices=[[t('Plain → plain','無加權 → 無加權'),split.ordinary,bills.ordinary],
    [t('Biased → plain','加權 → 無加權'),split.fresh_plain,bills.fresh_plain],
    [t('Biased → biased','加權 → 加權'),split,bills.split],
    [t('Plain → decide','無加權 → 依結果決定'),split.plain_start,bills.plain_start],
    [t('Biased → decide','加權 → 依結果決定'),split.adaptive,bills.adaptive]];
  const options=split.adaptive.branches;
  return `<h3>${t('Two separate clicks','分兩次操作')}</h3><p>${t('Stop when complete or when a second click cannot finish. The chance of paying for a second click depends on the first roll.','已達標或第二次操作無法完成目標時停手。需要支付第二次費用的機率取決於首次操作。')}</p>
   ${table([t('First → second','首次 → 第二次'),t('Continue','繼續機率'),t('All targets','所有目標'),t('Mean','平均支出'),t('Maximum','最高支出')],
    choices.map(([name,v,b],i)=>[name,pc(i===0||i===3?split.ordinary.reach:split.reach),pc(v.all),ex(v.expected),status(b)]))}
   ${options.length?`<details class="mx-expense" open><summary>${t('How to decide after the first click','第一次操作後如何決定')}</summary>
   <p>${t('Use the selected bias only when it improves the next roll under this assumption. Stop on unlisted results. Recheck the budget and side Omen each time.','僅在所選假設下能提高第二次成功率時使用加權。遇到未列出的結果就停手。每次均須核對預算與指定詞綴位置的預兆。')}</p>
   ${table([t('First result','首次結果'),t('Plain','無加權'),t('Biased','加權'),t('Next','下一步')],options.map(v=>[v.ids.map(row).join(t(' or ',' 或 ')),pc(v.plain),pc(v.biased),v.reapply?t('Apply catalyst','使用催化劑'):t('Plain roll','無加權')]))}</details>`:''}
   ${expense(t('Two plain rolls','兩次無加權'),bills.ordinary)}
   ${expense(t('One fresh batch across two rolls','兩次操作合計一批催化劑'),bills.fresh_plain)}
   ${expense(t('Two fresh batches','兩次各用一批催化劑'),bills.split)}`;
 }

 function catalyst(){
  const c=data.catalyst;
  const selected=c?.sides[catIndex]||c?.sides[0];
  const tags=[['',t('Auto','自動')],...(c?.tags||[]).map(tag=>[tag,tc.tag(tag)])];
  const panel=`<div class="mx-fields">
   ${option('tag',tags,c?.tag||'',t('Catalyst tag','催化劑標籤'))}
   ${option('floor',[[0,'Exalted Orb'],[35,'Greater Exalted Orb'],[50,'Perfect Exalted Orb']].map(([k,v])=>[k,tc.material(v)]),config.floor,t('Orb grade','通貨階級'))}
   ${number('applications',config.applications,t('Units per batch','每批用量'),1,50)}
   ${number('factor',config.factor,t('Assumed weight ×','假設權重倍率'),1,20,'any')}
   ${btn('route:tuning',t('Recalculate','重新試算'),'outline')}</div><p hidden id="mx-unsaved" class="risk">${t('Inputs changed. Recalculate to update the results below.','輸入已變更，請重新試算以更新下方結果。')}</p>`;
  if(!selected)return panel+`<p>${t('Choose an eligible tagged target and a valid orb grade. Auto selects a matching tag.','請選擇可用的標籤目標與通貨階級。自動選項會配對符合的標籤。')}</p>`;
  const {single,pair,bills,split}=selected;
  const modes=[[t('No bias','無加權'),'plain'],[t('First only','僅第一條'),'first'],[t('Both draws','兩條均加權'),'both']];
  return panel+`<p>${t('The quantity sets the bill. It does not set quality or the multiplier. Check the actual quality gain before spending.','用量只決定費用，無法推算品質或倍率。投入前請確認每次實際增加的品質。')}</p>
   ${c.quality_warning?`<p class="risk">${t('Existing quality may be replaced. These bills price fresh batches with no quality credit.','現有品質可能被取代。此處以重新施作整批的費用估算，未扣抵既有品質。')}</p>`:''}
   ${c.sides.length>1?option('cat-side',c.sides.map((v,i)=>[i,labelSide(v.side)]),catIndex,t('Side','詞綴位置')):''}
   <h3>${material(c.catalyst)} · ${labelSide(selected.side)} · ${c.factor}×</h3>
   <p>${t('One roll hitting any outstanding target','單次擲出任一未達標的目標')} · ${pc(single.plain)} → <b>${pc(single.biased)}</b></p>
   ${pair?table([t('Two rolls','兩次擲骰'),t('Any target','任一目標'),t('All targets','所有目標'),t('Two matching tags','兩條標籤皆符合')],modes.map(([key,m])=>[key,pc(pair[m].any),pc(pair[m].all),pc(pair[m].tag_both)])):''}
   ${pair?`<p>${t('The community wiki reports bias on both rolls. Treat this as a hypothesis. Matching a tag can still miss the tier or crowd out a different target. Both slots fill in one click.','社群百科記載兩條都會加權，此處仍視為假設。命中標籤仍可能錯過指定階級，或降低另一目標的機率。一次操作會填滿兩個空位。')}</p>`:''}
   ${pair&&pair.both.all<pair.first.all?`<p class="risk">${t('Biasing the second draw lowers the chance of completing this set. Recheck the remaining goal after each separate roll.','第二條繼續加權反而降低完成這組目標的機率。分次操作時，每次都應重新確認剩餘目標。')}</p>`:''}
   ${expense(t('One plain roll','單次無加權'),bills.single)}
   ${expense(t('One biased roll','單次加權'),bills.biased)}
   ${expense(t('Double roll without catalyst','一次新增兩條，不使用催化劑'),bills.pair)}
   ${expense(t('Double roll with one batch','一次新增兩條，使用一批催化劑'),bills.combined)}
   ${split?followups(split,bills):''}
   <div class="mx-links">${evidence('https://poe2db.tw/us/Omen',['Omen rules','預兆規則'])}${evidence('https://www.poe2wiki.net/wiki/Omen_of_Catalysing_Exaltation',['Community estimate','社群估算'])}</div>
   ${pair?observations('pair',selected.side+'-'+c.tag+'-'+c.floor,pc(pair.both.tag_both)):''}`;
 }
 function well(){
  const entries=data.well;
  const index=entries[wellIndex]?wellIndex:0;
  const w=entries[index],lich=w.lich[lichIndex],q=lich||w;
  const extra=q.plain.cost==null||q.echo.cost==null?null:q.echo.cost-q.plain.cost;
  const echoValue=q.plain.value==null||q.echo.value==null?null:q.echo.value-q.plain.value;
  const plan=[w.direction,lich?.name,w.bone].filter(Boolean);
  return `<div class="mx-fields">
   ${option('bone',entries.map((v,i)=>[i,labelSide(v.side)+' · '+label(v.bone)]),index,t('Desecration','褻瀆方式'))}
   ${w.lich.length?option('lich',[[-1,t('No Lich Omen','不使用巫妖預兆')],...w.lich.map((v,i)=>[i,label(v.name)+' · '+v.ids.length])],lich?lichIndex:-1,t('Lich candidates','巫妖候選詞綴')):''}
   </div>
   <p>${w.bone?t('Activate the listed Omens before using the bone.','使用骸骨前先啟用列出的預兆。')+`<br><b>${plan.map(material).join(' → ')}</b>`:t('The bone was already spent. No additional Lich or side Omen can be applied now. Verify the original grade.','骸骨已消耗，現在無法補用巫妖或指定詞綴位置的預兆。請核對原先使用的階級。')}</p>
   <h3>${t('Before the first reveal','首次揭露前')}</h3>
   ${expense(t('Without Echoes','不使用迴響'),q.plain)}
   ${expense(t('With one optional reroll','預留一次重擲'),q.echo)}
   <p>${material('Omen of Abyssal Echoes')} · ${t('Additional spend','額外支出')} <b>${ex(extra)}</b> ${echoValue!=null?' · '+t('Value','價值')+' '+ex(echoValue):''}</p>
   <p>${t('Activate Echoes before the first reveal. Budget its full cost even if you keep the first menu. Reroll only if you can give up the first choices. The next menu and its odds are unknown.','若要使用迴響，請在首次揭露前啟用。即使保留第一組選項，也要預留完整費用。能接受放棄第一組時才重擲。第二組選項與機率未知。')}</p>
   ${echoValue!=null?`<div class="mx-threshold" data-value="${echoValue}">${number('benefit','',t('Extra value of success over fallback (ex)','成功比備選結果多出的價值（崇高石）'),0.000001,1e10,'any')}<div id="mx-threshold-text"></div></div>`:''}
   ${lich?`<h3>${material(lich.name)} · ${lich.ids.length}</h3>${list(lich.ids)}`:''}
   ${w.otherworldly.length?`<h3>${t('Possible otherworldly modifiers','可能出現的異界詞綴')}</h3>${list(w.otherworldly)}`:''}
   ${w.targets.length?`<details class="mx-expense"><summary>${t('Eligible ordinary targets','符合條件的一般目標')} <b>${w.targets.length}</b></summary>${list(w.targets)}</details>`:''}
   ${w.exceptions.length?`<p class="risk">${t('Depends on the minimum-level exception','須符合最低等級例外規則')}</p>${list(w.exceptions)}`:''}
   <p>${t('Candidate counts do not predict the offer. One chosen modifier occupies the slot. A Lich candidate need not fulfill an ordinary target.','候選數量無法推算出現機率。最後只能選一條詞綴填入空位，巫妖詞綴也不一定能達成一般目標。')}</p>
   <div class="mx-links">${evidence('https://poe2db.tw/us/Version_0.3.0b',['Reveal timing','揭露時機'])}${evidence('https://poe2db.tw/us/Omen',['Lich rules','巫妖規則'])}${evidence('https://poe2db.tw/us/Altered_Collarbone',['Otherworldly pool','異界詞綴池'])}</div>
   ${w.bone&&w.targets.length?observations('well',plan.join('/')+w.side):''}`;
 }

 function marks(){
  const i=data.marks[markIndex]?markIndex:0,m=data.marks[i];
  return `${option('mark',data.marks.map((v,n)=>[n,v.ids.map(k=>tc.effect(sourceMap.get(k))).join(' + ')]),i,t('Lines that would be lost','將失去的詞綴'))}
    <p class="risk">${m.approved?t('Only the selected losses are included.','僅計入允許捨棄的詞綴。'):t('Preview only. You have not authorized losing these lines.','僅供預覽，尚未授權捨棄這些詞綴。')}
    ${t('Apply all intended marks before reforging. The new results are fractured and permanent. A previous fracture prevents further marking.','請在重鑄前一次完成所有標記。新詞綴會永久破裂，已有破裂詞綴的物品無法再標記。')}</p>
    ${table([t('Material','材料'),t('Level floor','最低等級'),t('Rows','候選數'),t('Target rows','目標數'),t('Spend','支出')],m.grades.map(g=>[material(g.material),g.floor||'—',g.rows,g.targets.length,status(g.bill)]))}
    <p>${t('Preview of the ordinary pool on the selected side after removal, before any replacement. Each row assumes one grade for every mark. Actual outcomes, order, conflicts between new lines and chances are unverified.','假設移除選定詞綴後、尚未新增任何詞綴時，預覽該側的一般詞綴池。每列假設所有標記使用相同階級。實際結果、順序、新詞綴間的衝突與機率尚未確認。')}</p>
    ${m.grades.map(g=>expense(material(g.material)+' × '+m.ids.length,g.bill,list(g.targets))).join('')}
    ${m.upgrade?expense(t('Upgrade by one tier','提升一階'),m.upgrade,`<p>${t('Check the selected tier at the bench before confirming.','確認操作前請在工作台核對選定階級。')}</p>`):''}
    ${m.vials.length?`<h3>${t('Bloodmark candidates by vial','各鮮血瓶的鮮血標記候選詞綴')}</h3>${m.vials.map(v=>expense(material(v.name)+' · '+v.ids.length,v.bill,list(v.ids))).join('')}`:''}
    <div class="mx-links">${evidence('https://poe2db.tw/us/Forgemarks',['Forgemarks','熔爐標記'])}${evidence('https://poe2db.tw/us/Bloodmarks',['Bloodmarks','鮮血標記'])}${evidence('https://poexile.com/factions/guide/reforging/',['Level restrictions','物品等級限制'])}</div>`;
 }
 function repair(){
  const c=data.repeat;
  function path(q,title){
   if(!q)return `<p>${title} · ${t('No funded path meets these settings.','沒有符合設定且預算足夠的路線。')}</p>`;
   return `<h3>${title} · ${pc(q.success)}</h3><p>${q.path.map(material).join(' → ')}</p>
     ${expense(t('Mean','平均支出')+' '+ex(q.mean)+' · '+t('Maximum','最高支出'),q.bill)}`;
  }
  return `<p class="risk">${t('The selected line will be lost','將失去選定的詞綴')} · ${row(c.id)}</p>
   <p>${t('Before every attempt activate','每次操作前都要啟用')} <b>${material(c.direction)}</b>${t('. The other side must stay full. Stop on success. After each miss, check the new item before deciding whether to lose the new line.','。另一側必須維持滿綴。成功即停手，每次未命中都要重新核對物品，再決定是否捨棄剛新增的詞綴。')}</p>
   ${table([t('Per attempt','每次嘗試'),t('Weight share','權重占比'),t('Hit','命中率'),t('First bill','首次支出')],c.grades.map(g=>[material(g.orb),g.weight+' / '+g.total,pc(g.hit),status(g.bill)]))}
   <p>${c.tested} ${t('funded sequences tested. Maximum attempts','條預算內序列，最多嘗試次數')} · ${c.steps}</p>
   ${path(c.best,t('Best chance','最高機率'))}
   ${path(c.cheapest,t('Lowest mean spend at minimum','達到最低機率下的最低平均支出')+' '+pc(c.minimum))}
   <p>${t('Only repeated directional Chaos attempts are compared. This assumes the same pool reopens on each miss. No automatic removal or resale value is assumed.','只比較重複使用指定移除方向的混沌石。假設每次未命中後都能重新開放相同的詞綴池。未假設自動移除或轉售價值。')}</p>
   <div class="mx-links">${evidence('https://poe2db.tw/us/Omen',['Erasure rules','抹除預兆規則'])}${evidence('https://poe2db.tw/us/weightings',['Community weights','社群權重'])}</div>`;
 }
 function observations(kind,setup,model){
  const pair=kind==='pair';
  return `<details class="mx-observe" data-kind="${kind}" data-setup="${esc(setup)}"><summary>${t('Check against your actual attempts','比對實際製作紀錄')}</summary>
   <p>${pair?t('Count every double roll at the same actual quality, including misses. A hit means both added modifiers have the selected tag, at any tier.','請統計同一實際品質下每一次雙詞綴操作，包含未命中。兩條新增詞綴皆符合指定標籤才算命中，階級不限。'):t('Include every first reveal. A hit means at least one listed ordinary target was offered. Count a rescue only if the first menu missed and the reroll hit. Unused rerolls count as zero rescues.','請計入所有首次揭露。選項中至少出現一條列出的一般目標才算命中。只有首輪未命中、重擲後命中才算挽回。未使用重擲也計入總次數。')}</p>
   <div class="mx-fields">${pair?number('quality','',t('Actual quality %','實際品質百分比'),1,50):''}
    ${number('n','',t('Total attempts','總次數'),1,10000000)}
    ${number('hits','',pair?t('Both tagged','兩條皆符合'):t('First hits','首次命中'),0,10000000)}
    ${pair?number('one','',t('Exactly one tag hit','恰好一條符合'),0,10000000):number('saves','',t('Rescues','重擲挽回次數'),0,10000000)}</div>
   <p id="mx-stats"></p>
   ${pair?`<small>${t('Both-roll model','兩條均加權的模型')} · ${model}</small>`:''}
   <p>${t('Use comparable independent attempts. The 95% Wilson interval describes sampling uncertainty. These counts never change the optimizer. Save locally before switching cases.','請使用相同條件下的獨立嘗試。百分之九十五的威爾森信賴區間描述抽樣不確定性。紀錄不會影響規劃器。切換案例前請先存到本機。')}</p>
   <div class="mx-links"><button type="button" class="outline" id="mx-save">${t('Save counts','儲存統計')}</button>
    <button type="button" class="subtle" id="mx-load">${t('Load counts','載入統計')}</button><input type="file" accept=".json" hidden id="mx-file"></div>
   <small id="mx-feedback" role="status"></small></details>`;
 }
 function counts(){
  const panel=document.querySelector('.mx-observe');
  const obj={};
  for(const el of panel.querySelectorAll('input[type=number]')){
   if(!el.validity.valid)return null;
   obj[el.id.slice(3)]=el.valueAsNumber;
  }
  if(obj.hits+(obj.saves||obj.one||0)>obj.n)return null;
  return obj;
 }
 function interval(h,n){
   const z=1.95996398454,p=h/n,den=1+z*z/n,centre=(p+z*z/(2*n))/den,half=z*Math.sqrt((p*(1-p)+z*z/(4*n))/n)/den;
   return `${pc(p)} · 95% ${t('interval','信賴區間')} ${pc(h===0?0:centre-half)} – ${pc(h===n?1:centre+half)}`;
 }
 function stats(){
  const obs=counts();
  $('mx-stats').innerHTML=!obs?t('Check totals and required fields.','請確認總次數與必填欄位。'):(
    obs.saves==null?t('Neither tagged','兩條皆不符合')+' · '+(obs.n-obs.hits-obs.one)+'<br>'+t('Both tagged','兩條皆符合')+' · '+interval(obs.hits,obs.n):t('First menu','首次揭露')+' · '+interval(obs.hits,obs.n)+'<br>'+
     t('Gain from rerolls','重擲增加的機率')+' · '+interval(obs.saves,obs.n)+'<br>'+
     t('Overall','合計')+' · '+interval(obs.hits+obs.saves,obs.n));
 }
 function identity(){
  const el=document.querySelector('.mx-observe');
  return {schema:1,patch:data.patch,base:data.item_id,profile:data.profile,level:state.level,kind:el.dataset.kind,setup:el.dataset.setup,
    mods:state.mods.map(m=>[m.id,!!m.fractured,!!m.crafted,!!m.desecrated]).sort(),
    capacity:report.capacity,targets:el.dataset.kind==='well'?data.well[wellIndex].targets.slice().sort():[]};
 }
 function save(){
  const obs=counts();
  if(!obs){stats();return}
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify({context:identity(),counts:obs},null,2)],{type:'application/json'}));
  a.download='craft-atlas-'+identity().kind+'-'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
 }
 async function restore(input){
  try{
   const file=input.files[0];
   if(!file||file.size>32000)throw Error();
   const record=JSON.parse(await file.text());
   if(!input.isConnected)return;
   const fields=Array.from(document.querySelectorAll('.mx-observe input[type=number]'));
   if(JSON.stringify(record.context)!==JSON.stringify(identity())||!record.counts||Object.keys(record.counts).length!==fields.length||
       fields.some(el=>{const n=record.counts[el.id.slice(3)];return !Number.isInteger(n)||n<Number(el.min)||n>Number(el.max)})||
       record.counts.hits+(record.counts.saves||record.counts.one||0)>record.counts.n)throw Error();
   for(const el of fields)el.value=record.counts[el.id.slice(3)];
   stats();$('mx-feedback').textContent=t('Saved batch loaded.','已載入這批紀錄。');
  }catch{if(input.isConnected)$('mx-feedback').textContent=t('Invalid counts or a different crafting setup.','統計數值無效或製作條件不同。')}
  finally{input.value=''}
 }
 function threshold(el){
  const cost=Number(el.closest('[data-value]').dataset.value);
  const r=cost/el.valueAsNumber;
  $('mx-threshold-text').innerHTML=!el.validity.valid?'':r>1?t('Even a guaranteed rescue would cost more than the added value.','即使保證挽回，費用仍超過增加的價值。'):
    t('Break-even gain in overall chance','損益兩平所需的整體機率增幅')+' · '+pc(r)+'<br><small>'+t('Echo value ÷ gain on success. The actual reroll probability is unknown.','迴響價值除以成功增加的價值。實際重擲機率未知。')+'</small>';
 }
 function panel(){
   const tabs=[['bias',data.catalyst||(['Rings','Amulets'].includes(item.category)&&data.attempted),t('Catalysts','催化劑'),catalyst],
     ['well',data.well.length,t('Well of Souls','靈魂之井'),well],
     ['repair',data.repeat,t('Repeat Chaos','重複使用混沌石'),repair],
     ['mark',data.marks.length,t('Forgemarks','熔爐標記'),marks]].filter(v=>v[1]);
   const current=tabs.find(([k])=>k===tab)||tabs[0];
   if(!current)return `<p>${t('No verified setup for this item. Check for unresolved lines, pending choices, locked affixes or missing space.','目前物品沒有可核對的做法。請檢查未辨識詞綴、待選結果、鎖定詞綴或空位。')}</p>`;
   tab=current[0];
   return `<div class="mx-tabs">${tabs.map(([key,,title])=>`<button type="button" data-mx="${key}" aria-pressed="${key===tab}">${title}</button>`).join('')}</div>${current[3]()}`;
 }
 function redraw(){if($('mx-panel'))$('mx-panel').innerHTML=panel()}
 function render(v){
  if(data!==v){
   v.attempted=!!config.tag||config.floor>0;
   data=v;
   if(!data.well[wellIndex])wellIndex=0;
   if(!data.well[wellIndex]?.lich[lichIndex])lichIndex=-1;
   if(!data.marks[markIndex])markIndex=0;
   if(!data.catalyst?.sides[catIndex])catIndex=0;
   if(data.repeat&&tab!=='mark')tab='repair';
  }
  return `<section class="card route-result mx-card"><div class="between"><h2>${t('Special crafts','特殊製作試算')}</h2>${btn('route:export',icon('save',15)+t('Save','下載結果'),'text')}</div>
   <p>${t('Separate from route rankings. Each comparison starts with the same stock and spendable budget.','不列入路線排名。每項比較均使用相同庫存與可動用預算。')} <b>${ex(data.spendable)}</b> · ${t('Reserve','保留金額')} ${ex(data.reserve)}</p>
   <div id="mx-panel">${panel()}</div>
   <p class="mx-foot">${t('For a repeat-Chaos check, select one expendable line, fill the opposite side and allow at least two attempts. Recheck every result before spending again.','若要試算重複使用混沌石，請選取唯一可捨棄的詞綴、填滿另一側，並設定至少兩次操作。每次投入前請核對上次結果。')}</p></section>`;
 }
 document.addEventListener('click',e=>{
  const b=e.target.closest('[data-mx],#mx-save,#mx-load');
  if(!b)return;
  if(b.id==='mx-save')save();
  else if(b.id==='mx-load')$('mx-file').click();
  else if(tab!==b.dataset.mx){tab=b.dataset.mx;redraw()}
 });
 document.addEventListener('change',e=>{
  const el=e.target;
  if(el.id==='mx-file')return restore(el);
  if(el.id==='mx-bone'){wellIndex=Number(el.value);lichIndex=-1}
  else if(el.id==='mx-lich')lichIndex=Number(el.value);
  else if(el.id==='mx-mark')markIndex=Number(el.value);
  else if(el.id==='mx-cat-side')catIndex=Number(el.value);
  else return;
  redraw();
 });
 document.addEventListener('input',e=>{
  const el=e.target;
  if(['mx-factor','mx-floor','mx-applications','mx-tag'].includes(el.id))$('mx-unsaved').hidden=false;
  if(el.id==='mx-benefit')threshold(el);
  if(el.closest('.mx-observe')&&el.type==='number')stats();
 });
 return {reset,readSettings,render,options:()=>({...config})};

})();
