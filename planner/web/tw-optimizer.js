"use strict";

// Route text is assembled from the solver's English templates. Keep actual
// material names, affixes and effects in the shared Taiwanese catalogue.
const optimizationTW = new Map(Object.entries({
  "Current item":"目前物品",
  "Stop":"停止製作",
  "Stop — goals met":"已達成所有目標，停止製作",
  "Stop and keep the result":"停止製作，保留目前結果",
  "Continue on selected misses":"部分結果即使未命中目標，仍可繼續製作。",
  "Stop on a first miss":"首次未命中目標就停止製作。",
  "Two additions in one click. Both resolve before you can stop.":"一次操作附加兩個詞綴，中途無法停止。",
  "The pair completes all remaining targets":"這兩個詞綴能達成所有剩餘目標",
  "Neither addition meets a remaining target":"兩個新詞綴都未命中剩餘目標",
  "Use the crafted slot to block a family before rolling the targets.":"先利用工藝詞綴排除同一群組的詞綴，再嘗試取得目標詞綴。",
  "Remove only the selected modifier, then roll the open slot.":"只移除選取的詞綴，再嘗試在空位附加目標詞綴。",
  "Replace only the selected modifier with a matching crafted effect.":"只移除選取的詞綴，並附加符合目標的工藝詞綴。",
  "The removal is targeted. The replacement is random.":"移除指定詞綴，隨機附加一個新詞綴。",
  "Perfect Essence":"完美精髓",
  "A grade uses the shared highest-legal-level family exception model.":"部分通貨有詞綴等級下限。計算時套用例外規則，保留各群組中符合物品等級的最高階詞綴。",
  "No funded qualifying route found within this model and search horizon.":"在目前模型與搜尋步數內，找不到符合條件且預算足夠的路線。",
  "Longer continuations are omitted from the display. Recalculate after each roll.":"畫面省略部分較長的後續步驟。每次操作後請重新計算。",
  "Hypothesis enabled. Unrestricted rolls use a 50/50 side split when both sides are open.":"已啟用機率假設。當前綴與後綴都有空位且未指定類型時，假設兩者機率各為 50%。",
  "Owned stock is used first. Spend counts new purchases. Value includes owned materials where priced.":"優先使用庫存。支出僅計入新購材料，耗材總值則包含有報價的庫存材料。",
  "No success floor specified. Lowest expected spending can favor a very small chance. Review the alternatives.":"未設定最低成功率。以最低預期支出排序時，可能優先推薦成功率很低的路線，請一併比較其他方案。",
  "Greater Exaltation is modelled as two consecutive same-side rolls in one click. No action is possible between them.":"計算時假設大幅提升之兆會在一次操作中連續附加兩個前綴或兩個後綴，中途無法進行其他操作。",
  "Double Exalt continuations assume two consecutive same-side additions in one click.":"使用大幅提升之兆的後續步驟，假設一次會連續附加兩個前綴或兩個後綴。",
  "Essence continuation search reached a state or policy limit. Some paths were omitted.":"精髓製作的後續搜尋已達狀態數或策略數上限，部分路線未納入計算。",
  "Essence upgrades preserve current lines and consume the crafted slot. Only identical text, side and families qualify as a substitute. Actual values within the range can vary.":"使用精髓升級會保留現有詞綴並占用工藝詞綴欄位。只有效果說明、前後綴類型與詞綴群組完全相同時，才視為可替代的詞綴。實際數值仍會在範圍內變動。",
  "No funded qualifying Essence opener found. Check exact class effects, available quotes or stock, and the remaining goal requirements.":"找不到符合條件且預算足夠的精髓起手方案。請確認精髓對此物品類別的效果、報價或庫存，以及剩餘目標的條件。",
  "Destructive search reached a state or policy limit. Some paths were omitted.":"移除詞綴的路線搜尋已達狀態數或策略數上限，部分路線未納入計算。",
  "Removal routes permanently lose one selected modifier. Check the resulting item before continuing.":"選擇移除路線會永久失去一條指定詞綴，請先核對結果再繼續。",
  "No supported ordinary modification for this item.":"此物品不支援一般詞綴製作。",
  "Clear the hypothetical catalyst bias before optimizing.":"請先取消催化劑權重假設，再進行最佳化。",
  "No open slot is reachable by ordinary additions.":"以一般方式附加詞綴時，沒有可用的欄位。",
  "No searched route met the requested success floor.":"搜尋到的路線都未達最低成功率。",
  "Both sides are open. Unrestricted side probabilities are unverified.":"前綴與後綴都有空位，尚未確認未指定類型時兩者的實際機率。",
  "Check required levels, blocked families, open slots and step limit.":"請確認所需等級、已排除的詞綴群組、可用欄位及步數上限。",
  "Eligible modifier weights are unavailable or unverified.":"符合條件的詞綴權重缺少資料或尚未經過驗證。",
  "No supported destructive route for this item state.":"目前的物品狀態不支援移除詞綴的製作路線。",
  "Confirm the expendable modifiers on this exact item.":"請重新確認這件物品上允許移除的詞綴。",
  "All requested modifiers are already present.":"此物品已具備所有目標詞綴。",
  "Keepers, fractured modifiers and current goals cannot be removed.":"指定保留、破裂或已符合目標的詞綴均不可移除。",
  "Check modifier capacity before removing this line.":"移除此詞綴前，請先確認可用的詞綴欄位數量。",
  "The selected modifier is not the sole legal removal.":"還有其他詞綴可能被移除，無法保證只移除選取的詞綴。",
  "Annulment needs a funded follow-up click.":"使用無效石後，還須保留足夠的步數與預算進行後續操作。",
  "Whittling requires the selected modifier to be the unique lowest level.":"使用削切之兆時，選取的詞綴必須是唯一等級最低的詞綴。",
  "Crafted slot already used.":"工藝詞綴欄位已占用。",
  "A remaining goal needs another click.":"仍有目標需要再操作一次才能達成。",
  "No funded continuation meets all remaining goals.":"在剩餘預算內，找不到能達成所有剩餘目標的後續路線。",
  "No verified candidate fits the open slots at this item level.":"此物品等級下，沒有已確認可附加至空位的詞綴。",
  "All magic slots are occupied.":"魔法物品的詞綴欄位已滿。",
  "No room after upgrading.":"升級後仍無可用欄位。",
  "No open magic slot.":"沒有可用的魔法物品詞綴欄位。",
  "All explicit slots are occupied.":"所有外顯詞綴欄位皆已占用。",
  "This class supports magic modifiers only.":"此物品類別只支援魔法物品的詞綴。",
  "Verify the Atlas passive that unlocks rare tablets.":"請確認已配置解鎖稀有碑牌的輿圖天賦。",
  "No eligible removable modifier.":"沒有符合移除條件的詞綴。",
  "Select expendable modifier IDs from the current item.":"請從目前物品中選取允許移除的詞綴。",
  "Select only unprotected non-target modifiers on this rare item.":"只能選取這件稀有物品上未受保護且不屬於目標的詞綴。",
  "Check the success threshold and reserve.":"請確認最低成功率與預留金額。",
  "Invalid optimization settings.":"最佳化設定有誤。",
  "Use 1 to 6 additions and a state limit from 1 to 10000.":"請設定 1 至 6 次附加操作，搜尋狀態數上限為 1 至 10,000。",
  "Select between one and six modifier goals.":"請選擇 1 至 6 個詞綴目標。",
  "Each goal needs between 1 and 128 ordinary rows.":"每個目標須包含 1 至 128 個一般詞綴選項。",
  "Choose ordinary modifiers from this exact item profile.":"請從這件物品適用的詞綴池中選擇一般詞綴。",
  "Prices and inventory must be objects.":"價格與庫存資料格式有誤。",
  "Inventory amounts must be nonnegative whole numbers.":"庫存數量須為零或正整數。",
  "Choose one to six required modifiers.":"請選擇 1 至 6 個必要詞綴。",
  "Each target needs 1–128 accepted tiers.":"每項目標須包含 1 至 128 個可接受的階級。",
  "A target is outside the ordinary pool.":"部分目標不在一般詞綴池中。",
  "Duplicate target or tier.":"目標或階級重複。",
  "Use ex or div for the budget and reserve.":"預算與預留金額請使用崇高石或神聖石為單位。",
  "The reserve exceeds the budget.":"預留金額超過總預算。",
  "Choose live or manual pricing.":"請選擇即時報價或手動輸入價格。",
  "Use offline inventory for SSF.":"自力模式請使用離線庫存。",
  "Choose a supported objective.":"請選擇支援的最佳化目標。",
  "Minimum chance must be between 0 and 1.":"最低成功率須介於 0 與 1 之間。",
  "Too many manual price or stock entries.":"手動輸入的價格或庫存筆數過多。",
  "An Exalted Orb defines the accounting unit.":"計價基準為 1 顆崇高石。",
  "SSF uses owned stock only.":"自力模式僅能使用現有庫存。",
  "Unknown material. Use an exact catalogue or exchange name.":"找不到此材料，請使用與圖鑑或交易所完全相同的名稱。",
  "A Divine Orb rate is required for a div budget.":"以神聖石設定預算時，須提供神聖石匯率。",
  "Invalid Divine Orb rate.":"神聖石匯率無效。",
  "Two searches are running. Try again shortly.":"已有兩項搜尋正在進行，請稍後再試。",
  "Another comparison is running.":"已有其他比較正在進行。",
  "Unknown optimization field.":"最佳化要求含有不支援的欄位。",
  "Prices belong to a different league.":"報價來自其他聯盟。",
  "Prices expired. Refresh the market.":"報價已過期，請重新整理市價。",
  "The market changed. Refresh prices and review the new rates.":"市價已有變動，請更新報價並確認最新匯率。",
  "Select a league.":"請選擇聯盟。",
  "Supply one league ID.":"請提供一個聯盟識別碼。",
  "Missing price reference.":"缺少報價識別碼。",
  "Manual prices cannot carry live market metadata.":"手動報價不能包含即時市價的附加資料。"
}));

