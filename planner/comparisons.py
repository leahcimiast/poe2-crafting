"""Compare supplied alternatives locally using the optimizer's immutable prices.

Offers are either owned starts or dated asks, never implied transactions. Resale
matches exact modifier rows, not the value rolled inside each tier. It is kept
separate from funding and from the single-attempt optimizer's cash objective.
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_DOWN, localcontext
from statistics import median, quantiles

from .pair import DOUBLE
from .rules import _Plan, _is
from .service import checked_state, mapping, require, string


TTL = timedelta(hours=24)
LIMIT = 100
START_LIMIT = 12
ZERO = Decimal(0)


class _Excluded(ValueError):
    """Stable reason code, translated in the client."""


def _check(condition, code):
    if not condition:
        raise _Excluded(code)


def _money(value):
    return format(value, "f") if value is not None else None


def _price(offer, league, market, now):
    from .advisor import amount

    owned = offer.get("owned", False)
    _check(type(owned) is bool, "INVALID")
    if owned:
        _check(offer["kind"] == "base" and "amount" not in offer, "INVALID")
    else:
        _check(not market.get("ssf"), "SSF")
    _check(league and string(offer.get("league", ""), 100).strip() == league, "WRONG_LEAGUE")
    if owned:
        return ZERO
    try:
        timestamp = datetime.fromisoformat(string(offer.get("as_of"), 64).replace("Z", "+00:00"))
        _check(timestamp.tzinfo and timedelta() <= now - timestamp <= TTL, "STALE")
    except (ValueError, OverflowError):
        raise _Excluded("STALE") from None
    try:
        price = amount(offer.get("amount"), "price", True)
    except ValueError:
        raise _Excluded("BAD_PRICE") from None
    _check(offer.get("unit") in ("ex", "div"), "BAD_PRICE")
    if offer["unit"] == "div":
        rate = Decimal(str(market.get("divine_ex") or 0))
        _check(rate.is_finite() and rate > ZERO, "NO_RATE")
        price *= rate
    return price


def _plan(planner, key, state):
    data = planner.item(key)
    item, rows = data["item"], data["rows"]
    category = planner.categories[item["category"]]
    return _Plan(category, item, checked_state(state, item, category, rows), rows)


def _read(planner, offer):
    if "text" in offer:
        _check("id" not in offer and "state" not in offer, "INVALID")
        data = planner.parse({"text": offer["text"]})
        _check(data["item_id"] and not data["unresolved"], "UNRESOLVED")
        return _plan(planner, data["item_id"], data["state"])
    state = mapping(offer.get("state"))
    _check("rarity" in state and (state["rarity"] == "Normal" or state.get("mods")), "UNRESOLVED")
    return _plan(planner, offer.get("id"), state)


def _traits(mod):
    return tuple(_is(mod, k) for k in ("fractured", "crafted", "desecrated"))


def _identity(offer, plan):
    # Reposting a listing with a new timestamp/price does not add evidence.
    listing = string(offer.get("listing", ""), 200).strip()
    if listing:
        return ("listing", listing)
    if "text" in offer:
        return ("text", " ".join(offer["text"].split()).casefold())
    return ("anonymous", plan.item["id"], plan.level, plan.rarity, plan.quality,
            tuple(sorted((m["id"], _traits(m)) for m in plan.mods)))


def _usable(plan):
    _check(not plan.frozen, "LOCKED")
    _check(not plan.uncertain and plan.total is not None and not plan.unique, "UNRESOLVED")


def _targets(root, other, goals):
    """Match whole rows, never just a shared family or display name."""
    _check(root.c == other.c, "INCOMPATIBLE")
    remap = {}
    if root.profile == other.profile:
        remap = {row["id"]: row["id"] for row in root.pool}
    else:
        def signature(row):
            return (row["source"], row["side"], tuple(sorted(row["families"])), row["text"])

        equivalents = defaultdict(list)
        for row in other.pool:
            equivalents[signature(row)].append(row["id"])
        for row in root.pool:
            ids = equivalents[signature(row)]
            if len(ids) == 1:
                remap[row["id"]] = ids[0]

    existing = {m["id"]: m for m in other.mods}
    for old in root.mods:
        if old["keep"]:
            match = existing.get(remap.get(old["id"]))
            _check(match and _traits(old) == _traits(match), "MISSING_KEEPER")
            match["keep"] = True
    targets = [sorted({remap[key] for key in group if key in remap}) for group in goals]
    _check(all(targets), "INCOMPATIBLE")
    # Two OR groups may collapse to the same row on a narrower profile.
    return [group for i, group in enumerate(targets) if group not in targets[:i]]


def _remaining(plan):
    """Use actual access to tiers rather than a broad item-level band."""
    return {row["id"] for row in plan.pool if row["source"] == "normal"
            and plan.free[row["side"]] and row["level"] <= plan.level
            and not plan.blocked.intersection(row["families"])}


def _finish_targets(root, goals, route):
    """Keep an Essence opener's real source, including a non-goal blocker."""
    targets = list(goals)
    crafted = {}
    branches = route.get("branches", [])
    if len(branches) == 1 and branches[0]["chance"] == 1 and len(branches[0]["ids"]) == 1:
        branch = branches[0]
        key = branch["ids"][0]
        row = next((r for r in root.pool if r["id"] == key), None)
        if row and row["source"] in ("essence", "perfect_essence"):
            crafted[key] = _traits(row)
            for number in branch["goals"]:
                targets[number-1] = [key]
            if not branch["goals"]:
                targets.append([key])
    return targets, crafted


