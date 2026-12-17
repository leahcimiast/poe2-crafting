"""Join one immutable item, target selection and league-specific price book.

Only a league identifier reaches the exchange client. Manual prices and owned
stock affect this decision only. Monetary request values are decimal strings.
"""
from datetime import datetime, timezone
from decimal import Decimal, localcontext
import re
from threading import BoundedSemaphore

from .service import checked_state, integer, mapping, require, string

FIELDS = {"id", "state", "goals", "budget", "reserve", "unit", "prices", "inventory",
          "ssf", "objective", "minimum", "equal_sides", "steps", "max_states",
          "league", "snapshot", "mode", "double", "essences", "expendable"}
SOURCES = ("live", "manual")
ZERO = Decimal(0)


def amount(value, key, positive=False):
    require(type(value) in (str, int, float) and
            re.fullmatch(r"[0-9]{1,12}(?:[.][0-9]{1,12})?", str(value)),
            f"Enter a non-negative decimal for {key}.")
    value = Decimal(str(value))
    require(not positive or value > ZERO, f"{key} must be positive.")
    return value


def flag(value):
    require(type(value) is bool, "Expected true or false.")
    return value


def money(value):
    return format(value, "f")


def check_goals(groups, rows):
    require(type(groups) is list and 1 <= len(groups) <= 6, "Choose one to six required modifiers.")
    ids = {row["id"] for row in rows if row["source"] == "normal"}
    result = []
    for group in groups:
        require(type(group) is list and 1 <= len(group) <= 128, "Each target needs 1–128 accepted tiers.")
        require(all(type(v) is str and v in ids for v in group), "A target is outside the ordinary pool.")
        canonical = sorted(set(group))
        require(len(canonical) == len(group) and canonical not in result, "Duplicate target or tier.")
        result.append(canonical)
    return result


def validate_snapshot(book, league, expected=None):
    require(book.get("league")==league, "Prices belong to a different league.")
    require(not book.get("stale"), "Prices expired. Refresh the market.")
    expires = datetime.fromisoformat(book["expires_at"].replace("Z","+00:00"))
    require(expires.tzinfo is not None and expires > datetime.now(timezone.utc),
            "Prices expired. Refresh the market.")
    if expected is not None:
        require(book["id"]==expected, "The market changed. Refresh prices and review the new rates.")


def merge_routes(result, routes, objective, minimum):
    """Compare complete extra routes to the single-addition incumbent.

    Single-addition alternatives are abbreviated for display, so only the
    complete winning policy and independently evaluated routes can take first.
    """
    if not routes:
        return
    def rank(route):
        probability = -route["success"]
        spend = Decimal(route["expected"])
        first = (probability,spend) if objective=="chance" else (spend,probability)
        return first+(Decimal(route["maximum"]),bool(route.get("assumed")),
                      bool(route.get("destructive")),route["action"])

    current = result["best"]
    eligible = [r for r in routes if r["success"]>0 and r["success"]>=float(minimum)]
    if current:
        eligible.append(current)
    candidates = routes + result["alternatives"] + ([current] if current else [])
    if eligible:
        winner = min(eligible,key=rank)
        result["best"] = winner
        result["status"] = "partial" if result["truncated"] else "recommend"
        result["warnings"] = [w for w in result["warnings"] if not w.startswith("No funded qualifying")]
        result["rejected"] = [r for r in result["rejected"]
                              if r["code"] not in ("BELOW_MINIMUM","GOAL_CONFLICT")]
        candidates = [r for r in candidates if r is not winner]
    elif not any(r["code"]=="BELOW_MINIMUM" for r in result["rejected"]):
        result["rejected"].append(dict(code="BELOW_MINIMUM",action="Stop",
                                       reason="No searched route met the requested success floor."))
        if not result["truncated"]:
            result["status"]="stop"
    result["alternatives"] = sorted(candidates,key=rank)


