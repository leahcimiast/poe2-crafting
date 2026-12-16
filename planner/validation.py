"""Replay sourced stages offline, or compare a single stage on a fresh price book."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_DOWN
from fractions import Fraction
import json
from pathlib import Path
import re
from urllib.parse import urlparse

from .advisor import Advisor, validate_snapshot
from .optimizer import MATERIALS
from .reference import DOUBLE, OMENS, evaluate, initial, replay, UnknownWeights
from .service import Planner, require

DATA = Path(__file__).with_name("data")
SOURCES = DATA/"validation"
RATES = DATA/"validation_prices.json"
REPORT = DATA/"validation_report.json"
TOL = 1e-12


def write(path, value):
    content = json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    dest = path.with_suffix(".tmp")
    dest.write_text(content,encoding="utf8",newline="\n")
    dest.replace(path)


def ingredients(p):
    """Select test inputs, including alternative actions that might win after repricing."""
    names = MATERIALS | {DOUBLE, "Orb of Annulment","Omen of Whittling",
                         "Chaos Orb","Greater Chaos Orb","Perfect Chaos Orb"}
    names.update(k for group in OMENS.values() for k in group.values())
    for e in library(p):
        if not e.get("case"):
            continue
        c = e["case"]
        names.update(k for click in c["actions"] for k in click)
        if c["rarity"]=="Magic":
            names.update(r["name"] for r in p.pools[e["profile"]] if r["source"]=="essence")
        if c.get("remove"):
            pool = p.pools[e["profile"]]
            wanted = {k for g in c["goals"] for k in g}
            texts = {r["text"] for r in pool if r["id"] in wanted}
            names.update(r["name"] for r in pool if r["source"]=="perfect_essence" and r["text"] in texts)
    return names


def freeze(advisor, book):
    """Retain only public unit prices needed for the test, without market records."""
    validate_snapshot(book, book["league"])
    names = ingredients(advisor.app) & advisor.materials
    quotes = {k:v for k,v in sorted(book["quotes"].items()) if k in names}
    return dict(league=book["league"],as_of=book["as_of"],id=book["id"],
                prices={k:v["ex"] for k,v in quotes.items()},
                sources={k:v for k,v in book["sources"].items() if any(q["category"]==k for q in quotes.values())})


def equipment(p):
    return {profile:c["id"] for c in p.categories.values() if c["role"]=="equipment"
            for profile in c["profiles"]}


def control(p, profile, category):
    """Auxiliary family-blocking exercise for profiles lacking a random stage."""
    base = next(x for x in p.items.values() if x["profile"]==profile and x["status"]=="available"
                and x["rarity"]=="Normal" and not x["name"].startswith(("Runeforged ","Runemastered ")))
    def top(side, family):
        rows = [r for r in p.pools[profile] if r["source"]=="normal" and r["side"]==side
                and r["level"]<=82 and r["families"]==[family]]
        return max(rows,key=lambda x:x["level"])["id"]
    title, target, goals, direction, grade, repeats = {
        "Boots":(["Block cold resistance and aim for fire or lightning","封鎖冰冷抗性，補火焰或閃電抗性"],
                 "MovementVelocity", [["FireResistance","LightningResistance"]], "Dextral","Perfect ",2),
        "Gloves":(["Add flat physical damage to attack gloves","攻擊手套補物理點傷"],
                  "IncreasedLife", [["PhysicalDamage"]], "Sinistral","Greater ",2),
        "Body_Armours":(["Add Spirit while preserving life","保留生命並補精魂"],
                  "IncreasedLife", [["BaseSpirit"]], "Sinistral","Perfect ",1),
        "Helmets":(["Add Intelligence and chaos resistance","補智慧與混沌抗性"],
                  "DefencesPercent", [["Intelligence"],["ChaosResistance"]], "Dextral","",2),
        "Rings":(["Add a top-tier attribute and chaos resistance","補最高階單一能力值與混沌抗性"],
                 "IncreasedLife", [["Strength","Dexterity","Intelligence"],["ChaosResistance"]], "Dextral","Greater ",2),
        "Sceptres":(["Preserve Spirit and aim for +4 minion skills","保留精魂，目標為全部召喚物技能等級加四"],
                    "LocalIncreasedSpiritPercent", [["IncreaseSocketedGemLevel"]], "Sinistral","Perfect ",2),
        "Quarterstaves":(["Keep attack speed and add both critical modifiers","保留攻擊速度，補暴擊率與暴擊傷害加成"],
                         "PhysicalDamage", [["CriticalStrikeChanceIncrease"],["CriticalStrikeMultiplier"]], "Dextral","",2),
        "Staves":(["Add spell critical chance or extra projectiles","補法術暴擊率或額外投射物機率"],
                  "IncreasedMana", [["SpellCriticalStrikeChanceIncrease","SpellsFire2AdditionalProjectileChance"]], "Dextral","Greater ",2),
    }[category]
    avoid = top("S",{"Quarterstaves":"IncreasedAttackSpeed","Staves":"IncreasedCastSpeed",
                     "Sceptres":"MinionLife"}.get(category,"ColdResistance"))
    protect = top("P",target)
    wanted = [[top("S" if direction=="Dextral" else "P",family) for family in group] for group in goals]
    click = ["Omen of "+direction+" Exaltation",grade+"Exalted Orb"]
    return dict(id="control-"+profile.replace("_","-").lower(),profile=profile,
        title=title,
        evidence="control",
        sources=[dict(url="https://poe2db.tw/us/"+profile,version=p.summary["patch"],
                      label=["Profile modifiers","詞綴表"]),
                 dict(url="https://poe2db.tw/us/Omen",version=p.summary["patch"],
                      label=["Directional Omen","指定詞綴位置的預兆"])],
        strategy=["Keep the two starting lines. Use the listed directional Omen on each roll. Stop on success or when the targets cannot fit in the remaining rolls.",
                  "保留兩條起始詞綴，每次操作前啟用指定的預兆。達標或剩餘操作次數不足時停止。"],
        scope=["Synthetic level 82 test of the highest eligible tiers. A lower tier can block its family on later rolls.",
               "物品等級 82 的最高可用階級模擬測試。低階詞綴可能封鎖同群組的後續選項。"],
        case=dict(base=base["name"],level=82,rarity="Rare",keep=[protect,avoid],mods=[],
                  goals=wanted,actions=[click]*repeats), **{"class":category})


def library(p, complete=True):
    profiles = equipment(p)
    entries = []
    for path in sorted(SOURCES.glob("*.json")):
        entries.extend(json.loads(path.read_text("utf8")))
    ids = set()
    for entry in entries:
        key = entry["id"]
        require(re.fullmatch("[a-z0-9-]+",key) and key not in ids,"Repeated or invalid case ID")
        ids.add(key)
        require(profiles.get(entry["profile"])==entry["class"],"Wrong class "+key)
        require(entry["evidence"] in ("guide","adapted","mechanic","unavailable"),"Invalid evidence type")
        require(entry["sources"],"Missing evidence")
        for s in entry["sources"]:
            url = urlparse(s["url"])
            require(url.scheme=="https" and url.hostname and s["version"], "Invalid source")
        for pair in [entry["title"],entry["strategy"],entry["scope"],*[s["label"] for s in entry["sources"]]]:
            require(len(pair)==2 and all(pair) and not re.search("[a-zA-Z]",pair[1]),"Check bilingual copy "+key)
    if complete:
        require({e["class"] for e in entries}==set(profiles.values()),"Missing equipment classes")
        for profile,category in profiles.items():
            cases = [e for e in entries if e["profile"]==profile]
            if any(e["evidence"]=="unavailable" for e in cases):
                require(not any(i["profile"]==profile and i["status"]=="available" and
                                i["rarity"]=="Normal" for i in p.items.values()),"Disabled profile is now available")
                continue
            if not any(click[-1].endswith(("Exalted Orb","Orb of Augmentation","Chaos Orb"))
                       for e in cases for click in e["case"]["actions"]):
                extra = control(p,profile,category)
                require(extra["id"] not in ids,"Duplicate generated case")
                ids.add(extra["id"])
                entries.append(extra)
    return entries


def fixture(p, entry):
    c = entry["case"]
    matching = [x for x in p.items.values() if x["category"]==entry["class"] and
                x["profile"]==entry["profile"] and x["name"]==c["base"] and
                x["status"]=="available" and x["rarity"]=="Normal"]
    require(len(matching)==1, "Base missing or ambiguous")
    item = matching[0]
    pool = p.pools[entry["profile"]]
    rows = initial(c,pool)
    state = dict(level=c["level"],rarity=c["rarity"],
                 mods=[dict(id=k,keep=k in c["keep"]) for k in c["keep"]+c["mods"]])
    checked = p.check(dict(id=item["id"],state=state))
    require(checked["pool_action"],"Unusable starting item")
    def line(k):
        r = rows[k]
        return dict(id=k,text=[r["text"],r["text_zh"] or r.get("note_zh") or "未確認詞綴"],
                    side=r["side"],level=r["level"])
    return dict(item=item["id"],name=[item["name"],item["name_zh"]],icon=item["icon"],
                state=state, start=[line(m["id"]) for m in state["mods"]],
                goals=[[line(k) for k in g] for g in c["goals"]])


def summary(route,rows):
    if not route:
        return None
    # Keep enough of the policy to distinguish an opener followed by a pair
    # from the same opener followed by separate conditional attempts.
    lookup = {r["id"]:r for r in rows}
    def choices(node):
        return dict(materials=[m["name"] for m in node["materials"]], cost=float(node["cost"]),
                    next=[dict(chance=b["chance"], goals=b["goals"], outcome=b["outcome"],
                               effects=[[lookup[k]["text"],lookup[k]["text_zh"] or lookup[k].get("note_zh") or "未確認詞綴"]
                                        for k in b["ids"]] if b["chance"]<1 else [],
                               plan=choices(b["continuation"]))
                          for b in node.get("branches",[]) if b.get("continuation")])
    return dict(materials=[m["name"] for m in route["materials"]],success=route["success"],
                expected=float(route["expected"]),maximum=float(route["maximum"]),
                policy=choices(route),
                destructive=bool(route.get("destructive")),assumed=bool(route.get("assumed")))


def verdict(baseline, best, truncated):
    if truncated:
        return "partial"
    if not best or best["success"]+TOL<baseline["success"]:
        return "gap"
    if best["maximum"]>baseline["maximum"]+1e-8:
        return "gap"
    cheaper = best["expected"]+1e-8 < baseline["expected"]
    dearer = best["expected"]>baseline["expected"]+1e-8
    if best["success"]>baseline["success"]+TOL:
        return "tradeoff" if dearer else "higher"
    return "cheaper" if cheaper else "gap" if dearer else "matched"


def run(advisor, entry, book):
    p = advisor.app
    row = dict(entry, weights=p.data["meta"]["weights"][entry["profile"]])
    if not row.get("case"):
        return dict(row,status="unavailable" if row["evidence"]=="unavailable" else "review")
    c = row["case"]
    data = fixture(p,row)
    row["fixture"] = data
    prices = book["prices"]
    missing = sorted({k for click in c["actions"] for k in click if k not in prices})
    if missing:
        return dict(row,status="unpriced",missing=missing)
    ceiling = sum(Decimal(prices[k]) for click in c["actions"] for k in click)
    try:
        baseline = evaluate(c,p.pools[row["profile"]],prices)
    except UnknownWeights:
        baseline = None
    # A double slam may also be purchased as two single clicks in this comparison.
    steps = sum(1+int("Omen of Greater Exaltation" in a) for a in c["actions"])
    request = dict(id=data["item"],state=data["state"],goals=c["goals"],mode="manual",unit="ex",
                   prices=prices,budget=format(ceiling,"f"),steps=steps,double=True,essences=True,
                   expendable=[c["remove"]] if c.get("remove") else [],equal_sides=False)
    def checked(route):
        plan = summary(route,p.pools[row["profile"]])
        if plan and (baseline or plan["success"]==1):
            plan["exact"] = replay(c,p.pools[row["profile"]],prices,route,steps)
        return plan

    result = advisor.optimize(request)
    best = checked(result["best"])
    row.update(reference=baseline,best=best,steps=steps,cap=float(ceiling),truncated=result["truncated"],
               exclusions=sorted({r["code"] for r in result["rejected"]}))
    if not baseline:
        # A deterministic alternative may be valid even where random odds are unavailable.
        return dict(row,status="unknown" if not best or best["success"]==1 else "gap")
    require(abs(baseline["maximum"]-float(ceiling))<1e-8,"Unexpected unfunded tail")
    ratio = Fraction(baseline["exact"])
    floor = (Decimal(ratio.numerator)/ratio.denominator).quantize(Decimal("1e-12"),rounding=ROUND_DOWN)
    cheap = advisor.optimize(dict(request, objective="cheapest",minimum=format(floor,"f")))
    cheapest = checked(cheap["best"])
    # Independently verify the reported price cap, probability and exposed totals.
    for policy in (best,cheapest):
        if policy:
            require(0<policy["success"]<=1 and not policy["assumed"] and
                    0<=policy["expected"]<=policy["maximum"]+1e-8 and policy["maximum"]<=float(ceiling)+1e-8,
                    "Optimizer violated fixed comparison constraints")
    cost_status = verdict(baseline,cheapest,cheap["truncated"])
    if cost_status=="tradeoff":
        cost_status = "gap"
    return dict(row,status=verdict(baseline,best,result["truncated"]),cheapest=cheapest,
                cost_status=cost_status,minimum=format(floor,"f"))


def generate(advisor,book,complete=True):
    p = advisor.app
    entries = library(p,complete)
    results = []
    for e in entries:
        try:
            results.append(run(advisor,e,book))
        except Exception as exc:
            raise ValueError(f"{e['id']} failed validation: {exc}") from exc
    counts = Counter(e["status"] for e in results)
    cost_counts = Counter(e["cost_status"] for e in results if "cost_status" in e)
    return dict(patch=p.summary["patch"],date=p.summary["date"],league=book["league"],as_of=book["as_of"],
                sources=book["sources"],price_id=book["id"],prices=book["prices"],
                classes=len({e["class"] for e in results}),profiles=len({e["profile"] for e in results}),
                counts=dict(counts),cost_counts=dict(cost_counts),entries=results)


def historical(app):
    report = json.loads(REPORT.read_text("utf8"))
    require((report["patch"],report["date"])==(app.summary["patch"],app.summary["date"]),
            "Validation catalogue changed.")
    return report


def live(advisor, request):
    """Accept a known fixture ID, never code or an arbitrary upstream URL."""
    require(type(request) is dict and set(request)=={"id","league"}, "Specify a case and league.")
    entry = next((e for e in library(advisor.app) if e["id"]==request["id"] and e.get("case")),None)
    require(entry is not None, "Unknown benchmark.")
    book = advisor.book(request["league"])
    prices = freeze(advisor,book)
    results = run(advisor,entry,prices)
    validate_snapshot(book,request["league"])
    return dict(entry=results,expires_at=book["expires_at"],**prices)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-prices",action="store_true",help="Refresh benchmark inputs via poe.ninja.")
    parser.add_argument("--league",help="Trade league for a new price capture")
    parser.add_argument("--write",action="store_true",help="Update the checked-in comparison report")
    args = parser.parse_args()
    advisor = Advisor(Planner())
    if args.capture_prices:
        book = freeze(advisor,advisor.book(args.league or advisor.leagues()["default"]))
    else:
        book = json.loads(RATES.read_text("utf8"))
    report = generate(advisor,book)
    if args.write:
        if args.capture_prices:
            write(RATES,book)
        write(REPORT,report)
    print(json.dumps({k:report[k] for k in ("patch","league","as_of","classes","profiles","counts","cost_counts")}))
    for r in report["entries"]:
        if r["status"] in ("gap","partial","unpriced") or r.get("cost_status") in ("gap","partial"):
            print(r["id"],r["status"],r.get("cost_status",""))
    if not args.write and not args.capture_prices and json.loads(REPORT.read_text("utf8"))!=report:
        raise SystemExit("Report changed. Inspect the differences and regenerate the report if warranted.")


if __name__=="__main__":
    main()
