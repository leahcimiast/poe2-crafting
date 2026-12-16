"""Convert a saved poe.ninja exchange snapshot and filter supplied trade comparisons."""
import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path


def number(value, positive=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (positive and not value):
        raise ValueError(f"Expected a {'positive' if positive else 'nonnegative'} finite number: {value!r}")
    return value


def load_json(path):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError(f"Repeated key: {k}")
            result[k] = v
        return result
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def snapshot(folder, league, needed):
    folder = Path(folder)
    if (folder / "selected-league.txt").read_text(encoding="utf-8-sig").strip() != league:
        raise ValueError("Exchange snapshot league mismatch")
    files = [folder / "Currency.json"] + sorted(
        f for f in folder.glob("*.json") if f.name not in ("Currency.json", "leagues.json"))
    rates, sources = {}, {}
    for f in files:
        data = load_json(f)
        core = data["core"]
        if core["primary"] != "divine":
            raise ValueError(f"{f.name} has unsupported primary currency")
        rate = number(core["rates"]["exalted"], True)
        if f.name == "Currency.json":
            rates.update({"Divine Orb": rate, "Exalted Orb": 1})
        labels = {i["id"]: i["name"] for i in data["items"] + core["items"]}
        for line in data["lines"]:
            name = labels.get(line["id"])
            if name not in needed or name in ("Exalted Orb", "Divine Orb"):
                continue
            if name in rates:
                raise ValueError(f"Ambiguous exchange item: {name}")
            rates[name] = number(line["primaryValue"], True) * rate
        sources[f.name] = datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).isoformat()
    return rates, sources


def listings(config, league, rates):
    """Only compare offers qualified against every explicitly supplied requirement."""
    if not config:
        return None
    required, minimum = config.get("equals", {}), config.get("minimum", {})
    if not required and not minimum:
        raise ValueError("Specify comparable item filters")
    if set(config) - {"equals", "minimum", "offers", "as_of"}:
        raise ValueError("Unknown trade filter")
    if not config["as_of"]:
        raise ValueError("Date the trade snapshot")
    seen, matches = set(), []
    for offer in config["offers"]:
        key = offer["id"]
        if not key or key in seen:
            raise ValueError("Missing or duplicate offer ID")
        seen.add(key)
        if offer["league"] != league:
            continue
        stats = offer["stats"]
        if any(k not in stats or stats[k] != v for k, v in required.items()):
            continue
        if any(k not in stats or number(stats[k]) < number(v) for k, v in minimum.items()):
            continue
        currency = offer["currency"]
        price = number(offer["price"], True) * number(rates[currency], True)
        matches.append((price, key))
    matches.sort()
    return {"as_of": config["as_of"], "matched": len(matches), "checked": len(seen),
            "cheapest_ex": matches[0][0] if matches else None,
            "median_ex": statistics.median(x[0] for x in matches) if matches else None,
            "cheapest_id": matches[0][1] if matches else None,
            "warning": "Supplied asking prices only. Verify availability, rolls and conversion before buying."}
