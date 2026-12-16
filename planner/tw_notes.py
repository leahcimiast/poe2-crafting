"""Display-only Traditional Chinese notes for untranslated catalogue effects.

Match whole source fields so changed numbers or new codes never silently
inherit an old interpretation. Never use this commentary to parse a tooltip
or to determine eligibility, weight, magnitude, or active game mechanics.

Terminology checked against https://poe2db.tw/tw/ pages Mages_Legacy,
Savage_Hit, Guard, Parry, Onslaught, Keystone, Flesh_Crucible and
Pale_Sovereigns_Demand. The pinned English catalogue supplies the numbers.
"""

# These describe identifiers, not verified mechanics. The trailing [1] is
# not a magnitude, and the code's numeric suffix is not a verified tier.
_CONSTRUCT = {
    "stunresilience1": "暈眩抗性",
    "immunetoslow1": "免疫減速",
    "modreducedcritmulti1": "降低暴擊傷害加成",
    "chaosresistance1": "混沌抗性",
    "extraarmour1": "額外護甲",
    "extraevasion1": "額外閃避",
    "extraenergyshield1": "額外能量護盾",
    "fireresistance1": "火焰抗性",
    "coldresistance1": "冰冷抗性",
    "lightningresistance1": "閃電抗性",
    "liferegenerationratepercentage1": "按比例回復生命",
    "increasedspeed1": "提高速度",
    "criticalstrikechance1": "暴擊率",
    "stundamageincrease1": "提高與暈眩相關的傷害",
    "armourpenetration1": "護甲穿透",
    "increasedaccuracy1": "提高命中值",
    "additionalprojectiles1": "額外投射物",
    "areaofeffect1": "範圍效果",
    "burninggroundondeath1": "死亡時產生燃燒地面",
    "chilledgroundondeath1": "死亡時產生冰緩地面",
    "shockedgroundondeath1": "死亡時產生感電地面",
    "burninggroundtrail1": "沿途留下燃燒地面",
    "chilledgroundtrail1": "沿途留下冰緩地面",
    "shockedgroundtrail1": "沿途留下感電地面",
    "alwayspoison1": "必定造成中毒",
    "alwaysbleed1": "必定造成流血",
    "ignitechanceincrease1": "提高點燃機率",
    "freezedamageincrease1": "提高與冰凍相關的傷害",
    "shockchanceincrease1": "提高感電機率",
    "damagegainedasfire1": "獲得額外火焰傷害",
    "damagegainedascold1": "獲得額外冰冷傷害",
    "damagegainedaslightning1": "獲得額外閃電傷害",
    "damagegainedaschaos1": "獲得額外混沌傷害",
    "flamebeacons1": "火焰信標",
    "frostbeacons1": "冰霜信標",
    "lightningbeacons1": "閃電信標",
    "strongerminions1": "強化召喚物",
    "physicaldamageaura1": "物理傷害光環",
    "increasedspeedaura1": "提高速度的光環",
    "energyshieldaura1": "能量護盾光環",
    "resistanceaura1": "抗性光環",
    "temporalaura1": "時間光環",
    "hinderaura1": "緩速光環",
    "preventrecoveryaura1": "阻止回復的光環",
    "immuneaura1": "免疫光環（代碼一）",
    "immuneaura2": "免疫光環（代碼二）",
    "manasiphonaura1": "魔力虹吸光環（代碼一）",
    "manasiphonaura2": "魔力虹吸光環（代碼二）",
    "healingnova1": "治療新星",
    "flaskremovalaura1": "移除藥劑相關效果的光環",
    "revivesminions1": "復活召喚物",
    "minionstakelifeinstead1": "由召喚物代為承擔生命損失",
    "shroudwalker1": "迷霧行者（代碼一）",
    "shroudwalker2": "迷霧行者（代碼二）",
    "periodicenrage1": "週期性狂怒（代碼一）",
    "periodicenrage2": "週期性狂怒（代碼二）",
    "corpseexploder1": "引爆屍體",
    "lightningmirage1": "閃電幻影（代碼一）",
    "lightningmirage2": "閃電幻影（代碼二）",
    "magmabarrier1": "熔岩屏障",
    "flamewaller1": "火牆",
    "lightningstorms1": "閃電風暴",
    "volatileplants1": "爆裂植物（代碼一）",
    "volatileplants2": "爆裂植物（代碼二）",
    "volatilerocks1": "爆裂岩石（代碼一）",
    "volatilerocks2": "爆裂岩石（代碼二）",
    "proximaltangibility1": "近距離實體化",
}

