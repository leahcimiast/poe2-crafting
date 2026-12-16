// Local validation and market messages. Keep arbitrary pasted text and raw
// exception strings out of the interface. An empty result defers to the caller.
const TW_SERVER_MESSAGES = new Map([
  ['Duplicate JSON key.', '傳入的資料含有重複的欄位名稱。'],
  ['Invalid numeric input.', '輸入的數值無效。'],
  ['Request too large.', '傳送的資料量超過上限。'],
  ['Use the local app address.', '請使用本機應用程式的網址。'],
  ['Expected JSON.', '請用指定的結構化資料格式傳送內容。'],
  ['Expected a JSON object.', '請提供一組含有欄位名稱與對應值的資料。'],
  ['Invalid request size.', '傳送的資料量不符合規定。'],
  ['Unknown route.', '找不到這個請求的處理路徑。'],
  ['Could not evaluate this input.', '無法根據輸入的資料進行評估。'],
  ['Failed to fetch', '無法取得資料，請檢查本機服務是否正常運作。'],
  ['NetworkError when attempting to fetch resource.', '連線失敗，請檢查本機服務是否正常運作。'],
  ['Load failed', '載入失敗。'],

  ['Invalid or oversized text field.', '文字欄位格式錯誤或內容過長。'],
  ['Unsupported item state field.', '物品狀態含有不支援的欄位。'],
  ['Select a rarity.', '請選擇稀有度。'],
  ['Unique items cannot be changed to ordinary bases.', '傳奇物品無法改成一般基底。'],
  ['Unsupported minimum modifier level.', '不支援這個最低詞綴等級。'],
  ['Unknown item flag.', '無法辨識物品狀態標記。'],
  ['Unknown capacity adjustment.', '無法辨識詞綴數量上限的調整項目。'],
  ['Modifier profile does not match this item.', '詞綴池與這件物品不符。'],
  ['Check catalyst tag and multiplier.', '請確認催化劑標籤與加權倍率。'],
  ['Unsupported catalyst model.', '這件物品不支援催化劑模擬。'],
  ['Unknown reveal side.', '無法判定待揭露的詞綴是前綴或後綴。'],
  ['Unsupported roll action.', '不支援這種新增詞綴的方式。'],
  ['Expected up to 16 modifiers.', '請提供詞綴清單，最多可填 16 條。'],
  ['Duplicate or empty modifier ID.', '詞綴識別碼重複或空白。'],
  ['Modifier does not belong to this profile.', '這條詞綴不屬於目前的詞綴池。'],
  ['Invalid modifier side.', '請確認詞綴屬於前綴或後綴。'],
  ['Modifier controls must be boolean.', '詞綴選項只能設為開啟或關閉。'],
  ['Duplicate catalogue identifier.', '物品資料庫中有重複的識別碼。'],
  ['Unknown category.', '無法辨識這個類別。'],
  ['Unknown item type.', '無法辨識這個物品類型。'],
  ['Unknown item.', '找不到這件物品。'],
  ['Paste item text before importing.', '請先貼上物品文字再匯入。'],

  ['No advanced explicit modifier headers detected.', '找不到外顯詞綴的進階資訊標頭。'],
  ['Enter one copied item, up to 24,000 characters.', '請貼上一件物品的文字，最多 24,000 個字元。'],
  ['Paste one item with each property on its own line.', '請貼上一件物品的文字，每項屬性各占一行。'],
  ['Paste only one item at a time.', '一次只能貼上一件物品。'],
  ['Multiple item levels detected.', '找到多筆物品等級。'],
  ['Item level must be between 1 and 100.', '物品等級必須介於 1 至 100 之間。'],
  ['Invalid quality.', '品質數值無效。'],
  ['Select a matching base variant.', '請選擇相符的基底變體。'],
  ['Using the manually selected base. Verify the original item and profile.', '目前使用手動選擇的基底，請核對原始物品與詞綴池。'],
  ['The selected base conflicts with the copied item class.', '選擇的基底與貼上文字中的物品類別不符。'],
  ['The selected base conflicts with the copied rarity.', '選擇的基底與貼上文字中的稀有度不符。'],
  ['Choose the exact variant.', '請選擇確切的基底變體。'],
  ['No exact item match. Select a catalogue entry.', '找不到完全相符的物品，請從資料庫中選擇。'],
  ['Missing base name', '缺少基底名稱'],
  ['Unrecognized item class. Check the base before continuing.', '無法辨識物品類別，請先確認基底。'],
  ['This base requires additional verification.', '這個基底仍需進一步確認。'],
  ['Rarity', '稀有度'],
  ['Item level missing. The character requirement cannot substitute for it.', '缺少物品等級，無法以角色需求等級代替。'],
  ['Too many explicit modifiers. Check the pasted item.', '外顯詞綴數量過多，請核對貼上的物品資料。'],
  ['Confirm unresolved fields with the advanced tooltip before crafting.', '製作前請先對照物品進階資訊，確認尚未辨識的欄位。'],

  ['Expected true or false.', '此選項只能設為開啟或關閉。'],
  ['Choose one to six required modifiers.', '請選擇 1 至 6 條必要詞綴。'],
  ['Each target needs 1–128 accepted tiers.', '每項目標必須指定 1 至 128 個可接受的階級。'],
  ['A target is outside the ordinary pool.', '有目標詞綴不在一般詞綴池中。'],
  ['Duplicate target or tier.', '目標或階級重複。'],
  ['Prices belong to a different league.', '這組價格來自其他聯盟。'],
  ['Prices expired. Refresh the market.', '價格已過期，請更新市價。'],
  ['The market changed. Refresh prices and review the new rates.', '市價已變動，請更新價格並確認最新匯率。'],
  ['No searched route met the requested success floor.', '搜尋到的製作路線都未達最低成功率。'],
  ['Select a league.', '請選擇聯盟。'],
  ['Supply one league ID.', '請提供一個聯盟識別碼。'],
  ['Another comparison is running.', '正在進行另一項比較，請稍後再試。'],
  ['Unknown optimization field.', '最佳化設定含有無法辨識的欄位。'],
  ['Select only unprotected non-target modifiers on this rare item.', '只能選擇這件稀有物品上未受保護、且不屬於目標的詞綴。'],
  ['Use ex or div for the budget and reserve.', '預算與預留金額請使用崇高石或神聖石計價。'],
  ['The reserve exceeds the budget.', '預留金額超過預算。'],
  ['Choose live or manual pricing.', '請選擇即時報價或手動輸入價格。'],
  ['Use offline inventory for SSF.', '自力更生模式請使用離線庫存。'],
  ['Choose a supported objective.', '請選擇支援的最佳化目標。'],
  ['Minimum chance must be between 0 and 1.', '最低成功率須介於 0 至 1 之間。'],
  ['Too many manual price or stock entries.', '手動價格或庫存筆數超過上限。'],
  ['An Exalted Orb defines the accounting unit.', '計價單位為崇高石，每顆的價格固定為 1。'],
  ['SSF uses owned stock only.', '自力更生模式只能使用已有的庫存。'],
  ['Missing price reference.', '缺少報價資料的識別碼。'],
  ['Manual prices cannot carry live market metadata.', '手動報價不可附帶即時市價的聯盟或報價識別碼。'],
  ['Unknown material. Use an exact catalogue or exchange name.', '找不到這項材料，請使用資料庫或交易所中的完整名稱。'],
  ['A Divine Orb rate is required for a div budget.', '以神聖石編列預算時，必須提供神聖石兌崇高石的匯率。'],
  ['Invalid Divine Orb rate.', '神聖石匯率無效。'],
  ['Two searches are running. Try again shortly.', '已有兩項搜尋正在執行，請稍後再試。'],
  ['Greater Exaltation is modelled as two consecutive same-side rolls in one click. No action is possible between them.', '試算假設「大幅提升之兆」會在一次操作中連續新增兩條前綴或兩條後綴，過程中無法插入其他操作。'],
  ['Selected removals are included.', '試算包含已選擇的詞綴移除操作。'],
  ['Rankings cover additive crafts.', '排名涵蓋新增詞綴的製作方式。'],
  ['Fee must be less than 100%.', '費率必須低於 100%。'],
  ['Compare up to 100 offers.', '一次最多可比較 100 筆報價。'],
  ['Compare up to 12 replacement bases.', '一次最多可比較 12 個替代基底。'],

  ['Missing exchange rate.', '缺少匯率。'],
  ['Invalid exchange rate.', '匯率無效。'],
  ['Duplicate key in exchange response.', '交易所回傳的資料含有重複欄位。'],
  ['Invalid poe.ninja data.', '行情網站回傳的資料無效。'],
  ['Invalid exchange label.', '交易所資料中的名稱無效。'],
  ['Missing poe.ninja league list.', '行情網站未提供聯盟清單。'],
  ['Invalid or repeated league ID.', '聯盟識別碼無效或重複。'],
  ['Unknown reference currency ID.', '無法辨識基準通貨的識別碼。'],
  ['Conflicting exchange item IDs.', '交易所提供的物品識別碼不一致。'],
  ['No active exchange prices.', '交易所目前沒有有效報價。'],
  ['No valid exchange rows.', '交易所沒有可用的報價資料。'],
  ['Oversized poe.ninja response.', '行情網站回傳的資料量超過上限。'],
  ['Non-JSON response from poe.ninja.', '行情網站回傳的資料格式不符。'],
  ['Market request time limit. Some categories are unavailable.', '查詢市價逾時，部分類別暫時無法使用。'],
  ['Unexpected exchange response format.', '交易所回傳的資料格式不符。'],
  ['Cannot reach poe.ninja.', '無法連線至行情網站。'],
  ['Paused remaining categories to respect the exchange service.', '為遵守交易所的查詢限制，已暫停查詢其餘類別。'],
  ['No prices returned by poe.ninja.', '行情網站未回傳任何價格。'],
  ['Select an active poe.ninja PoE 2 economy league.', '請選擇行情網站目前提供《流亡黯道 2》報價的聯盟。'],
  ['Exchange collection has expired. Refresh prices.', '這批交易所資料已過期，請更新價格。'],
  ['Currency overview is missing.', '缺少通貨行情總覽。'],
  ['Exchange response does not match request.', '交易所回傳的資料與查詢條件不符。'],
  ['Invalid currency overview or missing Exalted exchange rate.', '通貨行情總覽無效，或缺少崇高石匯率。'],
  ['Ambiguous Exalted Orb reference rate.', '無法確定崇高石的基準匯率。']
]);

