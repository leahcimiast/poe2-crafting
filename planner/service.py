"""Local read-only API shared by the browser and the command-line inspector."""
from collections import Counter
from math import isfinite
import re
import unicodedata

from .catalog import load_catalog
from .rules import evaluate
from .tooltip import parse_tooltip

SIDES = ("P", "S")
FLAGS = {"corrupted", "mirrored", "sanctified", "unidentified", "pending", "revealed",
         "uncertain", "marked", "fractured", "crafted", "desecrated"}
RARITIES = ("Normal", "Magic", "Rare", "Unique")
BIAS = {"life", "mana", "defences", "physical", "fire", "cold", "lightning", "chaos",
        "attack", "caster", "speed", "attribute"}


def norm(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold().replace("_", " ")))


def require(test, message):
    if not test:
        raise ValueError(message)


def integer(value, lo, hi, key):
    require(type(value) is int and lo <= value <= hi, f"{key} must be an integer between {lo} and {hi}.")
    return value


def mapping(value):
    require(type(value) is dict, "Expected a JSON object.")
    return value


def string(value, limit=256):
    require(type(value) is str and len(value) <= limit, "Invalid or oversized text field.")
    return value


def highest_levels(rows, rolls):
    """Compare like stat lines within a side and family, never infer tier numbers."""
    eligible = {roll["id"] for roll in rolls if roll["eligible"]}
    best, entries = {}, []
    for row in rows:
        if row["id"] not in eligible:
            continue
        shape = re.sub(r"\(\d+(?:\.\d+)?[—–-]\d+(?:\.\d+)?\)|\d+(?:\.\d+)?", "#", row["text"])
        key = (row["side"], tuple(sorted(row["families"])), shape)
        best[key] = max(best.get(key,0), row["level"])
        entries.append((key,row))
    return [r["id"] for key,r in entries if r["level"] == best[key]]


def checked_state(raw, item, category, rows):
    """Resolve trusted row data by ID. Keep unidentified affixes visible but non-actionable."""
    raw = mapping(raw)
    allowed = {"profile","level","rarity","mods","flags","floor","quality","pending_side",
               "adjust","tablet_passives","roll","bias","implicit","enchant","sockets","quality_type"}
    require(set(raw) <= allowed, "Unsupported item state field.")
    rarity = raw.get("rarity", item.get("rarity") or "Normal")
    if rarity == "" and not item.get("rarity"):
        rarity = "Normal"
    require(rarity in RARITIES, "Select a rarity.")
    if item.get("rarity") == "Unique":
        require(rarity == "Unique", "Unique items cannot be changed to ordinary bases.")
    level = raw.get("level")
    if level is not None:
        integer(level, 1, 100, "Item level")
    floor = integer(raw.get("floor", 0), 0, 70, "Floor")
    require(floor in (0, 35, 50, 44, 70), "Unsupported minimum modifier level.")
    flags = raw.get("flags", [])
    require(type(flags) is list and all(type(f) is str and f in FLAGS for f in flags), "Unknown item flag.")
    flags = list(dict.fromkeys(flags))
    adjust = mapping(raw.get("adjust", {}))
    require(set(adjust) <= set(SIDES), "Unknown capacity adjustment.")
    adjust = {s:integer(adjust.get(s, 0), -3, 3, "Capacity adjustment") for s in SIDES}
    profile = item.get("profile") or ""
    require(raw.get("profile", profile) == profile, "Modifier profile does not match this item.")
    if (not profile and len(category.get("profiles", [])) > 1) or item.get("status") in ("disabled","unresolved"):
        if "uncertain" not in flags:
            flags.append("uncertain")
    state = dict(level=level, rarity=rarity, floor=floor, profile=profile, flags=flags, adjust=adjust,
                 quality=integer(raw.get("quality", 0),0,100,"Quality"), mods=[])
    if "bias" in raw:
        bias = mapping(raw["bias"])
        tag, factor = string(bias.get("tag")), bias.get("factor")
        require(tag in BIAS and type(factor) in (float,int) and 1 <= factor <= 20 and isfinite(factor),
                "Check catalyst tag and multiplier.")
        require(category["id"] in ("Rings","Amulets") and rarity == "Rare", "Unsupported catalyst model.")
        state["bias"] = dict(tag=tag, factor=factor)
    if raw.get("pending_side"):
        require(raw["pending_side"] in SIDES, "Unknown reveal side.")
        state["pending_side"] = raw["pending_side"]
    if raw.get("tablet_passives") is not None:
        state["tablet_passives"] = integer(raw["tablet_passives"],0,2,"Tablet upgrades")
    if raw.get("roll"):
        require(raw["roll"] in ("augment","regal"), "Unsupported roll action.")
        state["roll"] = raw["roll"]
    mods = raw.get("mods", [])
    require(type(mods) is list and len(mods) <= 16, "Expected up to 16 modifiers.")
    by_id = {r["id"]:r for r in rows}
    seen = set()
    for m in mods:
        m = mapping(m)
        key = string(m.get("id"))
        require(key and key not in seen, "Duplicate or empty modifier ID.")
        seen.add(key)
        row = by_id.get(key)
        if row is None:
            require(key.startswith("unresolved-"), "Modifier does not belong to this profile.")
            if "uncertain" not in flags:
                flags.append("uncertain")
            row = dict(id=key,name="Unresolved",source="unknown",side=m.get("side",""),families=[],level=None)
        require(row["side"] in ("P","S",""), "Invalid modifier side.")
        mod = {k:row[k] for k in ("id","name","side","families","level","source")}
        for name in ("keep","fractured","crafted","desecrated"):
            val = m.get(name, False)
            require(type(val) is bool, "Modifier controls must be boolean.")
            mod[name] = val
        if row["source"] == "desecrated":
            mod["desecrated"] = True
        if row["source"] in ("perfect_essence","essence"):
            mod["crafted"] = True
        state["mods"].append(mod)
    return state