_ROWS = {
    "Legacy of Mage's Legacy":
        "【規劃器註解】此欄代表一種魔遺，未指明是哪一種，無法確認實際加成。",
    "Gain Guard equal to 10% of maximum Life for 4 seconds on taking Savage Hit":
        "【規劃器翻譯】受到殘暴打擊時，獲得等同於最大生命 10% 的守護，持續 4 秒。",
    "companions gain onslaught when you parry [1]":
        "【資料代碼釋義】你招架時，盟友獲得猛攻。持續時間未確認。",
    "map map item drop chance +% final from map [20] map pack size +% final from map [22]":
        "【資料代碼釋義】地圖物品掉落機率 +20%，怪物群規模 +22%。適用物品與計算方式未確認。",
    "map map item drop chance +% final from map [25] map number of rare packs +% [50]":
        "【資料代碼釋義】地圖物品掉落機率 +25%，稀有怪物群數量 +50%。適用物品與計算方式未確認。",
    "vase monster add mod armour [1]":
        "【資料代碼釋義】與甕中怪物的護甲詞綴有關，實際效果未確認。",
    **{f"strongbox construct has monster{key} [1]":
       f"【資料代碼釋義】保險箱構裝體的「{label}」詞綴。實際效果未確認。"
       for key, label in _CONSTRUCT.items()},
}

_RADIUS = "【資料代碼釋義】珠寶效果的基礎半徑記為 1000，單位未確認。"
_DETAILS = {
    "local jewel effect base radius [1000]": _RADIUS,
    "local jewel effect base radius [1000] · [2 Random Jewel Modifiers]":
        _RADIUS + "另有 2 個隨機珠寶詞綴。",
    "[Custom Desecrated prefix] · [Custom Desecrated prefix] · "
    "[Custom Desecrated suffix] · [Custom Desecrated suffix]":
        "【規劃器註解】資料列出 2 個特殊褻瀆前綴與 2 個特殊褻瀆後綴，實際效果未指定。",
    "Random 1 Keystone Passive Skill [1,38] · (20-10)% less [random stat]":
        "【規劃器翻譯】隨機獲得 1 個關鍵天賦，另有一項隨機數值受到「更少 10% 至 20%」的效果影響。",
    "Grants a random Lesser Affinity · Grants a random Moderate Affinity · "
    "Grants (0-1) random Greater Affinity":
        "【規劃器翻譯】隨機獲得低階與中階親和詞綴各 1 個，以及 0 或 1 個隨機高階親和詞綴。實際效果未指定。",
    "Revives the fallen monster (3—6) times Fallen monster gains an additional Modifier "
    "each time it revives chest delay drops until daemons finish [1] Contains no other Items":
        "【規劃器翻譯】使倒下的怪物復活 3 至 6 次，每次復活都會額外獲得 1 個詞綴。保險箱不含其他物品。"
        "【資料代碼釋義】掉落物會延後出現，實際時機未確認。",
}


def note_for(row):
    """Offer commentary for a canonical modifier with no localized effect."""
    if row.get("text")=="" and row.get("name") in (
            "MapWildwoodWispEmpowered1", "MapSuffixesNullified1", "MapGainRarityOnKill1"):
        return "【規劃器註解】原始資料未提供這條換界石詞綴的效果，請在遊戲中確認。"
    return _ROWS.get(row.get("text"), "")


def detail_for(item):
    """Offer commentary for a canonical item with no localized description."""
    return _DETAILS.get(item.get("detail"), "")