const TW_SERVER_LABELS = new Map([
  ['Item level', '物品等級'], ['Floor', '最低詞綴等級'], ['Capacity adjustment', '詞綴上限調整值'],
  ['Quality', '品質'], ['Tablet upgrades', '碑牌升級次數'], ['Page', '頁碼'],
  ['Steps', '步驟數'], ['State limit', '狀態數上限'], ['Owned quantity', '庫存數量'],
  ['budget', '預算'], ['reserve', '預留金額'], ['minimum chance', '最低成功率'],
  ['fee', '費率'], ['failure proceeds', '失敗時可回收的淨額'], ['price', '報價'],
  ['Leagues', '聯盟清單'], ['Currency', '通貨'], ['Ritual', '祭祀'], ['Essences', '精髓'],
  ['Abyss', '深淵'], ['Breach', '裂痕'], ['Forgemarks', '鍛造印記'], ['Delirium', '譫妄'],
  ['Runes', '符文'], ['SoulCores', '靈魂核心'], ['Idols', '魔偶'], ['Expedition', '探險'],
  ['Verisium', '維里西姆']
]);

function translateMessage(s, term) {
  s = String(s ?? '').trim();
  if (TW_SERVER_MESSAGES.has(s)) return TW_SERVER_MESSAGES.get(s);
  const label = (name, fallback = '這項材料的單價') => {
    const translated = TW_SERVER_LABELS.get(name) || (term && term(name));
    return translated && !/[a-z]/i.test(translated) ? translated : fallback;
  };
  let m;
  if ((m = s.match(/^(.+) must be an integer between (-?\d+) and (-?\d+)\.$/)))
    return label(m[1], '此欄位') + '必須是介於 ' + m[2] + ' 至 ' + m[3] + ' 的整數。';
  if ((m = s.match(/^Enter a non-negative decimal for (.+)\.$/)))
    return label(m[1]) + '請輸入大於或等於零的數值。';
  if ((m = s.match(/^(.+) must be positive\.$/)))
    return label(m[1]) + '必須大於零。';
  if ((m = s.match(/^poe\.ninja temporarily unavailable\. Retry in (\d+) seconds\.$/)))
    return '行情網站暫時無法使用，請於 ' + m[1] + ' 秒後再試。';
  if ((m = s.match(/^poe\.ninja HTTP (\d+)\.$/)))
    return '行情網站回傳狀態碼 ' + m[1] + '。';
  if ((m = s.match(/^(\w+) unavailable\. (.+)$/)))
    return label(m[1], '此類別') + '暫時無法使用。' + translateMessage(m[2], term);
  if ((m = s.match(/^(\w+) has no usable rates\. Prices omitted\.$/)))
    return label(m[1], '此類別') + '沒有可用匯率，已略過報價。';
  if ((m = s.match(/^(\w+) omitted (\d+) invalid or inactive price rows\.$/)))
    return label(m[1], '此類別') + '已略過 ' + m[2] + ' 筆無效或已停用的報價。';
  if ((m = s.match(/^Skipped (\d+) duplicate exchange names\.$/)))
    return '已略過 ' + m[1] + ' 個重複的交易所物品名稱。';
  if (/line \d+ column \d+ \(char \d+\)$/.test(s))
    return '輸入的資料格式有誤，請確認欄位名稱與標點符號。';
  return '';
}
