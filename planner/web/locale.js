"use strict";
// Keep localized presentation separate from row IDs, currency keys, and rules.
const tc=(()=>{
 const english=/[a-z]/i;
 const tags={
  defences:'防禦',bleed:'流血',block:'格擋',caster_critical:'法術暴擊',caster_damage:'法術傷害',caster_speed:'施法速度',
  chaos_damage:'混沌傷害',chaos_resistance:'混沌抗性',cold_resistance:'冰冷抗性',fire_resistance:'火焰抗性',lightning_resistance:'閃電抗性',
  elemental_damage:'元素傷害',elemental_resistance:'元素抗性',endurance_charge:'耐力球',flask:'藥劑',flat_life_regen:'每秒回復固定生命',
  frenzy_charge:'狂怒球',has_attack_mod:'含攻擊詞綴',life_flask:'生命藥劑',map_item_rarity:'地圖物品稀有度',map_monster_potency:'地圖怪物強度',
  map_monster_rarity:'地圖怪物稀有度',map_pack_size:'地圖怪物群規模',minion_damage:'召喚物傷害',minion_resistance:'召喚物抗性',
  minion_speed:'召喚物速度',physical_damage:'物理傷害',poison:'中毒',power_charge:'暴擊球',resource:'資源',runic_ward:'符文保護',
  strongbox_can_roll_vase_mods:'保險箱可出現花瓶詞綴',unveiled_mod:'揭露詞綴',upgraded_corruption_mod:'升級汙染詞綴',drop:'掉落',
  conquerors_ezomyte_mod:'征服者．伊澤麥',conquerors_karui_mod:'征服者．卡魯',conquerors_maraketh_mod:'征服者．馬拉克斯',
  conquerors_vampire_mod:'征服者．吸血鬼',amanamu_mod:'阿姆那姆詞綴',kurgal_mod:'柯戈詞綴',ulaman_mod:'烏拉曼詞綴',
  chaos_warband:'混沌軍團',blue_herring:'內部標籤（１）'
 };
 const dictionary={
  'poe.ninja':'市場行情','PoE2DB':'流亡２編年史','CC BY-NC-SA 3.0':'姓名標示－非商業性－相同方式分享 3.0',
  index:'分類索引','Previous page':'上一頁','Next page':'下一頁',Rarity:'稀有度',Status:'狀態',Source:'來源','Magic action':'魔法物品操作',
  'Currency grade':'通貨階級','Modifier status':'詞綴狀態','Tablet upgrades':'碑牌升級','Reserved side':'預留位置',Bias:'加權',
  'Eligible tiers':'符合條件的階級','Price category':'報價類別',Types:'類型',Category:'類別',League:'聯盟',Unknown:'未知',
  'Divine':'神聖石',Exalted:'崇高石',Regal:'富豪石',Augment:'增幅石',ex:'崇高石',div:'神聖石',exalted:'崇高石',divine:'神聖石',chaos:'混沌石',
  Currency:'通貨',Ritual:'祭祀',Essences:'精髓',Abyss:'深淵',Breach:'裂痕',Forgemarks:'熔爐標記',Delirium:'譫妄',Runes:'符文',SoulCores:'靈魂核心',Idols:'魔偶',Expedition:'探險',Verisium:'維里西姆',
  Breachstone:'裂痕石','Expedition Logbook':'探險日誌',mixed:'混合權重',unit:'權重全為一',missing:'權重缺失或為零',unresolved:'待確認',disabled:'已停用',available:'可使用',
  normal:'一般',corruption_upgrade:'汙染升級',soul:'靈魂',liquid:'液態情感',breach_caster:'裂痕．法術',socketable:'可鑲嵌物品',bonded:'命定',decay:'腐朽',
  essence:'精髓',perfect_essence:'完美精髓',corrupted:'已汙染',berserking:'狂暴',bloodmark:'鮮血標記',destruction:'破壞',breach_minion:'裂痕．召喚物',
  chronomancy:'時空術',desecrated:'褻瀆',breach_otherworldly:'裂痕．異界',marksman:'射手',unknown:'未確認',
  mirrored:'已複製',sanctified:'已聖化',unidentified:'未鑑定',pending:'尚待揭露',revealed:'已顯示選項',marked:'熔爐標記',uncertain:'待確認',
  fractured:'破裂',crafted:'工藝',Quality:'品質',Cultivated:'栽培',AssassinCoin1:'代幣（一）',AssassinCoin2:'代幣（二）',
  Waystones_low_tier:'低階換界石',Waystones_mid_tier:'中階換界石',Waystones_top_tier:'高階換界石',
  Normal:'普通',Rare:'稀有',Magic:'魔法',Unique:'傳奇',Unresolved:'未辨識',Stop:'停止',Prefix:'前綴',Suffix:'後綴',
  IncreasedEnergyShield:'最大能量護盾',IncreasedMana:'最大魔力',IncreasedLife:'最大生命',IncreaseSocketedGemLevel:'技能等級',
  Dexterity:'敏捷',Intelligence:'智慧',Strength:'力量',AllAttributes:'全能力',FireResistance:'火焰抗性',ColdResistance:'冰冷抗性',LightningResistance:'閃電抗性',ChaosResistance:'混沌抗性'
 };
 const leagues={'Conquerors of Wraeclast':'瓦爾克拉斯征服者','Standard':'標準','Hardcore':'專家','Early Access':'搶先體驗'};
 const lookup=(obj,key)=>Object.hasOwn(obj,key)?obj[key]:'';
 const safe=(s,otherwise)=>s&&!english.test(s)?s:otherwise;
 const shortId=s=>String(parseInt(String(s).slice(0,9),16)||0);
 let classesByItem={},classes={},materials={},profiles={},families={},localNames={},terms={},names=new Map();
 async function init(){
  const data=await api('zh');
  classesByItem=data.classes;classes=data.categories;materials=data.materials;profiles=data.profiles;families=data.families;localNames=data.names;
  Object.assign(tags,data.tags);
  terms=data.terms;
 }
 function index(){
  names=new Map();
  for(const r of rows){
   if(r.name)names.set(r.name,modName(r,true));
   if(r.text)names.set(r.text,effect(r,true));
  }
 }
 function itemName(i){
  if(lang!=='zh')return i.name;
  if(i.name==='[DNT-UNUSED] Unused Staff')return '未使用的長杖（資料庫停用項目）';
  return safe(i.name_zh||lookup(localNames,i.id),'未收錄繁中名稱（物品 '+(i.no||shortId(i.id))+'）');
 }
 function modName(m,force=false){
  if(!force&&lang!=='zh')return m.name||m.families?.[0]||fmt(m.source);
  const r=sourceMap?.get(m.id)||m;
  return safe(r.name_zh||lookup(materials,r.name),r.id.startsWith('unresolved-')?'未辨識詞綴':(lookup(dictionary,r.source)||'特殊')+'詞綴（編號 '+(r.no||shortId(r.id))+'）');
 }
 function effect(m,force=false){
  if(!force&&lang!=='zh')return m.text||m.name||'Unknown';
  const r=sourceMap?.get(m.id)||m, text=m.text||'';
  if(text&&!english.test(text))return text;
  const local=safe(r.text_zh,'')+(r.partial_zh?'【部分資料】':'');
  if(!local&&r.note_zh)return modName(r,true)+' · '+r.note_zh;
  if(!local)return '未收錄繁中效果（'+modName(m,true)+'）'+values(text);
  if(!text||text===r.text)return local;
  // A translated multi-stat line can reorder values. Insert actual rolls only
  // for a single unambiguous range, otherwise show them in original order.
  const rolls=[...text.matchAll(/(\d+(?:\.\d+)?)\s*\(([\d.]+)[—–~-]([\d.]+)\)/g)];
  const ranges=[...local.matchAll(/\(([\d.]+)[—–~-]([\d.]+)\)/g)];
  if(rolls.length===1&&ranges.length===1&&rolls[0][2]===ranges[0][1]&&rolls[0][3]===ranges[0][2])
   return local.replace(ranges[0][0],rolls[0][1]+ranges[0][0]);
  return local+values(text);
 }
 function values(s){
  const nums=s.replace(/\([\d.]+[—–~-][\d.]+\)/g,'').match(/[+-]?\d+(?:\.\d+)?%?/g);
  return nums?'（原文數值 '+nums.join('、')+'）':'';
 }
 function detail(i){
  return lang==='zh'?safe(i.detail_zh||i.note_zh,i.detail?'未收錄繁中說明':'')+(i.partial_zh?'【部分資料】':''):i.detail;
 }
 function profile(k){
  if(lang!=='zh'||!k)return k;
  const id=k.replaceAll(' ','_'),base=id.replace(/(_(?:str|dex|int))+$/,'');
  const suffix=id.slice(base.length).split('_').filter(Boolean).map(k=>({str:'力量',dex:'敏捷',int:'智慧'})[k]);
  return (lookup(classes,base)||lookup(dictionary,base)||lookup(profiles,base)||'其他類型')+(suffix.length?'（'+suffix.join('、')+'）':'');
 }
 function league(s,i){
  if(lang!=='zh'||!english.test(s))return s;
  const k=s.replace(/^HC /,'');
  return (k===s?'':'專家．')+(lookup(leagues,k)||('聯盟 '+(i===undefined?'（自訂）':i+1)));
 }
 const tag=s=>lang==='zh'?lookup(tags,s)||'內部標籤':fmt(s);
 const category=c=>lang==='zh'?c.label_zh||profile(c.id):c.label;
 const family=k=>lang==='zh'?lookup(dictionary,k)||lookup(families,k)||'詞綴群組':k;
 function term(key){
  if(!key||lang!=='zh'||!english.test(key))return key;
  return safe(lookup(materials,key)||lookup(dictionary,key)||names.get(key)||lookup(terms,key)||lookup(families,key)||lookup(tags,key)||lookup(classes,key),'');
 }
 function message(value){
  const s=String(value??'').trim();
  if(lang!=='zh'||!english.test(s))return value;
  const v=term(s)||translateRule(s,term)||translateMessage(s,term)||translateOptimization(s,term);
  return safe(v,'此項說明尚無可核實的繁中對照，請先確認再操作。');
 }
 function label(s){
  return lang==='zh'&&english.test(s)?term(s)||message(s):s;
 }
 function material(s){
  return lang==='zh'?term(s)||'未收錄繁中通貨名稱':s;
 }
 function affix(s){
  if(lang!=='zh'||!english.test(s))return s;
  const replace=[[' to maximum Energy Shield','最大能量護盾'],[' to maximum Mana','最大魔力'],[' to maximum Life','最大生命'],
   [' to Dexterity','點敏捷'],[' to Strength','點力量'],[' to Intelligence','點智慧'],[' to Fire Resistance','火焰抗性'],[' to Lightning Resistance','閃電抗性'],[' to Cold Resistance','冰冷抗性'],[' to Chaos Resistance','混沌抗性']];
  for(const [a,b] of replace)if(s.endsWith(a)&&!english.test(s.slice(0,-a.length)))return s.slice(0,-a.length)+b;
  return term(s)||'此行尚無繁中對照'+values(s);
 }
 function sockets(s){
  const colours={R:'紅',G:'綠',B:'藍',W:'白',A:'深淵'};
  return s.replace(/[A-Za-z]+/g,k=>lookup(colours,k)||'（種類待確認）');
 }
 function quality(s){
  return !s?label('Quality'):lang==='zh'?lookup(tags,s.toLowerCase())||term(s)||'品質':s;
 }
 const statSearch=r=>[r.name,r.text,...r.tags,...r.families,r.source,r.name_zh,r.text_zh,...r.tags.map(tag),...r.families.map(family)].join(' ');
 return {sockets,classOf:id=>lookup(classesByItem,id),init,index,itemName,modName,effect,detail,profile,category,tag,family,term,material,message,league,affix,label,quality,statSearch};
})();
