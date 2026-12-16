"""Evaluate finite, explicitly defined crafting policies. No game or network access."""
import argparse
from collections import defaultdict
import json
import math
import random
import re

import affixes
from market import listings, load_json, number, snapshot


def check_keys(obj, allowed):
    if not isinstance(obj, dict) or set(obj) - set(allowed.split()):
        raise ValueError(f"Unexpected fields in {obj!r}. Allowed: {allowed}")


def price(cost, rates):
    if isinstance(cost, dict):
        return sum(number(rates[k], True) * number(q, True) for k, q in cost.items())
    return number(cost)


def item_state(item):
    check_keys(item, "open level block")
    available = item["open"]
    if len(available) != 2 or any(type(v) is not int or not 0 <= v <= 3 for v in available):
        raise ValueError("Expected open prefix and suffix counts")
    if not isinstance(item["block"], list) or not all(isinstance(k, str) for k in item["block"]):
        raise ValueError("block must be a list of family names")
    return (*available, frozenset(item["block"]))


def roll_options(roll, rows, state, level):
    """Group only outcomes with identical next states. New families block later draws."""
    check_keys(roll, "side floor tag factor matches miss keep_best")
    p, s, blocked = state
    side = roll["side"]
    sides = [k for k, n in (("P", p), ("S", s)) if n and side in (k, "pooled")]
    if not sides:
        raise ValueError(f"Invalid side or no {side} slot left")
    tag, factor = roll.get("tag"), number(roll.get("factor", 1), True)
    floor = roll["floor"]
    if type(floor) is not int or type(level) is not int or not 0 <= floor <= level:
        raise ValueError("Check item level and floor")
    keep_best = roll.get("keep_best", False)
    if type(keep_best) is not bool or (side == "pooled" and tag):
        raise ValueError("Use a boolean keep_best and unbiased pooled draws")
    pool = [x for k in sides for x in affixes.eligible(rows, k, level, floor, blocked, tag, factor, keep_best)]
    patterns = [(re.compile(k, re.I), v) for k, v in roll["matches"].items()]
    weights = defaultdict(float)
    for row in pool:
        label = affixes.label_for(row)
        hits = [dest for pattern, dest in patterns if pattern.search(label)]
        if len(hits) > 1:
            raise ValueError(f"Overlapping outcome patterns for {label}")
        nxt = hits[0] if hits else roll["miss"]
        prefix = str(row["ModGenerationTypeID"]) == "1"
        after = (p - prefix, s - (not prefix), blocked.union(row["ModFamilyList"]))
        weights[nxt, after] += affixes.mass(row, tag, factor)
    total = sum(weights.values())
    return [(w / total, dest, after) for (dest, after), w in weights.items()]


def validate(nodes):
    graph = {}
    for name, node in nodes.items():
        check_keys(node, "cost next chances unknown roll end salvage_ex reset")
        kinds = [k for k in ("next", "chances", "unknown", "roll", "end") if k in node]
        if len(kinds) != 1:
            raise ValueError(f"{name} needs one transition or terminal")
        key = kinds[0]
        if "salvage_ex" in node and node.get("end") not in ("stop", "loss"):
            raise ValueError("Salvage requires stop or loss")
        if key == "end":
            if node[key] not in ("success", "stop", "loss"):
                raise ValueError("Invalid terminal")
            dest = []
        elif key == "next":
            dest = [node[key]]
        elif key == "roll":
            dest = [node[key]["miss"], *node[key]["matches"].values()]
        elif key == "unknown":
            dest = node[key]
            if not isinstance(dest, list) or len(set(dest)) < 2:
                raise ValueError("Unknown odds require at least two distinct branches")
        else:
            dest = list(node[key])
            if not math.isclose(sum(number(v) for v in node[key].values()), 1, rel_tol=0, abs_tol=1e-10):
                raise ValueError(f"{name} probabilities must sum to one")
        graph[name] = dest
    visited = set()

    def check(name, path):
        if name not in graph or name in path:
            raise ValueError(f"Unknown or cyclic node: {name}. Bound retries explicitly.")
        if name not in visited:
            for child in graph[name]:
                check(child, path | {name})
            visited.add(name)
    for name in graph:
        check(name, set())


def simulate(distribution, count, seed):
    rng = random.Random(seed)
    paths = list(distribution)
    samples = rng.choices(paths, weights=list(distribution.values()), k=count)
    spending = sorted(path[2] for path in samples)
    return {"trials": count, "seed": seed,
            "success": sum(x[1] == "success" for x in samples) / count,
            "median_spend_ex": spending[math.ceil(count * .5) - 1],
            "p90_spend_ex": spending[math.ceil(count * .9) - 1]}


