// Traditional Chinese presentation of planner/rules.py and planner/alternatives.py.
const ruleTerms = new Map(Object.entries({
  "Add modifiers":"新增詞綴", "Upgrade":"升級", "Removal":"移除", "Replace":"替換", "Targeting":"指定詞綴範圍",
  "Convert":"轉換", "Locking":"鎖定", "Well of Souls":"靈魂之井", "Desecration":"褻瀆", "Finish":"收尾",
  "Sockets":"插槽", "Reroll":"重骰", "Preview":"預覽", "Irreversible":"不可逆操作", "Inspect":"檢查",
  "eligible":"可使用", "blocked":"無法使用", "review":"待確認", "unfunded":"預算不足", "unpriced":"缺少報價",
  "prefix":"前綴", "suffix":"後綴", "fractured":"破裂", "crafted":"工藝", "desecrated":"褻瀆",
  "mirrored":"已複製", "sanctified":"已聖化", "unidentified":"未鑑定", "marked":"已標記", "corrupted":"已汙染",
  "Ulaman":"烏拉曼", "Kurgal":"柯戈", "Amanamu":"阿姆那姆", "defences":"防禦",
  "Fire":"火焰", "Cold":"冰冷", "Lightning":"閃電", "Chaos":"混沌",
  "Essence upgrade":"精髓升級", "Liquid replacement":"用液態情感替換詞綴",
  "Ancient Liquid replacement":"用遠古液態情感替換詞綴", "Perfect Essence or Alloy":"完美精髓或合金",
  "Forgemark · Gold":"熔爐標記 · 金錠", "Forgemark · Hide":"熔爐標記 · 皮革",
  "Forgemark · Iron":"熔爐標記 · 鐵錠", "Forgemark · Raw Bloodstone":"熔爐標記 · 粗劣血石",
  "Sanguar Resin":"腥紅銅錠", "Sanguar Thread":"腥紅皮革", "Sanguar Oil":"腥紅銀錠",
  "Bloodmark":"鮮血標記", "Compare Well offers":"比較靈魂之井的選項",
  "Refined catalyst":"精製催化劑", "Catalyst quality":"催化劑品質", "Instil a passive":"灌注被動技能",
  "Runes, Idols and Soul Cores":"符文、魔偶與靈魂核心", "Runeforging recipe":"符文鍛造配方",
  "Check unique version":"確認傳奇物品版本", "Check gemcutting options":"檢查寶石切割選項", "Gem level":"寶石等級",
  "Check support compatibility":"檢查輔助寶石是否相容", "Verify special item rules":"確認特殊物品規則",
  "Cosmetic or placement object":"外觀或擺設", "Material requirements":"材料使用條件", "Encounter input":"遭遇戰材料",
  "Select an exact subtype":"請選擇確切子類型", "Inspect final item":"檢查成品", "Corrupted item":"已汙染物品",
  "Check pending marks":"檢查待處理的標記", "Check Atlas unlocks":"檢查輿圖解鎖狀態",
  "Review area modifiers":"檢查區域詞綴", "Relic shape":"聖物形狀",
  "Reveal the pending modifier":"揭露待選的褻瀆詞綴", "Reserve one reroll":"預留一次重骰機會",

  "No eligible removable modifier.":"沒有符合條件的可移除詞綴。",
  "This category or variant is disabled or unresolved. Check availability and the exact base.":"這個類別或變體已停用或尚待確認。請核對基底及目前能否取得。",
  "The base is from another item class.":"此基底屬於其他物品類別。",
  "Confirm the rarity.":"請確認稀有度。",
  "The selected catalogue item is unique. Its rarity cannot be overridden.":"選擇的是傳奇物品，無法變更其稀有度。",
  "Confirm the unresolved tooltip fields before planning a craft.":"請先核對物品說明中未辨識的欄位，再規劃製作步驟。",
  "Confirm the exact base and modifier profile before using a currency.":"使用通貨前，請核對確切基底與適用的詞綴表。",
  "Confirm item level from the advanced tooltip.":"請從進階物品說明確認物品等級。",
  "A normal item cannot be modelled with existing explicit modifiers.":"普通物品不能帶有外顯詞綴，請檢查輸入。",
  "This profile does not support rare affix crafting.":"這類物品不支援稀有物品的詞綴製作。",
  "Grasping Mail allows ring modifiers and catalysts. The ordinary armour pool is incomplete.":"貪婪鎧甲可出現戒指詞綴，也能使用催化劑。一般防具詞綴池未涵蓋所有可能性。",
  "No verified ordinary modifier table for this variant.":"此變體尚無已核實的一般詞綴表。",
  "Incomplete modifier data.":"詞綴資料不完整。",
  "Resolve the current Well of Souls offer before another craft.":"請先在靈魂之井選定詞綴，再進行下一步。",
  "A pending desecration reserves a slot. The offer does not establish a chosen family.":"待選的褻瀆詞綴會占用一個欄位。選定前，詞綴群組仍未確定。",
  "Which side holds the unrevealed modifier is unknown.":"尚未確定待揭露的詞綴占用前綴還是後綴。",
  "An explicit modifier has no verified side.":"有一條外顯詞綴尚未確認是前綴或後綴。",
  "A desecrated modifier cannot be fractured.":"褻瀆詞綴無法破裂。",
  "An explicit modifier has unverified family data.":"有一條外顯詞綴的群組尚待確認。",
  "Conflicting modifier families are already present. Check the imported lines.":"已有互相衝突的詞綴群組，請檢查匯入的詞綴。",
  "An ordinary modifier exceeds the supplied item level. Check its source.":"有一條一般詞綴的等級高於輸入的物品等級，請核對來源。",
  "Multiple crafted or desecrated lines require an individual exception.":"若有多條工藝詞綴或多條褻瀆詞綴，須逐一確認是否符合例外條件。",
  "Invalid affix capacity adjustment":"詞綴上限的調整值無效。",
  "Capacity includes the modifier-count changes on this base or jewel.":"詞綴上限已計入此基底或珠寶對詞綴數量的調整。",
  "Confirm Atlas passives for the rare tablet's total modifier limit.":"請確認影響稀有碑牌詞綴總數上限的輿圖天賦。",
  "Rare tablet crafting requires the Atlas unlock.":"製作稀有碑牌須先解鎖對應的輿圖天賦。",
  "Occupied slots exceed this capacity. Confirm all modifier-count changes.":"現有詞綴數超過上限。請核對所有影響詞綴數量的效果。",
  "This class supports magic modifiers only.":"此類物品只支援魔法稀有度的詞綴。",
  "Verify the Atlas passive that unlocks rare tablets.":"請確認是否已解鎖稀有碑牌的輿圖天賦。",
  "The selected minimum modifier level does not match this orb. Check its grade.":"設定的最低詞綴等級與此通貨不符，請核對通貨階級。",
  "Invalid catalyst sensitivity scenario":"催化劑權重的模擬設定無效。",
  "Catalyst sensitivity applies only to rare rings and amulets here. Showing baseline.":"催化劑權重模擬僅適用於稀有戒指與項鍊。目前顯示原始權重。",
  "The minimum modifier level exceeds this item level.":"最低詞綴等級高於物品等級。",
  "Occupied modifier family.":"已有同群組詞綴。",
  "Below the selected floor.":"低於設定的最低詞綴等級。",
  "Assumed family exception.":"假設適用詞綴群組的例外規則。",
  "Floor exception model. The highest legal level survives in each otherwise excluded family group. Verify the group definition.":"最低等級例外的模擬會為原本整組被排除的詞綴保留該組可出的最高等級。請核對群組定義。",
  "Community estimates conditional on the chosen side. Check side control. Weight 1 may be a placeholder.":"機率是社群在指定前綴或後綴的條件下所做的估算。請確認能否指定，權重 1 可能只是暫填值。",
  "No verified candidate fits the open slots at this item level.":"以目前物品等級，空欄位沒有已核實且符合條件的候選詞綴。",
  "Upgrade to magic with one random modifier.":"升級為魔法物品，並隨機新增一條詞綴。",
  "No open magic slot.":"魔法物品沒有空的詞綴欄位。",
  "Confirm a compatible unique. Failure can destroy the base.":"請確認此基底有對應的傳奇物品。失敗可能摧毀基底。",
  "Add one magic modifier. An occupied side can force the other side.":"為魔法物品新增一條詞綴。若前綴或後綴已滿，就只能新增另一種詞綴。",
  "All magic slots are occupied.":"魔法物品的詞綴欄位已滿。",
  "Keep existing lines and add one random modifier after upgrading to rare.":"升級為稀有物品，保留現有詞綴並隨機新增一條詞綴。",
  "No room after upgrading.":"升級後仍沒有空的詞綴欄位。",
  "The protected magic modifiers could be lost.":"可能失去指定保留的魔法物品詞綴。",
  "Check the existing fracture before a full reroll.":"重骰全部詞綴前，請先核對現有的破裂詞綴。",
  "Rare capacity is below four.":"升級為稀有物品後，詞綴上限仍少於四條。",
  "Creates a rare with four random modifiers. Do not rely on keeping magic lines.":"產生帶有四條隨機詞綴的稀有物品。無法保證保留原本的魔法物品詞綴。",
  "All explicit slots are occupied.":"外顯詞綴欄位已滿。",
  "Add a random modifier.":"隨機新增一條詞綴。",
  "Either side can roll.":"可能出現前綴或後綴。",
  "That side is full.":"指定的詞綴欄位已滿。",
  "No verified candidate on this side.":"指定欄位沒有已核實的候選詞綴。",
  "The opposite side is full. The Omen is redundant.":"另一種詞綴的欄位已滿，無須使用此預兆。",
  "Two free explicit slots required.":"需要兩個空的外顯詞綴欄位。",
  "Verify that two nonconflicting additions fit. One orb adds both. No decision between rolls. Second-roll catalyst bias remains unknown.":"請確認可新增兩條互不衝突的詞綴。一顆崇高石會一次新增兩條，中途無法選擇。催化劑是否影響第二條詞綴仍未確認。",
  "Apply matching catalyst quality first.":"請先使用對應的催化劑增加品質。",
  "Verify quality type and compatibility. Consumes catalyst quality for a bias of unknown strength.":"請確認品質類型及相容性。此操作會消耗催化劑品質，提高對應詞綴出現的機會，增幅未知。",
  "With Annulment.":"搭配無效石使用。",
  "With Chaos.":"搭配混沌石使用。",
  "Recompute the available families for the random replacement.":"移除後，請重新計算隨機替換時可出的詞綴群組。",
  "This only restricts the removal.":"只限制移除範圍。",
  "Replacement is random.":"替換後的詞綴隨機決定。",
  "Every removable line needs a verified modifier level.":"須先確認每一條可移除詞綴的詞綴等級。",
  "Lowest modifier level is tied.":"有多條詞綴同為最低等級。",
  "Crafted slot already used.":"工藝詞綴欄位已占用。",
  "Verify a compatible Essence, level, outcome and free side after upgrading to rare.":"請確認可用的精髓、等級、效果，以及升級為稀有物品後空出的前綴或後綴欄位。",
  "One crafted line is already present. Confirm a legal change before another.":"已有一條工藝詞綴。再次使用前，請確認能否合法替換。",
  "Check the specific colour, side and family. Potent Contempt also fractures the crafted line and changes the allowance on the opposite side.":"請核對珠寶顏色、前後綴與群組。增幅液態怨恨還會讓工藝詞綴破裂，並改變另一種詞綴的數量上限。",
  "Check the new modifier's family, side and range.":"請核對新詞綴的群組、前後綴與數值範圍。",
  "Applies to compatible replacement Essences or Alloys. Verify the new modifier fits after every possible removal.":"適用於可替換詞綴的相容精髓或合金。請逐一確認移除每個候選詞綴後，都能加上新詞綴。",
  "The item already has a fracture.":"物品已有破裂詞綴。",
  "An existing fracture prevents a new mark.":"已有破裂詞綴，無法新增標記。",
  "This item already has a Bloodforged modifier.":"此物品已有血鍛詞綴。",
  "No unprotected ordinary modifier to replace.":"沒有未指定保留且可替換的一般詞綴。",
  "Sacrifice only the chosen ordinary modifier. Place all marks before reforging. A random fractured result is permanent. Check grade and level first.":"只捨棄選中的一般詞綴。重鑄前先放妥所有標記。隨機產生的破裂詞綴無法更改，請先核對材料階級與物品等級。",
  "No unprotected ordinary modifier with a verified higher tier at this item level.":"依目前物品等級，未指定保留的一般詞綴中，沒有可確認能升階的詞綴。",
  "At item level 35 or lower, confirm the next tier at the bench. An upgrading mark raises the selected modifier by one tier.":"僅適用於物品等級 35 以下（含 35）的物品。升級熔爐標記會將選定詞綴提升一階，請先在重鑄台確認下一階。",
  "No Bloodforged suffixes in this profile. A mark may fail to resolve.":"此類基底沒有可用的血鍛後綴，施加鮮血標記後可能無法完成重鑄。",
  "No Bloodforged suffix is available at this item level.":"目前物品等級沒有可用的血鍛後綴。",
  "No unprotected ordinary suffix to replace.":"沒有未指定保留且可替換的一般後綴。",
  "Only one Bloodmark. Verify the vial and the suffix to sacrifice. Bloodforged outcomes use a separate pool with unknown odds.":"每件物品限一個鮮血標記。請先核對血瓶與要捨棄的後綴。血鍛詞綴使用獨立詞綴池，機率未知。",
  "No unprotected line to sacrifice.":"沒有可犧牲且未指定保留的詞綴。",
  "Confirm grade, item level and the chosen unprotected target. Place all intended marks before reforging. New fractured outcomes are random.":"請核對階級、物品等級，並確認選中的詞綴無須保留。重鑄前先放妥所有標記，新的破裂詞綴會隨機決定。",
  "Existing fracture.":"已有破裂詞綴。",
  "No expendable line.":"沒有可犧牲的詞綴。",
  "Check the low-level upgrading mark's target and cap at the bench.":"請在工作台確認低等級升級標記的目標與上限。",
  "No unprotected suffix.":"沒有未指定保留的後綴。",
  "Verify Bloodvial class, availability and chosen suffix. Resolution odds are unknown.":"請確認血瓶適用的類別、能否取得及選定的後綴。各結果的機率未知。",
  "Destination family already present.":"已有目標群組的詞綴。",
  "Compare the visible choices before confirming. No late Echoes activation or assumption that an earlier menu can be recovered.":"請比較畫面上的選項再確認。揭露後無法補開深淵迴響之兆，也不能假設可恢復先前的選項。",
  "Compare cost with and without one reroll. If using Echoes, activate it before the first reveal.":"請比較重骰一次與不重骰的成本。如要使用深淵迴響之兆，須在首次揭露前啟用。",
  "Already desecrated. A second desecration is unavailable.":"物品已有褻瀆詞綴，無法再次褻瀆。",
  "Special desecration rules apply. Check the actual item before risking a loss.":"適用特殊褻瀆規則。可能失去詞綴，請先核對實際物品。",
  "A full item's random removal could lose a protected line.":"詞綴已滿，隨機移除時可能失去指定保留的詞綴。",
  "A full item risks random removal. Check all losses and side restrictions.":"詞綴已滿，可能隨機移除一條詞綴。請核對所有可能的損失與前後綴限制。",
  "Maximum item level 64.":"物品等級最高為 64。",
  "Minimum modifier level 40.":"最低詞綴等級為 40。",
  "Add an unrevealed modifier. Budget Echoes before the first reveal.":"新增一條尚未揭露的詞綴。首次揭露前，請先評估深淵迴響之兆的預算。",
  "Chance of otherworldly modifiers.":"有機會出現異界詞綴。",
  "Optional reroll. Price both plans. Activate before the first reveal if using it.":"可選擇重骰一次。請比較兩種方案的價格，如要使用須在首次揭露前啟用。",
  "The other side is already full.":"另一種詞綴的欄位已滿。",
  "Increase quality up to the ordinary cap.":"提高品質，最多可達一般品質上限。",
  "Already at or above the ordinary quality cap.":"已達或超過一般品質上限。",
  "Confirm the unique variant's quality rules and current cap.":"請確認此傳奇物品變體的品質規則與目前上限。",
  "Match the modifier tags. Changing quality type replaces existing catalyst quality. Compare displaced stats and remaining consumption.":"請配對詞綴標籤。更換品質類型會取代現有的催化劑品質，請比較將失去的屬性與後續用量。",
  "Optional. Verify the Liquid Emotions recipe, existing allocation and current instil before changing it.":"此步驟可略過。變更前請確認液態情感配方、已配置的天賦與目前的灌注效果。",
  "Check current sockets, base maximum and augment binding.":"請確認現有插槽數、基底的插槽上限及增幅是否綁定。",
  "Check slot-specific effects, binding and replacement cost.":"請確認相應插槽的效果、綁定狀態與替換成本。",
  "Destroying the host loses your protected modifier.":"摧毀裝備會失去指定保留的詞綴。",
  "Destroys the equipment. Only eligible non-bound augments are returned.":"此操作會摧毀裝備，只返還符合條件且未綁定插槽的增幅。",
  "Match this exact base to a recipe. Compare its new identity, defences, Runic Ward and inputs.":"請查找此基底適用的配方，比較鍛造後的基底、防禦、符文保護與所需材料。",
  "A protected roll could change.":"指定保留的詞綴數值可能改變。",
  "Identify every roll that can change and compare the risk to high values.":"請確認所有可能改變的數值，並評估高數值降低的風險。",
  "With a Divine Orb, check the implicit ranges. Implicit values can improve or worsen.":"搭配神聖石使用。請確認固定詞綴的數值範圍，重骰可能使數值變好或變差。",
  "Protected values could fall.":"指定保留的數值可能降低。",
  "With a Divine Orb. Modifier magnitudes may fall and most later crafts become unavailable.":"搭配神聖石使用。詞綴數值可能降低，之後將無法進行大多數製作操作。",
  "The result could damage protected modifiers.":"結果可能損及指定保留的詞綴。",
  "Check the exact corruption outcomes and finish other planned crafts first.":"請先確認汙染可能造成的結果，並先完成其他預定的製作步驟。",
  "Preview one supported operation with the exact setup. A change invalidates foresight.":"依目前設定預覽一次支援的操作。設定變更會使預知結果失效。",
  "Match base, variant, fixed effects, modifier ranges, special restrictions and current availability. No ordinary affix roll.":"請核對基底、變體、固定效果、詞綴數值範圍、特殊限制及目前能否取得。無法隨機新增一般詞綴。",
  "The unique or a protected modifier could be replaced.":"傳奇物品本身或指定保留的詞綴可能被替換。",
  "Check corrupted Vaal eligibility. Other uniques risk replacement with a different corrupted unique of the class.":"請核對已汙染的瓦爾物品是否符合條件。其他傳奇物品可能被同類別的另一件已汙染傳奇物品取代。",
  "Match the uncut type, level or tier and desired skill. Verify the gemcutting menu before committing this input.":"請核對未切割寶石的種類、等級或階級及目標技能。使用前請先查看寶石切割選單。",
  "Match the skill and gem type. Check uncut inputs, level and requirements. Thaumaturgic Flux targets Kalguuran Skill Gems.":"請核對技能與寶石類別，並確認未切割寶石、等級及需求。奇術熔劑適用於卡爾葛技能寶石。",
  "Already at or above normal quality.":"已達或超過一般品質上限。",
  "Confirm this gem has a quality effect and can gain quality.":"請確認這顆寶石具有品質效果，且可增加品質。",
  "Review tags, restrictions and socket cost. Skill Gem socket recipes do not apply to the support itself.":"請檢查標籤、限制與插槽需求。技能寶石的插槽配方不適用於輔助寶石本身。",
  "Check the in-area object, existing modifiers and hazards before opening.":"開啟前請檢查區域內的物件、現有詞綴與潛在危險。",
  "Choose the zone and confirm local properties and encounter restrictions.":"請選擇區域，並確認該區屬性與遭遇戰限制。",
  "Compare trial modifiers against survival requirements. Verify currency eligibility independently from wearable gear.":"請評估試煉詞綴對生存的影響。可用通貨須另行確認，不能套用穿戴裝備的規則。",
  "Check Prospero's Blade and the special ascendancy pool. No ordinary jewel odds.":"請核對普洛斯彼羅之刃與特殊昇華詞綴池。一般珠寶的機率不適用。",
  "Reference only. No ordinary equipment crafting applies.":"僅供參考。一般裝備製作規則不適用。",
  "Check the host slot and exact class effect. A Soul Core may be destroyed by a Core Destabiliser. Check binding before replacing the augment.":"請確認裝備插槽與對應類別的效果。核心擾亂器可能摧毀靈魂核心，更換增幅前須先確認綁定狀態。",
  "Match grade, rarity, crafted slot and replacement side before consuming.":"消耗前請核對階級、稀有度、工藝欄位及要替換的是前綴還是後綴。",
  "Check the ordinary or refined target and matching tag. Replaces other catalyst quality.":"請核對一般或精製催化劑的適用目標及相符標籤。使用後會取代其他催化劑品質。",
  "Distinguish passive instilling, Waystone effects and jewel replacement. Check the Ancient variant for Time-Lost jewels.":"請區分被動技能灌注、換界石效果與珠寶詞綴替換。若是時迭珠寶，請確認適用的遠古版本。",
  "Check the matching trigger, interaction with other active Omens and league availability.":"請確認觸發條件、與其他已啟用預兆的互動，以及本聯盟能否取得。",
  "Verify the combined stack size and recipe before consuming any currency.":"消耗通貨前，請確認合併後的堆疊數量與配方。",
  "Check the exact host, kill requirement and risk to existing outcomes.":"請核對適用物品、擊殺需求及對現有效果的風險。",
  "Inspect the material text and select its target item to evaluate eligibility.":"請查看材料說明並選擇使用目標，以判斷是否符合條件。",
  "Confirm the map device or trial recipe, consumed quantities and applicable encounter. No ordinary affix advice.":"請確認地圖裝置或試煉配方、消耗數量及適用的遭遇戰。此處不提供一般詞綴建議。",
  "No verified crafting profile here. Keep the item for inspection and confirm its exact type.":"尚無已核實的製作規則。請先保留物品，確認確切類型。",
  "Identify first. Confirm all modifiers before planning.":"請先鑑定物品，確認所有詞綴後再規劃。",
  "Keep the current state. Ordinary changes are restricted.":"請維持目前狀態。一般改造操作受到限制。",
  "Check Skill Gem eligibility. Risk of destruction.":"請確認技能寶石是否符合條件。有摧毀風險。",
  "Destruction would lose a protected modifier.":"摧毀物品會失去指定保留的詞綴。",
  "For eligible corrupted targets only. Unpredictable change or destruction.":"僅適用於符合條件的已汙染物品。可能發生不可預測的變化，或摧毀物品。",
  "Confirm the exact Vaal unique case. Risk of replacing the item or its modifiers.":"請確認適用的瓦爾傳奇物品條件。物品本身或詞綴可能被替換。",
  "No verified follow-up for this profile.":"此類物品尚無已核實的後續操作。",
  "Review selected lines before reforging. A fracture prevents new marks. No assumed bench odds.":"重鑄前請核對選定的詞綴。已有破裂詞綴便無法新增標記。此處未假設工作台的結果機率。",
  "Each relevant passive enables upgrading to rare and adds one to the tablet's maximum modifier count.":"每個相關輿圖天賦都能讓碑牌升級為稀有物品，並使其詞綴上限增加一條。",
  "Check the tier band, reward goal and forbidden map modifiers. Compare the specific Waystone Chaos Omens.":"請確認階級範圍、獎勵目標與須避開的地圖詞綴，再比較適用於換界石的混沌預兆。",
  "Confirm the precise shape and available altar space.":"請核對實際形狀與祭壇剩餘空間。",
  "The modifier floor must be a nonnegative integer up to 100.":"最低詞綴等級須為 0 到 100 的整數。",

  "The bone is already spent. Inspect the actual offers at the Well of Souls. A specific target or tier may be absent.":"骨頭已消耗。請到靈魂之井查看實際選項，未必會出現指定的詞綴或階級。",
  "Activate Echoes before the first reveal. Reroll only if the first menu is expendable. Menu probabilities are unknown.":"首次揭露前請啟用深淵迴響之兆。只有在第一批選項都能放棄時才重骰。各選項的出現機率未知。",
  "The opposite side is full.":"另一種詞綴的欄位已滿。",
  "Activate Echoes before the first reveal for one optional reroll.":"首次揭露前請啟用深淵迴響之兆，即可選擇重骰一次。",
  "Inspect the Well offers. The target may be absent and menu odds are unknown.":"請查看靈魂之井的選項。目標詞綴未必會出現，各選項的機率未知。",
  "Recheck the resulting item before rolling. The next roll costs extra.":"再次新增詞綴前請重新檢查物品，下一次操作須另計費用。",
  "Confirm crafted substitutes are acceptable before spending.":"消耗材料前，請確認能接受以工藝詞綴代替目標詞綴。"
}))

