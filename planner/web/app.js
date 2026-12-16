"use strict";
const $=id=>document.getElementById(id);
const words = (en,tw)=>lang === 'zh'?tw:en;
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const count=x=>x.toLocaleString('en-US');
const fmt=s=>String(s||'').replaceAll('_',' ').replace(/^\w/,x=>x.toUpperCase());
const odds=x=>x==null?'—':(x*100).toFixed(x<.001?4:2)+'%';
const paths={
 route:'M6 7a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM18 22a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5ZM9 4.5h8a3.75 3.75 0 0 1 0 7.5H7a3.75 3.75 0 0 0 0 7.5h8',
 mark:'M12 1 22 8 19 18 12 23 5 18 2 8Z M2 8h20M7 8l5-7 5 7-5 15zM5 18l2-10m12 10L17 8',
 bench:'M2 6h20q-1 5-7 6v2l3 4v2H6v-2l3-4v-2Q3 12 2 6Z M8 9h10M7 18h10',
 book:'M12 6q-5-4-10-2v15q5-2 10 1 5-3 10-1V4q-5-2-10 2v14',
 layers:'M2 7 12 2l10 5-10 5Z M2 12l10 5 10-5M2 17l10 5 10-5',
 paste:'M8 5H5v17h14V5h-3M8 3h8v4H8ZM9 12h6m-6 4h4',
 swap:'M4 7h16l-4-4M20 17H4l4 4',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 5v2',
 unlock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0m-4 8v2',
 search:'M10 3a7 7 0 1 0 .01 0M15 15l6 6',
 plus:'M5 12h14M12 5v14',close:'M6 6l12 12M6 18 18 6',
 arrow:'M5 12h14m-6-6 6 6-6 6',next:'M9 5l7 7-7 7',down:'M5 9l7 7 7-7',
 back:'M19 12H5l6 6M5 12l6-6',reset:'M3 11a9 9 0 1 1 2 7M3 4v7h7',
 undo:'M9 5 3 11l6 6m-6-6h10q8 0 8 8',
 tune:'M3 6h5m4 0h9m-18 6h11m4 0h3M3 18h3m4 0h11M8 4h4v4H8zm6 6h4v4h-4zM6 16h4v4H6Z',
 info:'M12 2a10 10 0 1 0 .01 0M12 11v6m0-10v.35',external:'M10 5H4v15h15v-6M13 3h8v8M21 3 10 14',
 spark:'m11 3 2 7 7 2-7 2-2 7-2-7-7-2 7-2Z M19 3v4m-2-2h4',check:'M4 12l5 5L20 6',
 flag:'M5 22V4q4-3 8 0t7 0v10q-4 3-8 0t-7 0',
 box:'m3 7 9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5m-9 5v10m-4-18 9 5',
 rule:'M4 3h16v18H4z M8 8l1 1 2-2m2 1h3m-8 6 1 1 2-2m2 1h3',
 list:'M9 5h12M9 12h12M9 19h12M3 5h1M3 12h1M3 19h1',
 globe:'M12 2a10 10 0 1 0 .01 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
 copy:'M8 8h13v13H8zM16 5V3H3v13h2',
 save:'M5 3h12l4 4v14H3V3zM8 3v6h8V3M7 21v-8h10v8'
};
const icon=(key,size=17)=>`<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24"><path d="${paths[key]}"/></svg>`;
const btn=(doit,label,css='',title='',disabled=false)=>`<button type="button" class="${css}" data-do="${esc(doit)}" ${title?`title="${esc(tc.label(title))}" aria-label="${esc(tc.label(title))}"`:''} ${disabled?'disabled':''}>${label}</button>`;
const small=(action,key,title,css='')=>btn(action,icon(key),'icon '+css,title);
const link=(url,label)=>/^https:\/\/[a-z0-9.-]+\//i.test(url)?`<a rel="noreferrer" target="_blank" href="${esc(lang==='zh'?url.replace('poe2db.tw/us/','poe2db.tw/tw/'):url)}">${esc(tc.label(label))} ${icon('external',13)}</a>`:'';
const options=(pairs,active)=>pairs.map(([k,v])=>`<option value="${esc(k)}" ${String(active)===String(k)?'selected':''}>${esc(tc.label(v))}</option>`).join('');
const select=(id,pairs,active,label)=>`<select id="${id}" aria-label="${esc(tc.label(label))}">${options(pairs,active)}</select>`;
const tabs=(action,pairs,active)=>pairs.map(([key,label])=>btn(action+':'+key,label,active===key?'active':'')).join('');
const txt=(en,tw)=>words(en,tw);
const labelSide=k=>k==='P'?txt('Prefix','前綴'):k==='S'?txt('Suffix','後綴'):txt('Other','其他');
const slot=k=>`<span class="slot ${esc(k)}">${k==='P'?txt('P','前'):k==='S'?txt('S','後'):'·'}</span>`;
let lang='en',catalog,item,category,rows=[],state,report,categories,revision=0,searchSeq=0,parseSeq=0,sourceMap;
let historyStack=[],importNotes=[],example=true,toastTimer;
let view='bench',panel='pool',side='',source='normal',filter='eligible',query='',sort='level',limit=32;
let actQuery='',actStatus='',libQ='',libClass='',libRole='',page=1,results=[],dialogMod;
const modal=$('dialog');
const roles={equipment:'裝備',jewel:'珠寶',flask:'藥劑',charm:'護符',relic:'聖物',currency:'通貨',special:'特殊',unique:'傳奇',cosmetic:'外觀',encounter:'遭遇'};
const roleName=x=>words(fmt(x),roles[x]||fmt(x));
let images=true;
try {images=localStorage.getItem('craft-atlas.images')!=='off'} catch {}
const failedArt=new Set();
function artwork(record,css='tile-icon'){
 const url=record?.icon;
 if(!images||!url||failedArt.has(url))return '';
 if(!url.startsWith('https://cdn.poe2db.tw/image/')&&!url.startsWith('https://web.poecdn.com/gen/image/'))return '';
 return `<img class="item-art ${css}" alt="" referrerpolicy="no-referrer" decoding="async" loading="${css==='hero-item'?'eager':'lazy'}" src="${esc(url)}">`;
}
document.addEventListener('error',e=>{
 const img=e.target;
 if(img instanceof HTMLImageElement&&img.classList.contains('item-art')){
  failedArt.add(img.src);img.remove();
 }
},true);
const rarityName=x=>words(x,({Normal:'普通',Magic:'魔法',Rare:'稀有',Unique:'傳奇'})[x]||x);
function toast(text){
  $('toast').textContent=tc.message(text);$('toast').hidden=false;
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,4600);
}
async function api(path,payload){
 const res=await fetch('/api/'+path,payload?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}:{});
 if(!res.ok)throw Error((await res.json()).error||'Unable to load data.');
 return res.json();
}
function notice(e){
 if(modal.open && $('feedback'))$('feedback').textContent=tc.message(e.message);else toast(e.message);
}
function dialog(title,html){
 modal.innerHTML=`<div class="dialog-head"><h2 id="dialog-title">${title}</h2>${small('close','close',txt('Close','關閉'))}</div>${html}<div id="feedback" role="alert"></div>`;
 if(!modal.open)modal.showModal();
}
function header(){
 document.title=txt('Craft Atlas · PoE 2','工藝圖鑑 · 流亡黯道２');
 document.documentElement.lang=lang==='zh'?'zh-Hant':'en';
 $('top').innerHTML=`<div class="nav"><a class="logo" href="#bench">${icon('mark',33)}<span>${txt('Craft Atlas','工藝圖鑑')}</span><b>${txt('POE 2','流亡黯道２')}</b></a><nav>
 ${[['bench','bench',txt('Workbench','工作台')],['routes','route',txt('Routes','路線')],['library','book',txt('Item catalogue','物品圖鑑')],['validation','rule',txt('Benchmarks','製作驗證')],['coverage','layers',txt('Data coverage','資料涵蓋')]].map(([key,ic,name])=>`<a href="#${key}" ${view===key?'aria-current="page"':''}>${icon(ic,18)}${lang==='en'&&['library','coverage'].includes(key)?`<span class="nav-full">${name}</span><span class="nav-short">${key==='library'?'Items':'Coverage'}</span>`:name}</a>`).join('')}</nav>
 <div class="tools">${btn('language',icon('globe')+words('繁中','英文'),'subtle')}${btn('paste',icon('paste')+txt('Paste item','貼上物品'),'primary')}</div></div>`;
 $('footer').innerHTML=`<div><span class="live"></span>${txt('Local snapshot','本機快照')} · ${txt('PoE 2','流亡黯道２')} ${esc(catalog.patch||'1.0')} · ${esc(catalog.date||'2026-12-17')}</div>${btn('images',images?txt('Hide online images','關閉線上圖片'):txt('Load online images','載入線上圖片'),'text')}<div>© ${txt('Grinding Gear Games','遊戲原廠')} · ${link('https://poe2db.tw/us/General_disclaimer','PoE2DB')} · ${link('https://creativecommons.org/licenses/by-nc-sa/3.0/','CC BY-NC-SA 3.0')}</div>`;
}
function blank(base,demo=false){
 const rarity=demo?'Rare':base.rarity||'Normal';
 return {level:base.profile?(demo?76:82):null,rarity,mods:[],flags:[],quality:0,adjust:{P:0,S:0},floor:demo?35:0,profile:base.profile||''};
}
function snapshot(){
 return structuredClone({state,importNotes,example});
}
function cleanInput(x){
 const keys=['rarity','level','mods','flags','quality','adjust','floor','profile','bias','roll','pending_side','tablet_passives'];
 const data=Object.fromEntries(keys.filter(k=>x[k]!==undefined).map(k=>[k,x[k]]));
 data.mods=(x.mods||[]).map(({id,side,keep,fractured,crafted,desecrated})=>({id,side,keep,fractured,crafted,desecrated}));
 return data;
}
function asModifier(r){
 return {...r,keep:false,fractured:false,crafted:['essence','perfect_essence'].includes(r.source),desecrated:r.source==='desecrated'};
}
async function load(id,input=null,notes=[],demo=false,preset=null){
 const seq=++revision;
 const response=await api('item?'+new URLSearchParams({id}));
 const base=response.item;
 const fresh={...blank(base,demo),...input,profile:base.profile||'',rarity:input?.rarity||(demo?'Rare':base.rarity||'Normal')};
 if(preset)fresh.mods=fresh.mods.map(m=>({...asModifier(response.rows.find(r=>r.id===m.id)),keep:m.keep}));
 if(demo){
   for(const name of ['Dazzling','of the Sharpshooter']){
    const row=response.rows.find(m=>m.name===name&&m.source==='normal');
    if(row)fresh.mods.push({...asModifier(row),keep:row.side==='S'});
   }
 }
 const checked=await api('check',{id,state:cleanInput(fresh)});
 if(seq!==revision)return;
 item=base;category=categories.get(base.category);state=fresh;report=checked;rows=response.rows;example=demo||Boolean(preset);importNotes=notes;
 sourceMap=new Map(rows.map(r=>[r.id,r]));
 historyStack=[];panel=report.rolls?.some(r=>r.eligible)?'pool':'actions';side='';source='normal';query='';filter='eligible';actQuery='';actStatus='';limit=32;sort='level';
 tc.index();deals.reset();deals.clearSaved();routes.loadItem(item,demo);
 if(preset)routes.preset(preset);
 modal.close();go(preset?'routes':'bench');window.scrollTo(0,0);
}
async function change(edit,undo=false){
 const seq=++revision;
 const updated=undo?historyStack.at(-1).state:structuredClone(state);
 if(!undo)edit(updated);
 const next=await api('check',{id:item.id,state:cleanInput(updated)});
 if(seq!==revision)return;
 if(undo){const old=historyStack.pop();example=old.example;importNotes=old.importNotes}
 else{historyStack.push(snapshot());if(historyStack.length>24)historyStack.shift();example=false}
 state=updated;report=next;modal.close();
 deals.reset();routes.invalidate();
 if(!report.pool_action&&panel==='pool'&&filter==='eligible')filter='';
 if(view==='bench')renderBench();
 if(view==='routes')routes.render();
}
function go(next){
 if(location.hash!=='#'+next){location.hash=next;return}
 render();
}
function render(){
 if(!item)return;
 view=['routes','library','coverage','validation'].includes(location.hash.slice(1))?location.hash.slice(1):'bench';
 header();
 if(view==='bench')renderBench();
 if(view==='library')library();
 if(view==='coverage')coverage();
 if(view==='validation')validation.render().catch(notice);
 if(view==='routes')routes.render();
}
function sideBlock(k){
 const cap=report.capacity[k],free=report.open[k],assigned=state.mods.filter(m=>m.side===k);
 const name=k==='P'?txt('Prefixes','前綴'):txt('Suffixes','後綴');
 return `<section class="affixes ${k}"><div class="between"><h3>${k?name:txt('Unresolved','待確認')}</h3>
 <span class="meter">${cap!=null?`${assigned.length} / ${cap}`:''}</span></div>
 ${assigned.map(m=>{
  let j=state.mods.indexOf(m);
  return `<div class="affix">${btn('mod:'+j,`<span>${esc(tc.effect(m))}</span><small>${m.tier?txt('T','階級 ')+esc(m.tier)+' · ':''}${esc(tc.modName(m))} ${m.fractured?txt('· Fractured','· 破裂'):''} ${m.crafted?txt('· Crafted','· 工藝'):''} ${m.desecrated?txt('· Desecrated','· 褻瀆'):''}</small>`,'mod-name')}${small('protect:'+j,m.keep?'lock':'unlock',m.keep?txt('Unprotect modifier','取消保護'):txt('Protect modifier','保護詞綴'),m.keep?'kept':'')}${small('mod:'+j,'tune',txt('Edit modifier','編輯詞綴'))}</div>`;}).join('')}
 ${free>0?btn('slot:'+k,icon('plus',15)+txt('Add '+labelSide(k).toLowerCase(),`新增${labelSide(k)}`)+`<span>${free} ${txt('open','空位')}</span>`,'open-slot'):''}</section>`;
}
function renderBench(){
 const unique=item.rarity==='Unique',modifiable=Boolean(item.profile)&&!unique;
 const current=state.implicit?.map(tc.affix).join(' · ')||tc.detail(item);
 const cap=report.capacity;
 const canSlots=modifiable&&(cap.P!=null||cap.S!=null||state.mods.length);
 const levelInput=`<label>${txt('Item level','物品等級')}<input id="level" type="number" min="1" max="100" value="${state.level??''}" placeholder="—"></label>`;
 const rarityInput=`<label>${txt('Rarity','稀有度')}${select('rarity',['Normal','Magic','Rare'].map(k=>[k,rarityName(k)]),state.rarity,'Rarity')}</label>`;
 const note=example?txt('Example item','範例物品'):txt('Selected item','已選物品');
 $('main').innerHTML=`<div class="heading"><div><h1>${txt('Crafting workbench','製作工作台')}</h1></div><div class="tools">${btn('undo',icon('undo')+txt('Undo edit','還原編輯'),'subtle','',!historyStack.length)}${btn('reset',icon('reset')+txt('Reset','重設'),'subtle')}</div></div>
 <div class="work"><aside><section class="card item-card"><div class="between cap"><span>${note}</span>${btn('change',icon('swap',15)+txt('Change base','更換基底'),'text')}</div>
 <div class="illustration">${artwork(item,'hero-item')}</div>
 <div class="identity"><h2 class="rar-${esc(state.rarity)}">${esc(tc.itemName(item))}</h2><div class="subline">${esc(tc.category(category))}${item.variant&&item.variant!==category.label?' · '+esc(tc.profile(item.variant)):''}${unique?' · '+rarityName('Unique'):''}</div>
 ${current?`<p class="base-text">${esc(current)}</p>`:''}
 ${state.enchant?.length?`<p>${esc(state.enchant.map(tc.affix).join(' · '))}</p>`:''}
 ${state.sockets?`<small>${txt('Sockets','插槽')} ${esc(lang==='zh'?tc.sockets(state.sockets):state.sockets)}</small>`:''}</div>
 ${modifiable?`<div class="fields">${rarityInput}${levelInput}${btn('options',icon('tune',18),'outline square',txt('Item settings','物品設定'))}</div>`:''}
 ${[...state.flags.map(k=>lang==='zh'?tc.label(k):fmt(k)),...(state.quality?[state.quality+'% '+tc.quality(state.quality_type)]:[])].map(f=>`<span class="chip">${esc(f)}</span>`).join('')}
 ${canSlots?sideBlock('P')+sideBlock('S')+(state.mods.some(m=>!m.side)?sideBlock(''):''):''}
 ${report.rolls.length?btn('plan',icon('route')+txt('Plan a craft','規劃製作路線')+icon('arrow',15),'outline plan-link'):''}
 ${routes.materialQuote(item.name)}
 <div class="between base-bottom">${link(item.source,txt('View base','基底來源'))}${btn('save',icon('save',14)+txt('Save locally','本機儲存'),'text')}</div></section>
 <div class="foot-tools">${btn('example',txt('Load example','載入範例'),'text')}${btn('saved',txt('Saved items','已存物品'),'text')}</div>
 </aside><section class="card panel"><div id="tabs"></div><div id="messages"></div><div id="filters"></div><div id="output"></div></section></div>`;
 drawPanel();
}
function profileEvidence(){
 const p=catalog.profiles.find(x=>x.id===item.profile);
 if(!p||!report.rolls.length)return '';
 const countOne=rows.filter(r=>r.source==='normal'&&r.weight===1).length;
 const status=p.status==='mixed'?txt('Estimated weights','社群權重估算'):txt('No reliable odds','無可靠機率');
 return `<details class="evidence"><summary>${status} · ${esc(txt(fmt(p.id),tc.profile(p.id)))}</summary>
  <div>${p.ordinary} ${txt('ordinary rows in the table','條一般詞綴')} · ${txt('Item level','物品等級')} ${state.level??'—'}</div>
  <p>${p.status==='mixed'?txt('Odds use community weights, conditional on the roll side. They have not been verified against game outcomes.','依社群權重及指定的前後綴位置估算機率，未經遊戲實測驗證。'):txt('The table has only unit, missing or zero weights. Random roll odds are withheld.','資料表權重全為一、缺少權重或全為零，因此不估算隨機出現機率。')}</p>
  ${countOne&&p.status==='mixed'?`<p>${countOne} ${txt('rows have weight 1, possibly a placeholder. Every chance that uses these rows may change.','條詞綴的權重為一，可能是暫填值。凡計算時包含這些詞綴，機率都可能有偏差。')}</p>`:''}
  ${link('https://poe2db.tw/us/'+p.id,txt('Source table','原始資料表'))} · ${link('https://poe2db.tw/us/weightings',txt('How weights are estimated','權重估算方式'))}
 </details>`;
}