def evaluate(nodes, start, rates, item, rows, budget, trials=0, seed=42):
    paths = defaultdict(float)
    transitions = defaultdict(float)
    attempts = 0
    state = item_state(item)
    bills, shortfalls = {}, []
    # Each interval is an exact expectation for known splits, or conservative
    # lower/upper bounds when the chance of a branch is unknown.
    def walk(name, state, spent, history, probability):
        nonlocal attempts
        attempts += 1
        if attempts > 200000:
            raise ValueError("Tree too large. Split at a verified checkpoint.")
        node = nodes[name]
        if "reset" in node:
            check_keys(node["reset"], "open block")
            state = item_state(node["reset"])
        history = history + (name,)
        if name not in bills:
            bills[name] = price(node.get("cost", 0), rates)
        cost = bills[name]
        if spent + cost > budget + 1e-8:
            terminal = "budget_stop"
            shortfalls.append(spent + cost)
        else:
            spent += cost
            terminal = node.get("end")
        if terminal:
            refund = 0 if terminal == "budget_stop" else number(node.get("salvage_ex", 0))
            paths[history, terminal, spent, refund] += probability
            values = (float(terminal == "success"), spent, spent - refund,
                      float(terminal == "loss"), float(terminal == "budget_stop"))
            return [(v, v) for v in values]
        unknown = "unknown" in node
        if unknown:
            branches = [(1, nxt, state) for nxt in node["unknown"]]
        elif "roll" in node:
            if not rows:
                raise ValueError("A roll requires a matching PoE2DB class page (--page)")
            branches = roll_options(node["roll"], rows, state, item["level"])
        else:
            chances = node["chances"] if "chances" in node else {node["next"]: 1}
            branches = [(v, k, state) for k, v in chances.items()]
        children = []
        for w, nxt, after in branches:
            if not w:
                continue
            mass = probability * w
            transitions[history, nxt] += mass
            children.append((w, walk(nxt, after, spent, history, mass)))
        results = []
        for i in range(len(children[0][1])):
            if unknown:
                results.append((min(x[i][0] for _, x in children), max(x[i][1] for _, x in children)))
            else:
                results.append(tuple(sum(w * x[i][j] for w, x in children) for j in (0, 1)))
        return results

    bounds = walk(start, state, 0, (), 1)
    known = not any("unknown" in nodes[k] for path, _, _, _ in paths for k in path)
    metrics = ["success", "spend_ex", "net_after_salvage_ex", "keeper_loss", "budget_stop"]
    result = {k: (lo if lo == hi else [lo, hi]) for k, (lo, hi) in zip(metrics, bounds)}
    # Group indistinguishable histories, even if different blocked families
    # led to them. Never normalize an unknown split or its descendants.
    totals = defaultdict(float)
    for (history, nxt), mass in transitions.items():
        totals[history] += mass
    result["steps"] = [
        {"history": h, "to": nxt, "conditional_probability":
         None if not totals[h] or any("unknown" in nodes[k] for k in h) else mass / totals[h]}
        for (h, nxt), mass in transitions.items()
    ]
    result.update(known_odds=known, step_prices_ex=bills, worst_spend_ex=max(k[2] for k in paths),
                  max_ex_to_blocked_step=max(shortfalls, default=None),
                  paths=[{"steps": h, "end": end, "spent_ex": spent, "salvage_ex": refund,
                          "probability": prob if known else None}
                         for (h, end, spent, refund), prob in paths.items()])
    if known:
        if not math.isclose(sum(paths.values()), 1):
            raise ValueError("Probability mass lost")
        if trials:
            result["simulation"] = simulate(paths, trials, seed)
    return result


def solve(config, rows=None, market=None, trials=0, seed=42):
    check_keys(config, "league patch budget_ex item prices_ex nodes routes trade repeat_base_ex assumptions")
    if not config["league"] or not config["patch"] or not config["assumptions"]:
        raise ValueError("State league, patch and assumptions")
    if type(trials) is not int or not 0 <= trials <= 1000000:
        raise ValueError("Trials must be between 0 and 1,000,000")
    if type(config["item"]["level"]) is not int or not 1 <= config["item"]["level"] <= 100:
        raise ValueError("Expected an item level from 1 to 100")
    nodes, starts = config["nodes"], config["routes"]
    validate(nodes)
    if not starts or not set(starts.values()) <= nodes.keys():
        raise ValueError("Check route starts")
    budget = number(config["budget_ex"])
    rates = dict(config.get("prices_ex", {}))
    sources = {}
    if market:
        needed = {key for node in nodes.values() if isinstance(node.get("cost"), dict)
                  for key in node["cost"]}
        needed.update(o["currency"] for o in config.get("trade", {}).get("offers", []))
        rates, sources = snapshot(market, config["league"], needed)
    if "Exalted Orb" in rates and rates["Exalted Orb"] != 1:
        raise ValueError("Prices must be in Exalted Orbs")
    trade = listings(config.get("trade"), config["league"], rates)
    ask = trade["cheapest_ex"] if trade else None
    report = {k: config[k] for k in ("league", "patch", "budget_ex", "assumptions")}
    report.update(trade=trade, snapshot_file_times_utc=sources, rates_ex=rates, routes={})
    eligible = []
    for name, start in starts.items():
        result = evaluate(nodes, start, rates, config["item"], rows, budget, trials, seed)
        report["routes"][name] = result
        if result["keeper_loss"] != 0 or result["budget_stop"] != 0:
            result["excluded"] = "Keeper risk or unfunded branch"
            continue
        if not result["known_odds"]:
            result["excluded"] = "Unknown chances. Compare ranges and branch costs."
            continue
        p = result["success"]
        if not p:
            result["excluded"] = "No success path"
            continue
        if "repeat_base_ex" in config:
            basis = number(config["repeat_base_ex"])
            net = result["net_after_salvage_ex"] + basis
            if net < 0:
                raise ValueError("Recheck salvage and repeat basis before modelling retries")
            result["repeat_break_even_ex"] = net / p
            if ask is not None:
                result["buy_minus_repeat_ex"] = ask - net / p
        eligible.append(name)
    plans = report["routes"]
    report["best_success_then_low_spend"] = min(
        eligible, key=lambda n: (-round(plans[n]["success"], 12), plans[n]["spend_ex"]), default=None)
    if "repeat_base_ex" in config:
        report["lowest_repeat_cost"] = min(
            eligible, key=lambda n: plans[n]["repeat_break_even_ex"], default=None)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("--page")
    parser.add_argument("--market")
    parser.add_argument("--trials", type=int, default=0)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        report = solve(load_json(args.plan), affixes.load(args.page) if args.page else None,
                       args.market, args.trials, args.seed)
        print(json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False))
    except (KeyError, OSError, ValueError, TypeError, re.error) as exc:
        parser.error(f"Invalid or missing plan input: {exc}")