def _variable_finish(route, targets, present):
    """A common asking price is a proxy when successful items can differ."""
    if any(len(group) > 1 and present.isdisjoint(group) for group in targets):
        return True
    double = any(m["name"] == DOUBLE for m in route.get("materials", []))
    for branch in route.get("branches", []):
        child = branch.get("continuation")
        if child:
            # A miss followed by another roll leaves that miss on the item.
            if branch["ids"] and not branch["goals"] and not any(
                    group == branch["ids"] for group in targets):
                return True
            if _variable_finish(child, targets, present):
                return True
        elif branch["next"] != "Stop and keep the result":
            if branch["next"] != "Stop — goals met":  # Abbreviated continuation.
                return True
            if double and (len(branch["goals"]) < 2 or len(branch["ids"]) != 2):
                return True
    return False


def _match(root, other, kind, goals, crafted, removed):
    _check(other.rare and (root.rare or kind == "finished"), "RARE_ONLY")
    _check(root.item["id"] == other.item["id"] and root.profile == other.profile, "WRONG_BASE")
    _check(root.quality == other.quality and root.tablet == other.tablet, "MISMATCH")
    original = {m["id"]: _traits(m) for m in root.mods if kind == "now" or m["id"] != removed}
    actual = {m["id"]: _traits(m) for m in other.mods}
    # Never infer a sale price for a different item with valuable extra lines.
    _check(original.items() <= actual.items(), "MISMATCH")
    added = actual.keys() - original.keys()
    if kind == "now":
        _check(not added, "MISMATCH")
        target = root
    else:
        _check(goals, "NO_GOALS")
        _check(all(actual.keys() & set(group) for group in goals), "MISMATCH")
        for key in added:
            _check(actual[key] == crafted.get(key, (False, False, False)) and
                   any((actual.keys() & set(group)) == {key} for group in goals), "MISMATCH")
        # Per-line flags for a sacrificed affix are absent after the removal.
        state = dict(root.state, rarity="Rare", mods=other.mods,
                     flags=list(root.flags - {"fractured", "crafted", "desecrated"}))
        target = _Plan(root.category, root.item, state, root.pool)
        _check(not target.uncertain and not target.frozen, "MISMATCH")
    _check(target.capacity == other.capacity and target.free == other.free
           and target.total == other.total and _remaining(target) == _remaining(other), "MISMATCH")