function drawPanel(){
 const eligible=report.actions.filter(a=>a.status==='eligible').length;
 const all=report.rolls.filter(r=>r.eligible).length;
 const types=report.rolls.length&&rows.some(r=>r.source!=='normal');
 if(!report.rolls.length)panel='actions';
 $('tabs').innerHTML=`<div class="tabbar">${tabs('panel',[...(report.rolls.length?[['pool',icon('layers')+txt('Modifier pool','詞綴池')+` <b>${all}</b>`]]:[]),['actions',icon('rule')+txt('Crafting rules','製作規則')+` <b>${eligible}</b>`],...(types?[['special',icon('spark')+txt('Special mods','特殊詞綴')]]:[])],panel)}${small('help','info',txt('How it works','說明'))}</div>`;
 const alerts=[...new Set([...importNotes,...report.warnings.filter(s=>!s.startsWith('Community estimates'))])];
 $('messages').innerHTML=alerts.length?`<div class="warning">${alerts.map(s=>esc(tc.message(s))).join('<br>')}</div>`:'';
 if(panel==='actions'){
   $('filters').innerHTML=`<div class="bar">${searchInput('actionText',actQuery,txt('Find a currency or action','搜尋通貨或操作'))}${select('actStatus',[['',txt('All statuses','所有狀態')],['eligible',txt('Eligible','可使用')],['review',txt('Review','需確認')],['blocked',txt('Blocked','不可用')]],actStatus,'Status')}${btn('route:rates',icon('book',14)+txt(' poe.ninja',' 市場行情'),'outline')}</div>`;
   drawActions();return;
 }
 const special=panel==='special';
 const specSources=[...new Set(rows.filter(r=>r.source!=='normal').map(r=>r.source))].sort();
 const aug=report.pool_rarity==='Magic';
 const canRegal=state.rarity==='Magic'&&(['equipment','jewel'].includes(category.role)||category.id==='Waystones'||(category.id==='Tablet'&&state.tablet_passives>0));
 const gradeList=[[0,txt('Standard','一般')],[aug?44:35,txt('Greater','高階')+' · '+(aug?44:35)+'+'],[aug?70:50,txt('Perfect','完美')+' · '+(aug?70:50)+'+']];
 $('filters').innerHTML=`<div class="bar">${searchInput('modText',query,txt('Search modifiers or tags…','搜尋詞綴或標籤…'))}
 ${special?select('source',[['normal',txt('All sources','所有來源')],...specSources.map(k=>[k,lang==='zh'?tc.label(k):fmt(k)])],source,'Source'):
 `${canRegal?select('roll',[['regal','Regal'],['augment','Augment']],state.roll||(aug?'augment':'regal'),'Magic action'):''}${item.profile&&state.rarity!=='Unique'?select('floor',gradeList,state.floor,'Currency grade'):''}`}
 </div>
 <div class="between wrap"><div class="segments">${tabs('side',[['',txt('All','全部')],['P',txt('Prefixes','前綴')],['S',txt('Suffixes','後綴')]],side)}</div>
 ${special?'':select('status',[['eligible',txt('Eligible only','可出現')],['highest',txt('Highest per stat','各屬性最高等級')],['',txt('All modifiers','所有詞綴')],['blocked',txt('Excluded only','排除的詞綴')]],filter,'Modifier status')}</div>
 <div class="explain">${special?txt('Source-specific examples. Check the matching operation before using a line.','此處僅列特殊詞綴，需另確認操作條件。'):report.pool_action?artwork(report.actions.find(a=>a.name===report.pool_action),'currency-art')+esc(tc.message(report.pool_action))+' · '+txt('Chances assume the indicated side is forced.','機率以已指定前綴或後綴為前提。'):txt('No eligible roll. Review the item settings and crafting rules.','目前無可用結果，請確認物品設定及製作規則。')}</div>${special?'':profileEvidence()}`;
 drawRows();
}
function searchInput(id,q,hint){
 return `<label class="find">${icon('search')}<input id="${id}" type="search" value="${esc(q)}" placeholder="${hint}" aria-label="${hint}" maxlength="150" autocomplete="off"></label>`;
}
const matches=(s,q)=>q.toLowerCase().trim().split(/\s+/).every(k=>s.toLowerCase().includes(k));
function drawRows(){
 const special=panel==='special';
 const rolls=new Map(report.rolls.map(r=>[r.id,r]));
 const highest=new Set(report.highest);
 const lines=rows.filter(r=>{
   const check=rolls.get(r.id);
   if(special?(r.source==='normal'||(source!=='normal'&&r.source!==source)):(!check||(filter==='highest'?!highest.has(r.id):filter&&(filter==='eligible')!==check.eligible)))return false;
   return (!side||r.side===side)&&matches(tc.statSearch(r),query);
 });
 const value=r=>sort==='weight'?r.weight:sort==='chance'?(rolls.get(r.id)?.probability??-1):r.level;
 lines.sort((a,b)=>value(b)-value(a)||a.name.localeCompare(b.name));
 const summary=['P','S'].map(k=>{
   const valid=lines.filter(r=>r.side===k&&rolls.get(r.id)?.eligible);
   return valid.length&&valid.every(r=>rolls.get(r.id).probability!=null)&&query.trim()?`${labelSide(k)} · ${odds(valid.reduce((s,r)=>s+rolls.get(r.id).probability,0))}`:'';
 }).filter(Boolean);
 const col=(k,name)=>btn('sort:'+k,name+(sort===k?' ↓':''),'bare '+(sort===k?'gold':''));
 $('output').innerHTML=`${!special&&filter==='highest'?`<p class="explain">${txt('Highest eligible level for each matching stat pattern and family. Tier and roll quality can differ.','依屬性文字及詞綴群組顯示可出現的最高需求等級。階級及數值仍可能有差異。')}</p>`:''}<div class="between summary"><span>${count(lines.length)} ${txt('modifiers','個詞綴')}</span><span class="gold">${summary.join(' · ')}</span></div>
 ${lines.length?`<div class="line head"><span>${txt('Modifier','詞綴')}</span>${col('level',txt('Level','等級'))}${special?`<span>${txt('Source','來源')}</span>`:col('weight',txt('Weight','權重'))}${special?'<span></span>':col('chance',txt('Chance','機率'))}<span></span></div>
 ${lines.slice(0,limit).map(r=>{
  const check=rolls.get(r.id);
  const allowed=check?.eligible&&!state.flags.includes('uncertain');
  return btn('row:'+r.id,`<span class="line-main">${slot(r.side)}<span>${esc(tc.effect(r))}<small>${esc(tc.modName(r))}${r.tags?.length?' · '+esc(r.tags.slice(0,2).map(tc.tag).join(', ')):''}</small>${check&&!check.eligible?`<small class="reason">${esc(tc.message(check.reason))}</small>`:''}</span></span>
  <span>${esc(r.level)}</span><span class="weight">${special?esc((lang==='zh'?tc.label(r.source):fmt(r.source))):r.weight==null?'—':count(r.weight)}</span><strong class="${allowed?'chance':''}">${check?.eligible?odds(check.probability):''}</strong>${icon('next',15)}`,'line '+(check&&!allowed?'excluded':''));
 }).join('')}`:empty(txt('No matching modifiers','找不到符合的詞綴'),txt('Try a broader search or review the crafting rules.','試著調整篩選條件或查看製作規則。'))}
 ${lines.length>limit?btn('more',txt('Show more','顯示更多')+icon('down'),'outline more'):''}
 <div class="endnote">${txt('Side-conditional community estimates. Missing odds stay blank.','依前後綴分別估算。缺少可靠資料時不顯示機率。')} ${link('https://poe2db.tw/us/weightings',txt('Weights','權重來源'))}</div>`;
}
function drawActions(){
 const list=report.actions.filter(a=>(!actStatus||a.status===actStatus)&&matches([a.name,a.group,a.reason,tc.message(a.name),tc.message(a.reason)].join(' '),actQuery));
 const groups=[...new Set(list.map(r=>r.group))];
 $('output').innerHTML=`<div class="explain">${txt('Eligibility checks the item state. Review cost, availability and active Omens before committing.','此處只檢查物品狀態。操作前請確認價格、可取得性與已啟用的預兆。')}</div>`+
 (groups.length?groups.map(group=>`<h3 class="group">${esc(tc.message(group))}</h3>${list.filter(a=>a.group===group).map(a=>
 `<article class="action"><span class="badge ${esc(a.status)}">${esc(words(fmt(a.status),({eligible:'可使用',review:'需確認',blocked:'不可用'})[a.status]))}</span><div>${artwork(a,'currency-art')}<strong>${esc(tc.message(a.name))}</strong>${routes.actionQuote(a.name)}<p>${esc(tc.message(a.reason))}</p></div>${link(a.source,txt('Source','來源'))}</article>`).join('')}`).join(''):empty(txt('No matching actions','無符合的操作'),txt('Change the search or status filter.','請更換搜尋或狀態條件。')));
}
function empty(title,message){
 return `<div class="empty">${icon('search',25)}<h2>${title}</h2><p>${message}</p></div>`;
}
function viewRow(key){
 const r=sourceMap.get(key),check=report.rolls.find(x=>x.id===key);
 const allowed=check?.eligible&&state.rarity!=='Unique'&&!state.mods.some(m=>m.id===key)&&!state.flags.includes('uncertain');
 const ref=r.source!=='normal';
 const canRecord=ref&&['P','S'].includes(r.side)&&report.open[r.side]>0&&state.rarity==='Rare'&&
   ['desecrated','perfect_essence'].includes(r.source)&&r.level<=state.level&&!state.mods.some(m=>m.id===key||m.families.some(f=>r.families.includes(f))||
   (r.source==='desecrated'&&m.desecrated)||(r.source==='perfect_essence'&&m.crafted))&&!state.flags.length;
 dialog(esc(tc.modName(r)),`<p class="feature">${esc(tc.effect(r))}</p>
 <dl>${[[txt('Side','類型'),labelSide(r.side)],[txt('Modifier level','詞綴等級'),r.level],[txt('Source','來源'),(lang==='zh'?tc.label(r.source):fmt(r.source))],[txt('Families','詞綴群組'),r.families.map(tc.family).join(', ')],[txt('Tags','標籤'),r.tags.map(tc.tag).join(', ')],[txt('Row weight','基礎權重'),r.weight],[txt('Eligible weight on this side','同側可出現詞綴的總權重'),ref?null:report.weights[r.side]],[txt('Chance on this side','指定前後綴機率'),odds(check?.probability)]].map(([key,v])=>`<dt>${key}</dt><dd>${esc(v??'—')}</dd>`).join('')}</dl>
 <p>${esc(tc.message(check?.reason)|| (ref?txt('Source-specific record. No random addition or menu odds assumed.','此為特殊來源，不估算揭露機率。'):txt('This estimate assumes a forced side. A real roll is random.','此估算假設固定前後綴。實際結果為隨機。')))}</p>
 ${!ref?btn('target:'+key,icon('route')+txt('Set as a route target','設為製作目標'),'outline'):''}
 ${allowed||canRecord?`<p>${txt('Edit the hypothetical item to see the resulting slots and rules. No currency is used.','僅變更模擬狀態，檢查新空位與規則。不消耗任何通貨。')}</p><div class="dialog-actions">${btn('add:'+key,icon('plus')+(canRecord?txt('Record observed line','登錄已出現詞綴'):txt('Preview this roll','預覽此結果')),'primary')}</div>`:''}`);
}
function editMod(i){
 const m=state.mods[i];dialogMod=i;
 dialog(esc(tc.modName(m)),`<p class="feature">${esc(tc.effect(m))}</p>
 <p>${labelSide(m.side)} · ${txt('Modifier level','詞綴等級')} ${m.level??'—'} · ${esc(lang==='zh'?tc.label(m.source):fmt(m.source))}</p>
 ${m.id.startsWith('unresolved-')?`<p>${txt('Resolve this line using an advanced tooltip.','請使用進階物品說明確認此詞綴。')}</p>`:
 ['keep','fractured','crafted','desecrated'].map((k,j)=>checkbox(k,[txt('Protect this modifier','保護此詞綴'),txt('Fractured','破裂'),txt('Crafted','工藝'),txt('Desecrated','褻瀆')][j],m[k],(k==='desecrated'&&m.source==='desecrated')||(k==='crafted'&&['essence','perfect_essence'].includes(m.source)))).join('')}
 <p>${txt('Editor changes only affect this preview.','編輯只會影響預覽。')}</p>
 <div class="dialog-actions">${btn('remove',txt('Remove from preview','從預覽中移除'),'outline danger','',m.keep)}${btn('saveMod',txt('Save changes','儲存變更'),'primary')}</div>`);
}
function checkbox(k,name,value,disabled=false){
 return `<label class="tick"><input id="f-${esc(k)}" type="checkbox" ${value?'checked':''} ${disabled?'disabled':''}>${name}</label>`;
}
const flags=['corrupted','mirrored','sanctified','unidentified','marked','pending','revealed'];
function settings(){
 const bias=state.rarity==='Rare'&&['Amulets','Rings'].includes(item.category);
 const tags=['life','mana','defences','physical','fire','cold','lightning','chaos','attack','caster','speed','attribute'];
 const num=(id,label,val,lo,hi)=>`<label>${label}<input id="${id}" type="number" min="${lo}" max="${hi}" value="${val}"></label>`;
 dialog(txt('Item settings','物品設定'),`
 <div class="grid-2">${num('quality',txt('Quality (%)','品質 (%)'),state.quality,0,100)}
 ${category.id==='Tablet'?`<label>${txt('Tablet upgrades','碑牌升級')}${select('tablet',[['','Unknown'],[0,0],[1,1],[2,2]],state.tablet_passives??'','Tablet upgrades')}</label>`:'<div></div>'}
 ${num('adjP',txt('Prefix limit adjustment','前綴上限增減'),state.adjust.P,-3,3)}
 ${num('adjS',txt('Suffix limit adjustment','後綴上限增減'),state.adjust.S,-3,3)}</div>
 <p>${txt('Use adjustments only when supported by the item. Zero uses the base defaults.','僅依物品實際詞綴調整。零使用基底預設值。')}</p>
 <div class="grid-2">${flags.map((k,j)=>checkbox(k,words(fmt(k),['已汙染','已複製','已聖化','未鑑定','熔爐標記','尚待揭露','已顯示選項'][j]),state.flags.includes(k))).join('')}</div>
 <label>${txt('Reserved reveal side','揭露保留位置')}${select('pendingSide',[['',txt('Unknown','未知')],['P',labelSide('P')],['S',labelSide('S')]],state.pending_side||'','Reserved side')}</label>
 ${bias?`<h3>${txt('Catalyst scenario','催化劑模擬')}</h3><div class="grid-2"><label>${txt('Bias tag','加權標籤')}${select('bias',[['',txt('No bias','不加權')],...tags.map(k=>[k,tc.tag(k)])],state.bias?.tag||'','Bias')}</label>${num('factor',txt('Hypothetical multiplier','假設倍率'),state.bias?.factor||5,1,20)}</div><p>${txt('Sensitivity test for one Exalt only. The actual multiplier is unverified.','僅供單次崇高石試算。實際倍率未經證實。')}</p>`:''}
 <div class="dialog-actions">${btn('apply',txt('Apply settings','套用設定'),'primary')}</div>`);
}
function applySettings(){
 for(const e of modal.querySelectorAll('input[type=number]'))if(!e.value||!e.checkValidity())throw Error(txt('Check the numeric fields.','檢查輸入數值。'));
 const values=flags.filter(f=>$('f-'+f).checked);
 if(values.includes('revealed')&&values.includes('pending'))values.splice(values.indexOf('pending'),1);
 return change(s=>{
   s.quality=Number($('quality').value);
   s.flags=[...s.flags.filter(k=>!flags.includes(k)),...values];
   s.adjust={P:Number($('adjP').value),S:Number($('adjS').value)};
   if($('tablet'))s.tablet_passives=$('tablet').value===''?null:Number($('tablet').value);
   s.pending_side=values.some(k=>['pending','revealed'].includes(k))?$('pendingSide').value:'';
   if($('bias')?.value)s.bias={tag:$('bias').value,factor:Number($('factor').value)};
   else delete s.bias;
 });
}
function itemTile(i){
 return btn('item:'+i.id,`${artwork(i)}<span class="tile-name"><strong class="${i.rarity==='Unique'?'rar-Unique':''}">${esc(tc.itemName(i))}</strong><small>${esc([tc.category(categories.get(i.category)),tc.profile(i.variant),i.base!==i.name?txt(i.base,i.base_zh):''].filter((v,k,a)=>v&&a.indexOf(v)===k).join(' · '))}</small>${i.detail?`<small class="tile-detail">${esc(tc.detail(i))}</small>`:''}${i.status!=='available'?`<small class="reason">${esc(lang==='zh'?tc.label(i.status):fmt(i.status))}</small>`:''}</span>${icon('next',16)}`,'tile',tc.detail(i)||tc.itemName(i));
}
const sortedCats=()=>[...categories.values()].sort((a,b)=>a.label.localeCompare(b.label));
function library(){
 const menu=sortedCats().filter(c=>!libRole||c.role===libRole);
 const kinds=[...new Set(sortedCats().map(c=>c.role))].sort();
 $('main').innerHTML=`<div class="heading"><h1>${txt('Item catalogue','物品圖鑑')}</h1><span class="subline">${count(catalog.itemCount)} ${txt('records','筆記錄')}</span></div>
 <section class="card library"><div class="bar">${searchInput('search',libQ,txt('Search by item, class or base…','依物品、種類或基底搜尋…'))}
 ${select('role',[['',txt('All types','全部物品類型')],...kinds.map(k=>[k,roleName(k)])],libRole,'Types')}
 ${select('category',[['',txt('All categories','所有種類')],...menu.map(c=>[c.id,tc.category(c)+` (${c.count})`])],libClass,'Category')}
 ${small('clearSearch','reset',txt('Reset filters','重置篩選'),'outline')}</div>
 <div class="quick">${[['Amulets','Amulets'],['Body_Armours','Body armours'],['Jewels','Jewels'],['Unique_item','Uniques'],['Stackable_Currency','Currency'],['Omen','Omens']].map(([k,v])=>btn('class:'+k,txt(v,tc.category(categories.get(k))),'pill '+(libClass===k?'active':''))).join('')}</div>
 <div id="libraryResults"></div></section>`;
 search().catch(notice);
}
function pager(){
 const total=Math.ceil(results.total/results.size);
 return `<div class="pager">${btn('prev',icon('back'),'icon outline','Previous page',page===1)}${page} / ${Math.max(total,1)}${btn('next',icon('arrow'),'icon outline','Next page',page>=total)}</div>`;
}
async function search(){
 const seq=++searchSeq;
 const response=await api('search?'+new URLSearchParams({q:libQ,category:libClass,role:libRole,page}));
 if(seq!==searchSeq||view!=='library')return;
 results=response;
 $('libraryResults').innerHTML=`<div class="between summary"><span>${count(results.total)} ${txt('matching records','筆符合結果')}</span>${pager()}</div>
 ${libClass&&categories.get(libClass).status==='disabled'?`<p class="warning">${txt('This class is disabled in the source index. Inspect records only.','此種類在來源索引為停用狀態。僅供查閱。')}</p>`:''}
 ${results.total?`<section class="tiles">${results.items.map(itemTile).join('')}</section><div class="endnote">${pager()}</div>`:empty(libClass==='Misc_Map_Items'?txt('Source page unavailable','資料來源無法取得'):txt('No matching records','找不到符合資料'),txt('Change the filters or search in English.','請調整篩選條件或更換關鍵字。'))}`;
}
function coverage(){
 const p=catalog.profiles;
 $('main').innerHTML=`<div class="heading"><h1>${txt('Data coverage','資料涵蓋')}</h1>${link('https://poe2db.tw/us/Modifiers','PoE2DB')}</div>
 <div class="stats">${[[catalog.itemCount,txt('Item records','物品記錄')],[categories.size,txt('Categories','物品種類')],[p.length,txt('Modifier tables','詞綴表')],[catalog.rowCount,txt('Modifier rows','詞綴資料列')]].map(([n,t])=>`<section class="card"><h2>${count(n)}</h2>${t}</section>`).join('')}</div>
 <section class="card coverage"><h2>${txt('Where are odds available?','哪些資料可計算機率？')}</h2>
 <p>${txt('Only eligible pools with usable relative weights receive estimates. Mixed tables can still contain uncertain entries. Other tables are candidate lists only.','僅在符合條件且有可用權重時才估算機率。混合權重仍可能包含未確認的資料。其餘僅列候選詞綴。')}</p>
 <div class="quick">${['mixed','unit','missing'].map((k,j)=>`<span class="pill">${p.filter(t=>t.status===k).length} · ${[txt('Mixed weights','混合權重'),txt('All ones','全為一'),txt('Missing or zero','缺值或零')][j]}</span>`).join('')}</div>
 <p>${txt('Category groups can overlap. Counts include legacy and special records. The Misc Map Items page was unavailable. Unresolved bases require verification.','類別可能重疊，並包含舊版和特殊物品。其他地圖物品網頁無法取得。未確認的基底須另行查證。')}</p>
 <p>${count(catalog.iconCount)} ${txt('records have a matched PoE2DB image. Unavailable images are omitted.','筆資料已配對流亡２編年史圖片。無圖片時僅顯示文字。')}</p>
 ${searchInput('coverageText','',txt('Filter categories and tables…','篩選分類與詞綴表…'))}
 <div id="coverageList"></div></section>`;
 coverageList('');
}
function coverageList(q){
 $('coverageList').innerHTML=sortedCats().filter(c=>matches([c.label,c.label_zh,c.role,...c.profiles,...c.profiles.map(tc.profile)].join(' '),q)).map(c=>{
 const profiles=c.profiles.map(id=>catalog.profiles.find(x=>x.id===id)).filter(Boolean);
 return `<section class="coverage-row"><div class="between">${btn('class:'+c.id,esc(tc.category(c))+icon('next',14),'text')}<small>${esc(c.status==='available'?txt('Indexed','已收錄'):lang==='zh'?tc.label(c.status):fmt(c.status))} · ${count(c.count)}</small></div>
 ${profiles.map(p=>`<div class="between"><span>${esc(lang==='zh'?tc.profile(p.id):fmt(p.id))}</span><small>${p.ordinary} + ${p.special} ${txt('special','特殊')} · ${esc(tc.label(p.status))}</small></div>`).join('')}</section>`;
 }).join('')||empty(txt('No matches','無結果'),'');
}
function showPaste(){
 dialog(txt('Paste item text','貼上物品文字'),`<p>${txt('Copy the advanced tooltip in game with Ctrl + Alt + C. Include item level and modifier headers. Text is processed on this computer.','請從遊戲中複製進階物品說明，包含物品等級和詞綴標頭。文字只在本機處理。')}</p>
 <textarea id="raw" maxlength="24000" rows="10" aria-label="${txt('Item text','物品說明')}" placeholder="${txt('Item Class: Amulets&#10;Rarity: Magic&#10;…','物品種類：項鍊&#10;稀有度：魔法&#10;…')}"></textarea>
 <div id="choices"></div><div class="dialog-actions">${btn('close',txt('Cancel','取消'),'outline')}${btn('parse',txt('Inspect item','檢查物品')+icon('arrow'),'primary')}</div>`);
 $('raw').focus();
}
async function parse(id){
 const seq=++parseSeq;
 const raw=$('raw').value;
 const result=await api('parse',{text:raw,id});
 if(seq!==parseSeq||!modal.open||!$('raw')||raw!==$('raw').value)return;
 let notes=[...result.warnings,...result.unresolved];
 if(result.item_id){
   if(result.state.mods.some(m=>m.id.startsWith('unresolved-'))&&!result.state.flags.includes('uncertain'))result.state.flags.push('uncertain');
   await load(result.item_id,result.state,notes);
   return;
 }
 $('choices').innerHTML=`<p>${esc(notes.map(tc.message).join(' '))}</p>`+(result.choices.length?`<h3>${txt('Choose the matching base','請選擇基底')}</h3>${result.choices.map(i=>btn('choose:'+i.id,`<strong>${esc(tc.itemName(i))}</strong> ${esc(tc.profile(i.variant))} <small>${esc(tc.detail(i))}</small>`,'choice')).join('')}`:
 `<p>${txt('No exact match. Try English item text or select a base manually.','無法比對。請確認物品說明或手動選擇基底。')}</p>${btn('change',txt('Browse catalogue','瀏覽圖鑑'),'outline')}`);
}
const storeKey='craft-atlas.saved.1';
function saved(visible=true){
 try{return JSON.parse(localStorage.getItem(storeKey)||'[]').filter(v=>Boolean(tc.classOf(v.id))===visible)}catch{return []}
}
function writeSaves(list){
 // Preserve entries from previously available categories, including gems.
 localStorage.setItem(storeKey,JSON.stringify([...list.slice(0,30),...saved(false)]));
 deals.clearSaved();
 routes.invalidate();
}
function storeCurrent(){
 const list=saved();
 list.unshift({...snapshot(),id:item.id,name:item.name,name_zh:item.name_zh,date:new Date().toLocaleString(),time:Date.now(),patch:catalog.patch,captured:catalog.date});
 writeSaves(list);
 toast(txt('Saved on this device.','已儲存於此裝置。'));
}
function showSaved(){
 dialog(txt('Saved items','已存物品'),`<p>${txt('Up to 30 recent saves in this browser. Reopening uses the current rules.','在此瀏覽器最多保留 30 筆。開啟時會重新套用目前規則。')}</p>`+
 (saved().map((v,j)=>`<div class="between">${btn('open:'+j,`<strong>${esc(tc.itemName(v))}</strong><small>${esc(lang==='zh'?(v.time?new Date(v.time).toLocaleString('zh-TW'):v.date.replace(/AM|PM/gi,k=>k.toUpperCase()==='AM'?'上午':'下午')):v.date)} · ${esc(rarityName(v.state.rarity))} · ${esc(v.state.level||'—')}</small>`,'choice')}${small('delete:'+j,'close',txt('Delete save','刪除'))}</div>`).join('')||`<p>${txt('No saved items.','尚未儲存物品。')}</p>`));
}
async function click(action){
 const [k,v]=action.split(':');
 switch(k){
 case 'plan':go('routes');break;
 case 'validation':return validation.click(v,action.split(':')[2]);
 case 'target':routes.addTarget(v);break;
 case 'route':return routes.click(v,action.split(':').slice(2).join(':'));
 case 'compare':return routes.compare(v,action.split(':')[2]);
 case 'language':
  lang=lang==='en'?'zh':'en';
  try{localStorage.setItem('craft-atlas.language',lang)}catch{}
  $('toast').hidden=true;modal.replaceChildren();render();break;
 case 'images':
  images=!images;failedArt.clear();render();
  try {localStorage.setItem('craft-atlas.images',images?'on':'off')} catch {}
  break;
 case 'close':++parseSeq;modal.close();break;
 case 'paste':showPaste();break;
 case 'parse':return parse();
 case 'choose':return parse(v);
 case 'save':storeCurrent();break;
 case 'saved':showSaved();break;
 case 'open':{
  const x=saved()[v];
  if(x.patch!==catalog.patch||x.captured!==catalog.date)throw Error(txt('Snapshot changed. Import the item again.','資料已更新。請重新匯入物品。'));
  return load(x.id,x.state,x.importNotes,x.example);
 }
 case 'delete':{
  const l=saved();l.splice(Number(v),1);writeSaves(l);showSaved();break;
 }
 case 'change':case 'clearSearch':case 'class':
  modal.close();libQ='';libClass=v||'';libRole='';page=1;go('library');window.scrollTo(0,0);
  $('search')?.focus({preventScroll:true});break;
 case 'item':return load(v);
 case 'example':return load(catalog.demo,null,[],true);
 case 'next':case 'prev':page+=k==='next'?1:-1;window.scrollTo(0,0);return search();
 case 'reset':{
   await change(s=>{for(const k of Object.keys(s))delete s[k];Object.assign(s,blank(item));});
   importNotes=[];query='';filter='eligible';side='';panel=report.rolls.some(r=>r.eligible)?'pool':'actions';renderBench();break;
 }
 case 'undo':if(historyStack.length)return change(null,true);break;
 case 'mod':editMod(Number(v));break;
 case 'options':settings();break;
 case 'apply':return applySettings();
 case 'saveMod':return change(s=>{
  for(const f of ['keep','fractured','crafted','desecrated'])if($('f-'+f))s.mods[dialogMod][f]=$('f-'+f).checked;
 });
 case 'remove':return change(s=>{if(!s.mods[dialogMod].keep)s.mods.splice(dialogMod,1)});
 case 'protect':return change(s=>{s.mods[v].keep=!s.mods[v].keep});
 case 'panel':panel=v;if(panel==='pool'&&!report.pool_action)filter='';side='';limit=32;query='';drawPanel();break;
 case 'slot':panel='pool';side=v;filter='eligible';query='';limit=32;drawPanel();$('modText')?.focus();break;
 case 'side':side=v;limit=32;drawPanel();break;
 case 'more':limit+=48;drawRows();break;
 case 'sort':sort=v;drawRows();break;
 case 'row':viewRow(v);break;
 case 'add':{
  const r=sourceMap.get(v);
  await change(s=>{
   if(r.source==='normal'&&report.pool_rarity!==s.rarity){
    s.rarity=report.pool_rarity;delete s.roll;s.floor=0;
   }
   s.mods.push(asModifier(r));
   if(r.source==='normal'&&s.rarity==='Magic'&&report.total_open===1){
    delete s.roll;s.floor=0;
   }
   if(r.source==='normal')delete s.bias;
  });
  toast(txt('Preview updated. Undo edit restores the previous state.','已更新預覽。可還原上次編輯。'));break;
 }
 case 'help':dialog(txt('About this preview','關於預覽'),`<p>${txt('Select a base or paste an advanced tooltip. New bases use item level 82 as an editable example. Click a modifier to preview a possible roll. The padlock protects a line when the rules check removals.','選擇基底或貼上進階物品說明。新基底預設使用可編輯的物品等級 82。點選詞綴模擬結果，鎖頭可在移除檢查時保護詞綴。')}</p>
 <p>${txt('P and S indicate prefix and suffix. Level is the modifier level, not its tier. Chance uses the weight of each eligible row divided by total weight on that side. Search sums matching rows separately for each side. Unknown probabilities are never treated as zero.','P 為前綴，S 為後綴。等級是詞綴需求等級，並非階級。機率以同側所有符合條件的權重作分母，依前後綴分別加總。未知機率不視為零。')}</p>
 <p>${txt('Names and effects use a versioned catalogue. Gameplay availability and special interactions need in-game confirmation. Calculations stay local. Item images load from PoE2DB unless disabled in the footer. No game actions are performed.','物品名稱及詞綴效果採用繁中資料快照。缺少對照時會標示。特殊互動及取得方式須於遊戲中確認。試算在本機執行。物品圖片來自流亡２編年史，可於頁尾關閉。本工具不會操作遊戲。')}</p>
 ${link('https://poe2db.tw/us/weightings','PoE2DB')}`);break;
 }
}
function input(e){
 const {id,value}=e.target;
 if(id==='modText'){query=value;limit=32;drawRows()}
 if(id==='actionText'){actQuery=value;drawActions()}
 if(id==='search'){libQ=value;page=1;search().catch(notice)}
 if(id==='coverageText')coverageList(value);
 if(id==='raw'){$('choices').replaceChildren();$('feedback').textContent=''}
}
async function selectValue(e){
 const {id,value}=e.target;
 if(id==='role'||id==='category'){
  if(id==='role'){libRole=value;libClass=''}else libClass=value;
  page=1;library();return;
 }
 if(id==='level'){
  if(!value||!e.target.checkValidity()){e.target.value=state.level??'';throw Error(txt('Use an item level from 1 to 100.','物品等級須為 1 至 100。'))}
  return change(s=>{s.level=Number(value)});
 }
 if(id==='rarity')return change(s=>{s.rarity=value;s.floor=0;delete s.bias;delete s.roll});
 if(id==='status'){filter=value;limit=32;drawPanel()}
 if(id==='actStatus'){actStatus=value;drawActions()}
 if(id==='source'){source=value;limit=32;drawRows()}
 if(id==='floor')return change(s=>{s.floor=Number(value)});
 if(id==='roll')return change(s=>{s.roll=value;s.floor=0});
}
document.addEventListener('input',input);
document.addEventListener('change',e=>selectValue(e).catch(notice));
document.addEventListener('click',e=>{
 const target=e.target.closest('button[data-do]');
 if(target&&!target.disabled)click(target.dataset.do).catch(notice);
});
window.addEventListener('hashchange',render);
async function init(){
 try{if(localStorage.getItem('craft-atlas.language')==='zh')lang='zh'}catch{}
 [catalog]=await Promise.all([api('catalog'),tc.init()]);categories=new Map(catalog.categories.map(c=>[c.id,c]));
 const start=location.hash;
 if(start.startsWith('#trial-')){
  const record=(await api('validation')).entries.find(e=>'#trial-'+e.id===start&&e.fixture);
  if(record)return load(record.fixture.item,record.fixture.state,[],false,record);
 }
 await load(catalog.demo,null,[],true);
 if(start==='#routes'||start==='#library'||start==='#coverage'||start==='#validation')go(start.slice(1));
}
document.addEventListener('DOMContentLoaded',()=>init().catch(e=>{$('main').textContent=txt('Could not load the local catalogue. '+e.message,'本機圖鑑載入失敗，請重新啟動應用程式。')}));