class Advisor:
    def __init__(self, planner, market=None):
        if market is None:
            from .market import Market
            market = Market()
        self.app, self.market = planner, market
        self.capacity = BoundedSemaphore(2)
        self.comparisons = BoundedSemaphore(1)
        self.materials = {i["name"] for i in planner.items.values()
                          if planner.categories[i["category"]]["role"]=="currency"}

    def leagues(self):
        return self.market.leagues()

    def book(self, league, expected=None):
        require(string(league,100).strip(), "Select a league.")
        book = self.market.snapshot(league)
        validate_snapshot(book, league, expected)
        return book

    def quote(self, payload):
        request = mapping(payload)
        require(set(request)=={"league"}, "Supply one league ID.")
        book = self.book(request["league"])
        return {**book,"quotes":{name:{**quote,"icon":self.app.art.get(name,"")}
                                for name,quote in book["quotes"].items()}}

    def optimize(self, payload):
        with localcontext() as ctx:
            ctx.prec = 96
            request = dict(mapping(payload))
            if "comparison" not in request:
                return self._optimize(request)
            from .comparisons import compare
            options = mapping(request.pop("comparison"))
            require(self.comparisons.acquire(blocking=False), "Another comparison is running.")
            try:
                result = self._optimize(request, inspect_only=request.get("goals")==[])
                if result["market"]["mode"]=="live":
                    request["snapshot"] = result["market"]["id"]
                result["comparison"] = compare(self.app, self.optimize, request, result, options)
                if request.get("mode")=="live":
                    validate_snapshot(result["market"], request["league"])
                return result
            finally:
                self.comparisons.release()

    def mechanics(self, payload):
        """Review one current item with the same validated budget and quote set."""
        request = dict(mapping(payload))
        options = mapping(request.pop("settings",{}))
        with localcontext() as ctx:
            ctx.prec = 96
            return self._optimize(request,inspect_only=True,tuning=options)

    def _optimize(self, payload, inspect_only=False, tuning=None):
        from .optimizer import solve
        from .alternatives import alternatives
        from .pair import pair_routes
        request = mapping(payload)
        require(set(request)<=FIELDS,"Unknown optimization field.")
        data = self.app.item(request.get("id"))
        item, rows = data["item"],data["rows"]
        category = self.app.categories[item["category"]]
        state = checked_state(request.get("state"),item,category,rows)
        goals = [] if inspect_only and request.get("goals")==[] else check_goals(request.get("goals"), rows)
        expendable = request.get("expendable", [])
        removable = {m["id"] for m in state["mods"] if not m["keep"] and not m["fractured"]
                     and m["source"]!="unknown" and not any(m["id"] in g for g in goals)}
        require(type(expendable) is list and all(type(k) is str and k in removable for k in expendable)
                and len(set(expendable))==len(expendable)
                and (not expendable or state["rarity"]=="Rare" and goals),
                "Select only unprotected non-target modifiers on this rare item.")
        unit = request.get("unit","ex")
        require(unit in ("ex","div"),"Use ex or div for the budget and reserve.")
        budget = amount(request.get("budget"),"budget")
        reserve = amount(request.get("reserve",0),"reserve")
        require(reserve <= budget,"The reserve exceeds the budget.")
        mode = request.get("mode","manual")
        require(mode in SOURCES, "Choose live or manual pricing.")
        ssf = flag(request.get("ssf",False))
        require(not ssf or mode=="manual","Use offline inventory for SSF.")
        equal_sides = flag(request.get("equal_sides",False))
        double = flag(request.get("double",True))
        essences = flag(request.get("essences",False))
        objective = request.get("objective","chance")
        require(objective in ("chance","cheapest"),"Choose a supported objective.")
        minimum = amount(request.get("minimum",0),"minimum chance")
        require(minimum <= 1,"Minimum chance must be between 0 and 1.")
        steps = integer(request.get("steps",3),1,6,"Steps")
        limit = integer(request.get("max_states",2500),1,10000,"State limit")
        stock = mapping(request.get("inventory",{}))
        changes = mapping(request.get("prices",{}))
        require(len(stock)<=500 and len(changes)<=500,"Too many manual price or stock entries.")
        inventory = {string(k,140):integer(v,0,1000000,"Owned quantity") for k,v in stock.items()}
        overrides = {string(k,140):money(amount(v,k,True)) for k,v in changes.items()}
        require(Decimal(overrides.get("Exalted Orb","1"))==1,
                "An Exalted Orb defines the accounting unit.")
        require(not ssf or (not overrides and unit=="ex"),"SSF uses owned stock only.")
        if mode=="live":
            league = request.get("league")
            expected = request.get("snapshot")
            if expected is not None:
                require(string(expected).strip(),"Missing price reference.")
            book = self.book(league, expected)
            prices = {k:v["ex"] for k,v in book["quotes"].items()}
            meta = {k:book.get(k) for k in ("league","as_of","expires_at","id","sources","warnings")}
        else:
            require(not request.get("league") and not request.get("snapshot"),
                    "Manual prices cannot carry live market metadata.")
            prices, meta = {}, {"warnings":[]}
        require((set(inventory)|set(overrides)) <= self.materials|set(prices),
                "Unknown material. Use an exact catalogue or exchange name.")
        prices.update(overrides)
        prices["Exalted Orb"] = "1"
        div = prices.get("Divine Orb")
        if unit=="div":
            require(div, "A Divine Orb rate is required for a div budget.")
            rate = Decimal(str(div))
            require(rate.is_finite() and rate > 0, "Invalid Divine Orb rate.")
            budget, reserve = budget*rate, reserve*rate
        if ssf:
            budget = reserve = ZERO
        require(self.capacity.acquire(blocking=False),"Two searches are running. Try again shortly.")
        try:
            if tuning is not None:
                from .mechanics import inspect
                preview = inspect(category,item,state,rows,goals,prices,inventory,budget-reserve,
                                  ssf,expendable,steps,minimum,tuning)
                if mode=="live":
                    validate_snapshot(book,league)
                return dict(preview,spendable=money(budget-reserve),reserve=money(reserve),
                            market=dict(meta,mode=mode,ssf=ssf),item_id=item["id"],
                            patch=self.app.summary["patch"],profile=item["profile"])
            result = (dict(status="inspect", best=None, states=0, warnings=[], rejected=[],
                           alternatives=[], truncated=False, reserve=money(reserve)) if inspect_only else
                      solve(category,item,state,rows,goals,prices,money(budget),
                           reserve=money(reserve),objective=objective,minimum=money(minimum),
                           equal_sides=equal_sides,steps=steps,max_states=limit,
                           inventory=inventory,ssf=ssf))
            special = []
            if double and goals and result["status"]!="complete" and state["rarity"]=="Rare":
                pairs = pair_routes(category,item,state,rows,goals,prices,money(budget-reserve),
                                    inventory=inventory,ssf=ssf)
                if pairs:
                    result["warnings"].append("Greater Exaltation is modelled as two consecutive same-side rolls in one click. No action is possible between them.")
                    merge_routes(result,pairs,objective,minimum)
            if essences and goals and result["status"]!="complete" and state["rarity"]=="Magic":
                from .upgrade import upgrade_routes
                extra = upgrade_routes(category,item,state,rows,goals,prices,money(budget-reserve),
                                       inventory=inventory,ssf=ssf,objective=objective,
                                       minimum=money(minimum),steps=steps,max_states=limit,
                                       equal_sides=equal_sides,double=double)
                result["warnings"].extend(extra["warnings"])
                result["states"] += extra["states"]
                if extra["truncated"]:
                    result["truncated"] = True
                    result["status"] = "partial"
                merge_routes(result,extra["routes"],objective,minimum)
            if expendable and result["status"]!="complete":
                from .destructive import destructive_routes
                extra = destructive_routes(category,item,state,rows,goals,prices,money(budget-reserve),
                                           expendable=expendable,inventory=inventory,ssf=ssf,
                                           objective=objective,minimum=money(minimum),steps=steps,
                                           max_states=limit,equal_sides=equal_sides,double=double,
                                           essences=essences)
                result["warnings"].extend(extra["warnings"])
                result["rejected"].extend(extra["rejected"])
                result["missing"] = sorted(set(result.get("missing",[])) | set(extra.get("missing",[])))
                result["display_truncated"] = result.get("display_truncated",False) or extra.get("display_truncated",False)
                result["states"] += extra["states"]
                if extra["truncated"]:
                    result.update(status="partial",truncated=True)
                merge_routes(result,extra["routes"],objective,minimum)
            if goals and not ssf and result["status"]!="complete":
                special = alternatives(category,item,state,rows,goals,prices,money(budget-reserve),
                                       inventory=inventory)
        finally:
            self.capacity.release()
        if mode=="live":
            validate_snapshot(book, league)
        result["special"] = special
        result["warnings"] = [
            (w.replace("Ordinary single additions only. Existing modifiers are preserved.",
                       "Selected removals are included.") if expendable else
             w.replace("Ordinary single additions only.", "Rankings cover additive crafts."))
            for w in result["warnings"]]
        result["market"] = dict(meta,mode=mode,overrides=overrides,divine_ex=div,ssf=ssf)
        result["context"] = dict(schema=1,item_id=item["id"],goals=goals,unit="ex",
                                 spendable=money(budget-reserve),objective=objective,
                                 minimum=float(minimum),steps=steps,equal_sides=equal_sides,
                                 double=double,essences=essences,expendable=expendable,
                                 inventory=inventory,patch=self.app.summary["patch"],
                                 date=self.app.summary["date"],state=state,max_states=limit)
        return result