def _summary(samples, warnings):
    if not samples:
        return None
    samples = sorted(samples)
    rejected = []
    if len(samples) >= 4:
        q1, _, q3 = quantiles([price for price, _ in samples], method="inclusive")
        fence = (q3 - q1) * Decimal("1.5")
        rejected = [i for price, i in samples if not q1-fence <= price <= q3+fence]
        if rejected:
            warnings.add("OUTLIERS")
            samples = [(price, i) for price, i in samples if i not in rejected]
    prices = [price for price, _ in samples]
    count = len(prices)
    if count < 3 or prices[-1] > prices[0] * 3:
        confidence = "low"
        warnings.add("THIN")
    elif count < 8 or rejected:
        confidence = "medium"
    else:
        confidence = "high"
    return dict(count=count, low=_money(prices[0]), median=_money(median(prices)),
                high=_money(prices[-1]), confidence=confidence, outliers=len(rejected),
                outlier_indexes=rejected, indexes=[i for _, i in samples])


def _resale(samples, current, options, warnings):
    from .advisor import amount

    fee = amount(options.get("fee_percent", 0), "fee")
    require(fee < 100, "Fee must be less than 100%.")
    salvage = amount(options.get("salvage_ex", 0), "failure proceeds")
    now = _summary(samples["now"], warnings)
    finished = _summary(samples["finished"], warnings)
    out = dict(now=now, finished=finished, fee_percent=_money(fee), salvage_ex=_money(salvage),
               success=None, materials=None, break_even=None, incremental=None)
    if now or finished:
        warnings.add("ASKS_ONLY")
    if not now or not current or not current["route"]:
        return out
    route = current["route"]
    out.update(success=route["success"], materials=route.get("value"))
    if route.get("value") is None:
        # A free inventory click may still consume scarce materials.
        warnings.add("UNPRICED")
        return out
    p = Decimal(str(route["success"]))
    if p < 1 and "salvage_ex" not in options:
        warnings.add("SALVAGE_ZERO")
    net = 1 - fee / 100
    needed = Decimal(now["median"]) * net + Decimal(route["value"]) - (1 - p) * salvage
    out["break_even"] = _money(max(ZERO, needed / (p * net)))
    if finished and "low" not in (now["confidence"], finished["confidence"]):
        out["incremental"] = _money(p * Decimal(finished["median"]) * net - needed)
    return out


def _candidate(index, item_id, result, goals, plan, price, budget, minimum, warnings):
    status = result.get("status")
    _check(goals and status != "inspect", "NO_GOALS")
    if result.get("truncated") or status == "partial":
        warnings.add("PARTIAL")
        raise _Excluded("SEARCH_LIMIT")
    if status == "complete":
        ids = {m["id"] for m in plan.mods}
        _check(all(ids.intersection(group) for group in goals), "NO_ROUTE")
        route = None
        success, expected, maximum = 1, price, price
    else:
        route = result.get("best")
        _check(status == "recommend" and route, "NO_ROUTE")
        success = route["success"]
        _check(0 < success <= 1 and success >= minimum, "NO_ROUTE")
        expected = price + Decimal(route["expected"])
        maximum = price + Decimal(route["maximum"])
        _check(price <= expected <= maximum, "NO_ROUTE")
    _check(maximum <= budget, "UNFUNDED")
    return dict(index=index, id=item_id, status="current" if index == -1 else "craft" if route else "buy",
                reason=None, price=_money(price), success=success, expected=_money(expected),
                maximum=_money(maximum), route=route)


def _replacement(optimize, request, market, other, targets, available):
    # No permission to remove an affix transfers to a different physical item.
    args = {k: v for k, v in request.items()
            if k not in {"expendable", "comparisons", "comparison"}}
    amount = available.quantize(Decimal("0.000000000001"), rounding=ROUND_DOWN)
    args.update(id=other.item["id"], state=other.state, goals=targets, unit="ex",
                budget=_money(amount), reserve="0")
    live = market["mode"] == "live"
    if live:
        args.update(snapshot=market["id"], league=market["league"])
    try:
        result = optimize(args)
    except ValueError as exc:
        if live and any(x in str(exc).lower() for x in ("market", "price", "league")):
            raise _Excluded("SNAPSHOT") from None
        raise
    if live:
        _check(all(result["market"].get(k) == market[k] for k in ("league", "id")), "SNAPSHOT")
    return result


def compare(planner, optimize, request, result, options):
    """Compare one verified result with offers. Never source or submit a listing."""
    with localcontext() as ctx:
        ctx.prec = 96
        return _compare(planner, optimize, request, result, mapping(options))