class Planner:
    def __init__(self, catalog=None):
        self.data = catalog if catalog is not None else load_catalog()
        self.categories = {c["id"]:c for c in self.data["categories"]}
        self.items = {i["id"]:i for i in self.data["items"]}
        self.pools = self.data["pools"]
        require(len(self.items) == len(self.data["items"]), "Duplicate catalogue identifier.")
        self.index = []
        self.groups = {}
        materials = {}
        for item in self.items.values():
            category = self.categories[item["category"]]
            groups = set(item.get("groups", [])) | {item["category"]}
            if category["role"] == "gem":
                groups.add("Gem")
            if category["role"] == "flask":
                groups.add("Flasks")
            if item.get("rarity") == "Unique":
                groups.add("Unique_item")
            self.groups[item["id"]] = groups
            name = norm(item["name"])
            if category["role"] == "currency":
                materials.setdefault(item["name"],set()).add(item.get("icon",""))
            fields = " ".join(str(item.get(k) or "") for k in ("base","variant","profile","rarity"))
            self.index.append((name, name+" "+norm(fields+" "+category["label"]), item))
        self.index.sort(key=lambda r:(r[0],r[2]["id"]))
        # An action may name a family of currencies. Only exact, unambiguous
        # matches get a picture. The rules never depend on a visual asset.
        self.art = {k:next(iter(v)) for k,v in materials.items() if len(v)==1 and "" not in v}
        self.summary = self.build_summary()

    def build_summary(self):
        counts = Counter(k for value in self.groups.values() for k in value)
        profiles = []
        for key, rows in self.pools.items():
            weights = [r["weight"] for r in rows if r["source"] == "normal"]
            status = ("missing" if not weights or not all(x and x>0 for x in weights) else
                      "unit" if set(weights)=={1} else "mixed")
            profiles.append(dict(id=key,ordinary=len(weights),special=len(rows)-len(weights),status=status))
        demo = next((i["id"] for i in self.items.values() if i["name"]=="Lunar Amulet"
                     and i["category"]=="Amulets" and i.get("rarity")!="Unique"),None)
        return dict(apiVersion=2,categories=[dict(c,count=counts[c["id"]]) for c in self.categories.values()],
                    itemCount=len(self.items), profiles=profiles, demo=demo,
                    iconCount=sum(bool(i.get("icon")) for i in self.items.values()),
                    patch=self.data["meta"]["patch"],date=self.data["meta"]["date"],
                    rowCount=sum(map(len,self.pools.values())))

    def search(self, q="", category="", role="", page=1):
        category, role = string(category), string(role)
        require(not category or category in self.categories, "Unknown category.")
        require(not role or role in {c["role"] for c in self.categories.values()}, "Unknown item type.")
        integer(page,1,100000,"Page")
        terms = norm(string(q,160)).split()
        hits=[]
        for name, search, item in self.index:
            if category and category not in self.groups[item["id"]]:
                continue
            if role=="unique" and "Unique_item" not in self.groups[item["id"]]:
                continue
            if role and role!="unique" and self.categories[item["category"]]["role"]!=role:
                continue
            if all(word in search for word in terms):
                hits.append((name,item))
        if terms:
            exact = " ".join(terms)
            hits.sort(key=lambda t: (t[0]!=exact, not t[0].startswith(exact), exact not in t[0]))
        offset=(page-1)*36
        return {"total":len(hits),"page":page,"size":36,"items":[v for _,v in hits[offset:offset+36]]}

    def item(self,key):
        require(string(key) in self.items,"Unknown item.")
        item = self.items[key]
        return dict(item=item, rows=self.pools.get(item.get("profile"),[]))

    def check(self, payload):
        data = self.item(mapping(payload).get("id"))
        item, rows = data["item"],data["rows"]
        category = self.categories[item["category"]]
        state = checked_state(payload.get("state"),item,category,rows)
        result = evaluate(category,item,state,rows)
        result["highest"] = highest_levels(rows,result["rolls"])
        for action in result["actions"]:
            action["icon"] = self.art.get(action["name"],"")
        return result

    def parse(self,payload):
        raw = string(mapping(payload).get("text"),24000)
        require(raw.strip(), "Paste item text before importing.")
        item_id = payload.get("id")
        if item_id:
            self.item(item_id)
        result = parse_tooltip(raw,self.data,item_id=item_id) if item_id else parse_tooltip(raw,self.data)
        result["choices"] = [self.items[k] for k in result["matches"] if k in self.items][:60]
        return result