function translateOptimization(s, term) {
  if (optimizationTW.has(s)) return optimizationTW.get(s);
  const material = name => name.split(" and ").map(k => term(k)).join("與");
  const numbers = text => text.replace(/\s*(?:\+|,)\s*/g, "、");
  let m;
  if ((m = /^Activate (.+), then use (.+)$/.exec(s))) return "先啟用" + material(m[1]) + "，再使用" + term(m[2]);
  if ((m = /^Use (.+) to upgrade to Rare$/.exec(s))) return "使用" + term(m[1]) + "升級為稀有物品";
  if ((m = /^Use ((?:Greater |Perfect )?(?:Orb of .+|Regal Orb|Exalted Orb|Chaos Orb|Essence of .+|Mystic Alloy))$/.exec(s)))
    return "使用" + term(m[1]);
  if ((m = /^(.+ Orb|(?:Greater |Perfect )?Orb of .+) alone$/.exec(s))) return "單獨使用" + term(m[1]);
  if ((m = /^Missing quote for (.+)\.$/.exec(s))) return "缺少" + material(m[1]) + "的報價。";
  if ((m = /^Missing owned (.+)\. Purchases disabled\.$/.exec(s))) return "庫存缺少" + term(m[1]) + "，目前不允許購買。";
  if ((m = /^A bill of ([\d.]+) ex exceeds a branch balance\.$/.exec(s))) return "需支出 " + m[1] + " 顆崇高石，超過此分支的剩餘預算。";
  if ((m = /^Requires item level (\d+) or higher\.$/.exec(s))) return "物品等級須達 " + m[1] + " 級以上。";
  if ((m = /^Goal (\d+) has no legal row\. Check levels, existing families and open slots\.$/.exec(s)))
    return "目標 " + m[1] + " 沒有可取得的詞綴。請確認等級、現有詞綴群組和可用欄位。";
  if ((m = /^Goals (\d+) and (\d+) require mutually exclusive families\.$/.exec(s)))
    return "目標 " + m[1] + " 與目標 " + m[2] + " 所需的詞綴群組互斥。";
  if ((m = /^Bounded search reached the (.+)\. Unsearched branches stop\. No global optimum is claimed\.$/.exec(s))) {
    const limits = m[1].split(", ").map(v => v === "cost frontier" ? "成本方案數" : "狀態數或分支展開次數");
    return "搜尋已達" + limits.join("及") + "上限。未搜尋的分支視為停止製作，無法保證目前結果為最佳解。";
  }
  if ((m = /^(Ordinary single additions only|Rankings cover additive crafts|Selected removals are included)\.((?: Existing modifiers are preserved\.)? Odds use community weights and target whole rows\.)?$/.exec(s))) {
    const removal = m[1] === "Selected removals are included";
    const label = removal ? "排名包含已授權移除詞綴的路線。" : m[1] === "Rankings cover additive crafts"
      ? "排名僅比較附加詞綴的路線。" : "只計算單次附加一個一般詞綴的操作。";
    return label + (m[2] ? (removal ? "其餘現有詞綴均會保留。" : "保留所有現有詞綴。")
      + "機率依社群提供的權重估算，僅判斷是否取得指定階級的詞綴，不另計階級內的實際數值。" : "");
  }
  if ((m = /^Accept an exact crafted substitute for goal ([\d, ]+)\.$/.exec(s)))
    return "目標 " + numbers(m[1]) + " 可接受效果完全相同的工藝詞綴。";
  if ((m = /^The pair only meets target ([\d, ]+)$/.exec(s))) return "兩個新詞綴僅達成目標 " + numbers(m[1]);
  if ((m = /^Goal ([\d+ ]+) \((\d+) matching rows\)$/.exec(s))) return "目標 " + numbers(m[1]) + "（共 " + m[2] + " 個符合的詞綴選項）";
  if ((m = /^Other results \((\d+) modifier rows\)$/.exec(s))) return "其他結果（共 " + m[1] + " 個詞綴選項）";
  if ((m = /^Removed · (.+)$/.exec(s))) return "已移除「" + term(m[1]) + "」";
  if ((m = /^Crafted (prefix|suffix) · (.+)$/.exec(s))) return "工藝" + (m[1] === "prefix" ? "前綴" : "後綴") + " · " + term(m[2]);
  // A single draw is described as "affix · effect". Grouped draws use
  // "family, family · affix / affix" or "family · N eligible rows".
  if ((m = /^(.+?) · (.+)$/.exec(s))) {
    const count = /^(\d+) eligible rows$/.exec(m[2]);
    if (count || m[2].includes(" / ")) {
      const groups = m[1].split(", ").map(f => term(f.replace(/ (?=[A-Z])/g, "")));
      const detail = count ? count[1] + " 個符合條件的詞綴選項" : m[2].split(" / ").map(k => term(k)).join("／");
      return groups.join("、") + " · " + detail;
    }
    const name = term(m[1]), effect = term(m[2]);
    return name && effect && name !== m[1] && effect !== m[2] ? name + " · " + effect : "";
  }
  if ((m = /^Enter a non-negative decimal for (.+)\.$/.exec(s))) {
    const label = new Map([["budget","總預算"],["reserve","預留金額"],["minimum chance","最低成功率"]]);
    return (label.get(m[1]) || term(m[1])) + "請輸入零或正數。";
  }
  if ((m = /^(.+) must be positive\.$/.exec(s))) return term(m[1]) + "須為正數。";
  if ((m = /^Invalid quote for (.+)$/.exec(s))) return term(m[1]) + "的報價無效。";
  return "";
}