def _compare(planner, optimize, request, result, options):
    from .advisor import validate_snapshot

    offers = options.get("offers", [])
    require(type(offers) is list and len(offers) <= LIMIT, "Compare up to 100 offers.")
    require(sum(isinstance(o, dict) and o.get("kind") == "base" for o in offers) <= START_LIMIT,
            "Compare up to 12 replacement bases.")
    context, market = result["context"], result["market"]
    league = string(market.get("league") or options.get("league", ""), 100).strip()
    live = market.get("mode") == "live"
    if live:
        validate_snapshot(market, request.get("league", league), request.get("snapshot"))
    now = datetime.now(timezone.utc)
    goals = context.get("goals", [])
    budget = Decimal(context.get("spendable", "0"))
    minimum = context.get("minimum", 0)
    root = _plan(planner, context["item_id"], context["state"])
    samples = {"now": [], "finished": []}
    warnings, seen = set(), set()
    candidates, excluded = [], []

    def skip(index, reason, item_id=None, price=None):
        excluded.append(dict(index=index, reason=reason))
        if index == -1 or (isinstance(offers[index], dict) and offers[index].get("kind") == "base"):
            candidates.append(dict(index=index, id=item_id, status="excluded", reason=reason,
                                   price=_money(price), success=None, expected=None, maximum=None, route=None))

    current = None
    if goals:
        try:
            _usable(root)
            current = _candidate(-1, context["item_id"], result, goals, root, ZERO, budget, minimum, warnings)
            candidates.append(current)
        except _Excluded as exc:
            skip(-1, str(exc), context["item_id"], ZERO)

    route = (current or {}).get("route") or {}
    finish, crafted = _finish_targets(root, goals, route)
    for i, offer in enumerate(offers):
        item_id = price = None
        try:
            kind = mapping(offer).get("kind")
            _check(kind in ("base", "now", "finished"), "INVALID")
            price = _price(offer, league, market, now)
            other = _read(planner, offer)
            item_id = other.item["id"]
            _usable(root)
            _usable(other)
            # The same ask can be considered as a purchase and as an estimate,
            # but may not increase the number of comparable sales twice.
            key = (kind, offer.get("owned", False), _identity(offer, other))
            _check(key not in seen, "DUPLICATE")
            if kind == "base":
                _check(goals, "NO_GOALS")
                _check(price <= budget, "UNFUNDED")
                targets = _targets(root, other, goals)
                decision = _replacement(optimize, request, market, other, targets, budget - price)
                entry = _candidate(i, item_id, decision, targets, other, price, budget, minimum, warnings)
                if item_id != context["item_id"]:
                    warnings.add("DIFFERENT_BASE")
                candidates.append(entry)
            else:
                _match(root, other, kind, finish, crafted, route.get("removed_id"))
                samples[kind].append((price, i))
            seen.add(key)
        except _Excluded as exc:
            skip(i, str(exc), item_id, price)
        except (TypeError, ValueError):
            skip(i, "INVALID", item_id, price)

    def rank(entry):
        probability, spend = -entry["success"], Decimal(entry["expected"])
        primary = (spend, probability) if context["objective"] == "cheapest" else (probability, spend)
        policy = entry["route"] or {}
        return primary + (Decimal(entry["maximum"]), bool(policy.get("assumed")),
                          bool(policy.get("destructive")), entry["index"])

    eligible = [c for c in candidates if c["status"] != "excluded"]
    winner = None
    if (any(c["index"] >= 0 for c in eligible) and "PARTIAL" not in warnings
            and not any(e["reason"] == "SNAPSHOT" for e in excluded)):
        winner = min(eligible, key=rank)["index"]
    resale = _resale(samples, current, options, warnings)
    if resale["finished"] and route and _variable_finish(route, finish, {m["id"] for m in root.mods}):
        warnings.add("PROXY")
    if live:
        validate_snapshot(market, league)
    return dict(candidates=candidates, winner=winner, excluded=excluded, resale=resale,
                warnings=sorted(warnings), league=league, as_of=now.isoformat(), ttl_hours=24)