// Keep exact rule labels separate from catalogue terms. A generated reason
// may concatenate independent messages (e.g. removal, then a level floor).
function translateRule(s, term = () => '') {
  const label = String(s || '').trim()
  if (!label) return ''
  const known = value => ruleTerms.get(value) || term(value) || ''
  const list = value => value.split(', ').map(x => known(x) || '未收錄名稱的詞綴').join('、')
  const text = value => {
    if (ruleTerms.has(value)) return ruleTerms.get(value)
    let m
    if ((m = value.match(/^Ordinary actions paused\. Check the item's (.+) state\.$/)))
      return '已暫停一般操作。請確認物品狀態（' + list(m[1]) + '）。'
    if ((m = value.match(/^Identify the (fractured|crafted|desecrated) line before computing removals\.$/)))
      return '請先指出' + known(m[1]) + '詞綴，再計算可移除的詞綴。'
    if ((m = value.match(/^Hypothesis only\. (\w+) weight ×([\d.]+) for one Exalt\. Check actual quality and Omen consumption before spending\.$/)))
      return '僅為模擬假設。使用一顆崇高石時，' + known(m[1]) + '詞綴的權重乘以 ' + m[2] + '。請先核對實際品質與預兆消耗量。'
    if ((m = value.match(/^No open (prefix|suffix)\.$/))) return '沒有空的' + known(m[1]) + '欄位。'
    if ((m = value.match(/^Requires item level (\d+)(?: or higher)?\.$/))) return '物品等級須達 ' + m[1] + '。'
    if ((m = value.match(/^Missing or zero (prefix|suffix) weights\. Candidate list only\.$/)))
      return known(m[1]) + '權重缺漏或為零，僅列出候選詞綴。'
    if ((m = value.match(/^All (prefix|suffix) weights are one\. Relative odds are unverified\.$/)))
      return '所有' + known(m[1]) + '的權重皆為 1。相對機率尚未核實。'
    if ((m = value.match(/^Minimum modifier level (\d+), subject to the type exception\.$/)))
      return '最低詞綴等級為 ' + m[1] + '，部分詞綴類型適用例外規則。'
    if ((m = value.match(/^Only a (prefix|suffix) slot is open\.$/))) return '只有' + known(m[1]) + '還有空位。'
    if ((m = value.match(/^With an Exalted Orb this restricts the addition to a (prefix|suffix)\.$/)))
      return '搭配崇高石使用時，只會新增' + known(m[1]) + '。'
    if ((m = value.match(/^Protected modifier at risk\. Candidates include (.*)\.$/)))
      return '可能失去指定保留的詞綴。可能移除的詞綴包括' + list(m[1]) + '。'
    if ((m = value.match(/^(Sole removal candidate|Possible removals) — (.+?)\.(?: (.+))?$/))) {
      const suffix = m[3] ? text(m[3]) : ''
      if (m[3] && !suffix) return ''
      return (m[1] === 'Sole removal candidate' ? '唯一可移除的詞綴是' : '可能移除的詞綴有') + list(m[2]) + '。' + suffix
    }
    if ((m = value.match(/^Lowest modifier level (\d+)\.$/))) return '最低詞綴等級為 ' + m[1] + '。'
    if ((m = value.match(/^Needs four fracturable lines\. At most (\d+) available\.$/)))
      return '需要四條可破裂的詞綴，目前最多有 ' + m[1] + ' 條。'
    if ((m = value.match(/^Check all (\d+) potential targets\. A random permanent lock prevents later marks\.$/)))
      return '請核對全部 ' + m[1] + ' 條候選詞綴。隨機永久鎖定一條後，將無法再新增標記。'
    if ((m = value.match(/^Confirm equivalent (Fire|Cold|Lightning|Chaos) resistance, numerical range and all eligible lines, including hybrids\.$/)))
      return '請核對等值的' + known(m[1]) + '抗性、數值範圍，以及所有符合條件的詞綴（含複合詞綴）。'
    if ((m = value.match(/^With the matching bone\. Reserve a (prefix|suffix) slot\.$/)))
      return '搭配對應的骨頭使用，預留一個' + known(m[1]) + '欄位。'
    if ((m = value.match(/^No verified surviving (Ulaman|Amanamu|Kurgal) candidate\. Avoid wasting the Omen\.$/)))
      return '已無符合條件且經核實的' + known(m[1]) + '詞綴。請勿浪費預兆。'
    if ((m = value.match(/^(\d+) matching (Ulaman|Amanamu|Kurgal) rows across open sides before bone-grade restrictions\. Check the chosen side and grade\. Candidate counts do not establish offer odds\.$/)))
      return '尚未套用骨頭的階級限制時，空欄位共有 ' + m[1] + ' 條相符的' + known(m[2]) + '詞綴。請核對所選的前後綴及階級。無法從候選數量推算出現機率。'
    if ((m = value.match(/^Verify a compatible Skill Gem with (\d+) support sockets before setting (\d+)\.$/)))
      return '增加至 ' + m[2] + ' 個插槽前，請確認技能寶石可使用此通貨，且已有 ' + m[1] + ' 個輔助插槽。'

    // Special alternatives share the same localized material and affix index.
    if ((m = value.match(/^Reopen a (prefix|suffix)$/))) return '騰出一個' + known(m[1]) + '欄位'
    if ((m = value.match(/^([^.]+) · (prefix|suffix)( \+ Echoes)?$/)))
      return known(m[1]) + ' · ' + known(m[2]) + (m[3] ? ' ＋ 深淵迴響之兆' : '')
    if ((m = value.match(/^Activate ([^.]+?) (first|before the bone)\.$/)))
      return (m[2] === 'first' ? '請先啟用' : '使用骨頭前請先啟用') + known(m[1]) + '。'
    if ((m = value.match(/^Only ([^.]+?) is removable (?:under|with) this setup\. (?:Confirm|Check that) it is expendable\.$/)))
      return '依此設定，只能移除「' + list(m[1]) + '」。請確認可以放棄這條詞綴。'
    if ((m = value.match(/^Upgrade Magic to Rare with ([^.]+)\.$/)))
      return '使用' + known(m[1]) + '，將魔法物品升級為稀有物品。'
    if ((m = value.match(/^The crafted line grants ((?:(?!\. ).)+?)\.$/)))
      return '工藝詞綴的效果為「' + (known(m[1]) || '尚未收錄繁體中文效果') + '」。'
    if ((m = value.match(/^The sole resistance line \+\(([\d—]+)\)% to (\w+) Resistance maps to \+\(([\d—]+)\)% to (\w+) Resistance\. Confirm the source is expendable and the displayed conversion is legal\. Exact values within that range remain unknown\.$/)))
      return '唯一的抗性詞綴會由 +' + m[1] + '% ' + known(m[2]) + '抗性轉為 +' + m[3] + '% ' + known(m[4]) + '抗性。請確認能放棄原詞綴，且可依畫面所示轉換。實際數值仍未知。'
    if ((m = value.match(/^Price for one (.+?) application\. Confirm matching quality\. Activate the listed Omen\(s\) before one standard Exalted Orb\. This consumes the quality\. Bias strength is unknown and other matching modifiers can roll\.$/)))
      return '報價包含一次' + known(m[1]) + '用量。請確認品質類型相符，先啟用列出的預兆，再使用一顆普通崇高石。此操作會消耗品質。權重增幅未知，仍可能出現其他相符的詞綴。'

    // Try complete sentences before joining them so "With Chaos." can be
    // combined with a dynamic candidate list and a second warning.
    for (let at = value.indexOf('. '); at >= 0; at = value.indexOf('. ', at + 2)) {
      const head = value.slice(0, at + 1)
      const first = ruleTerms.get(head) || (/^(?:Lowest modifier level|Activate |Upgrade Magic|Only a |Only .+ is removable |The crafted line grants )/.test(head) && textSingle(head))
      if (!first) continue
      const rest = text(value.slice(at + 2))
      if (rest) return first + rest
    }
    // Real item names are localized by the catalogue, including orb grades.
    if (/^(?:(?:Greater |Perfect )?Orb of |Omen of |.*(?: Orb| Catalyst| Essence| Flux| Collarbone| Rib| Cranium| Vertebrae| Jawbone)$|.*Essence of |.* Alloy$|Crimson |Armourer's Scrap$|Blacksmith's Whetstone$|Arcanist's Etcher$|Glassblower's Bauble$|Ancient Infuser$|Hinekora's Lock$|Gemcutter's Prism$|Scroll of Wisdom$|Crystallised Corruption$)/.test(value))
      return term(value)
    return ''
  }
  const textSingle = value => value.includes('. ') && !value.endsWith(' it is expendable.') ? '' : text(value)
  const result = text(label)
  return result && !/[a-zA-Z]/.test(result) ? result : ''
}
