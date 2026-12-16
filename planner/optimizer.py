"""Bounded search over keeper-safe ordinary additions to one owned PoE 2 item.

All goals are required. A goal accepts any one of its ordinary row IDs. The
search has no value threshold inside a row, no speculative removal, and no
implicit prior over prefix versus suffix. Every successor is an observed result.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext

from .rules import _Plan, GRADES, SIDES

ZERO = Decimal(0)
ONE = Decimal(1)
# A bounded frontier controls the cross product of independent child choices.
FRONTIER = 24
LIMIT = 240000
ORB = {grade + name for grade in GRADES for name in
       ('Exalted Orb','Orb of Augmentation','Orb of Transmutation','Regal Orb')}
OMEN = {'Omen of Sinistral Exaltation', 'Omen of Dextral Exaltation'}
MATERIALS = ORB | OMEN


def _amount(x, field, positive=False):
    if not isinstance(x, (str, int, float, Decimal)) or isinstance(x, bool) or len(str(x)) > 80:
        raise ValueError("Invalid " + field)
    try:
        value = Decimal(str(x))
    except InvalidOperation as exc:
        raise ValueError("Invalid " + field) from exc
    if (not value.is_finite() or value < 0 or (positive and value == 0)
            or value.as_tuple().exponent < -60 or value.adjusted() > 24):
        raise ValueError("Invalid " + field)
    return value


def _text(x):
    if x is None:
        return None
    return format(x.normalize(), 'f') if x else '0'


@dataclass(frozen=True, slots=True)
class _Draw:
    chance: Decimal
    row: str
    hit: int
    ids: tuple


@dataclass(frozen=True, slots=True)
class _Action:
    name: str
    rarity: str
    side: str
    materials: tuple
    bill: Decimal
    value: Decimal | None
    stock: tuple


@dataclass(frozen=True, slots=True)
class _Route:
    success: Decimal
    expected: Decimal
    maximum: Decimal
    value: Decimal | None
    action: _Action | None = None
    branches: tuple = ()
    assumed: bool = False


_DONE = _Route(ONE, ZERO, ZERO, ZERO)
_STOP = _Route(ZERO, ZERO, ZERO, ZERO)


def _rank(x):
    # Avoid false improvements when summing the same chance through many
    # disjoint intermediate outcomes. Keep every quoted decimal in the bill.
    return x.quantize(Decimal("1e-66"))


def _by_chance(route):
    return (-_rank(route.success), _rank(route.expected), route.maximum, route.assumed,
            route.action.name if route.action else "")


def _by_cost(route):
    return (_rank(route.expected), -_rank(route.success), route.maximum, route.assumed,
            route.action.name if route.action else "")


def _attach(route, draw, child):
    value = (None if route.value is None or child.value is None
             else route.value + draw.chance * child.value)
    return _Route(route.success + draw.chance * child.success,
                  route.expected + draw.chance * child.expected,
                  max(route.maximum, route.action.bill + child.maximum), value,
                  route.action, route.branches + ((draw, child),), route.assumed or child.assumed)


class _Search:
    def __init__(self, category, item, state, rows, goals, prices, budget, reserve,
                 objective, minimum, equal_sides, steps, max_states, inventory, ssf):
        self.category, self.item, self.rows = category, item, rows
        self.state = dict(state, floor=0, roll=None)
        self.ordinary = {r['id']:r for r in rows if r['source'] == 'normal'}
        self.budget, self.reserve = _amount(budget, 'budget'), _amount(reserve, 'reserve')
        self.minimum = _amount(minimum, 'minimum success')
        if self.minimum > 1 or self.reserve > self.budget:
            raise ValueError("Check the success threshold and reserve.")
        if objective not in ('chance','cheapest') or type(equal_sides) is not bool or type(ssf) is not bool:
            raise ValueError("Invalid optimization settings.")
        if type(steps) is not int or not 1 <= steps <= 6 or type(max_states) is not int or not 1 <= max_states <= 10000:
            raise ValueError("Use 1 to 6 additions and a state limit from 1 to 10000.")
        if not isinstance(goals, list) or not 1 <= len(goals) <= 6:
            raise ValueError("Select between one and six modifier goals.")
        self.mask = defaultdict(int)
        for i, goal in enumerate(goals):
            if not isinstance(goal, list) or not 1 <= len(goal) <= 128:
                raise ValueError("Each goal needs between 1 and 128 ordinary rows.")
            for key in goal:
                if not isinstance(key, str) or key not in self.ordinary:
                    raise ValueError("Choose ordinary modifiers from this exact item profile.")
                self.mask[key] |= 1 << i
        self.full = (1 << len(goals)) - 1
        self.targets = [(self.ordinary[key], mask) for key, mask in self.mask.items()]
        if not isinstance(prices, dict) or not isinstance(inventory, dict):
            raise ValueError("Prices and inventory must be objects.")
        for name, amount in inventory.items():
            if not isinstance(name, str) or type(amount) is not int or not 0 <= amount <= 10**9:
                raise ValueError("Inventory amounts must be nonnegative whole numbers.")
        self.stock = tuple(sorted((k,min(v,steps)) for k,v in inventory.items() if v and k in MATERIALS))
        self.prices = {name:_amount(value,'quote for '+name,True) for name,value in prices.items()
                       if name in MATERIALS and value is not None}
        # With no stock left, two rare-item balances allowing exactly the
        # same future bills have identical legal continuations. Canonicalize
        # these states even when a high-priced grade could exhaust the budget.
        rates = {self.prices[k] for k in self.prices if k.endswith("Exalted Orb")}
        omens = {ZERO} | {self.prices[k] for k in self.prices if k in OMEN}
        bills = {orb+omen for orb in rates for omen in omens}
        self.thresholds = [[ZERO]]
        for depth in range(steps):
            prev = self.thresholds[-1]
            self.thresholds.append(sorted(set(prev) | {x+y for x in prev for y in bills if x+y<=self.budget}))
        self.cap = max(self.prices.values(),default=ZERO) * 2
        self.objective, self.equal_sides, self.ssf = objective, equal_sides, ssf
        self.steps, self.max_states = steps, max_states
        self.memo, self.actions, self.base_pools, self.draws = {}, {}, {}, {}
        self.states = self.work = 0
        self.limits, self.missing, self.warnings = set(), set(), set()
        self.rejected, self.root_routes = {}, []
        self.display_truncated = False
        self.root = _Plan(category,item,self.state,rows)
        self.families = {k:frozenset(r['families']) for k,r in self.ordinary.items()}
        # Within this additive-only objective, the family union, side count and
        # achieved goals fully determine future outcomes. A tier's displayed
        # value has no bearing on future additions. Keep exact IDs for replay.
        self.representative = {}
        for r in self.ordinary.values():
            if r["level"] <= (state.get("level") or 0):
                self.representative.setdefault((r['side'], self.families[r['id']]), r['id'])

    def reject(self, name, code, reason):
        self.rejected.setdefault((code,name), dict(action=name,code=code,reason=reason))

    def conflict(self, have):
        """Detect mutually exclusive goals while respecting overlapping row IDs."""
        choices = {}
        for i in range(self.full.bit_length()):
            bit = 1 << i
            if have & bit:
                continue
            keys = {r['id'] for r,mask in self.targets if mask & bit
                    and r['level'] <= self.state['level'] and self.max_open[r['side']]
                    and not self.families[r['id']] & self.root.blocked}
            if not keys:
                return f"Goal {i+1} has no legal row. Check levels, existing families and open slots."
            for j,others in choices.items():
                if not keys & others and all(self.families[k] & self.families[o]
                                             for k in keys for o in others):
                    return f"Goals {j+1} and {i+1} require mutually exclusive families."
            choices[i] = keys
        return ""

    def possible(self, remaining, blocked, open_slots, total, steps):
        """Necessary conditions only. An overlapping ID can satisfy several goals."""
        if not remaining:
            return True
        if steps == 0 or total == 0:
            return False
        union = 0
        coverage = {s:0 for s in SIDES}
        overlaps = False
        for r, mask in self.targets:
            live = mask & remaining
            if (not live or not open_slots[r['side']] or r['level'] > self.state['level']
                    or self.families[r['id']] & blocked):
                continue
            union |= live
            coverage[r['side']] |= live
            overlaps |= bool(live & (live-1))
        if union != remaining:
            return False
        return overlaps or (remaining.bit_count() <= min(steps,total)
                            and (remaining & ~coverage['P']).bit_count() <= open_slots['S']
                            and (remaining & ~coverage['S']).bit_count() <= open_slots['P'])

    def pool(self, rarity, kind, floor):
        key = rarity, kind, floor
        if key not in self.base_pools:
            # The shared model decides level floors (including exceptions) on
            # the initial base. Later blocking removes an entire family tuple,
            # never some tiers inside it. Re-normalize on each surviving side.
            initial = dict(self.state, rarity=rarity, roll=kind, floor=floor)
            plan = _Plan(self.category,self.item,initial,self.rows)
            _, _, rolls, _ = plan.model()
            if any(r['eligible'] and r['reason'] for r in rolls):
                self.warnings.add("A grade uses the shared highest-legal-level family exception model.")
            self.base_pools[key] = [self.ordinary[r['id']] for r in rolls if r['eligible']]
        return self.base_pools[key]

    def outcomes(self, added, blocked, rarity, kind, floor, side):
        key = added, rarity, kind, floor, side
        if key in self.draws:
            return self.draws[key]
        if side == 'both':
            p, s = (self.outcomes(added,blocked,rarity,kind,floor,k) for k in SIDES)
            if not p or not s:
                return ()
            draws = [_Draw(d.chance/2,d.row,d.hit,d.ids) for d in p+s]
        else:
            eligible = [r for r in self.pool(rarity,kind,floor)
                        if r['side']==side and not self.families[r['id']] & blocked]
            if (not eligible or any(not r['weight'] or r['weight']<0 for r in eligible)
                    or all(r['weight']==1 for r in eligible)):
                return ()
            groups = defaultdict(list)
            total = sum(r['weight'] for r in eligible)
            for r in eligible:
                representative = self.representative[side,self.families[r['id']]]
                groups[representative,self.mask.get(r['id'],0)].append(r)
            draws = [_Draw(Decimal(sum(r['weight'] for r in rs))/total, representative, hit,
                           tuple(r['id'] for r in rs))
                     for (representative,hit),rs in groups.items()]
        draws.sort(key=lambda d:(-d.hit.bit_count(),-d.chance,d.row))
        self.draws[key] = tuple(draws)
        return self.draws[key]

    def options(self, rarity, added):
        key = rarity, added
        if key in self.actions:
            return self.actions[key]
        mods = self.state.get("mods",[]) + [self.ordinary[k] for k in added]
        plan = (_Plan(self.category,self.item,dict(self.state,rarity=rarity,mods=mods),self.rows)
                if added else self.root)
        plan.additions()
        actions = {a['id']:a for a in plan.actions}
        choices = []
        for action in plan.actions:
            kind = action["id"].split("_")[-1]
            if kind not in ("transmute", "augment", "regal", "exalt"):
                continue
            if action["status"] != "eligible":
                if not added:
                    self.reject(action["name"],"INELIGIBLE",action["reason"])
                continue
            target = "Magic" if kind in ("transmute","augment") else "Rare"
            _, slots, _ = plan._slots(target)
            sides = [s for s in SIDES if slots[s]]
            if len(sides)==1:
                choices.append((action,kind,target,sides[0],None))
            elif len(sides)==2:
                if kind == 'exalt':
                    for side in sides:
                        omen = actions["exalt_"+side]
                        if omen["status"]=="eligible":
                            choices.append((action,kind,target,side,omen['name']))
                if self.equal_sides:
                    choices.append((action,kind,target,'both',None))
                else:
                    self.reject(action['name']+" alone","UNKNOWN_SIDE",
                                "Both sides are open. Unrestricted side probabilities are unverified.")
        self.actions[key] = choices
        return choices

    def pay(self, orb, omen, target, side, stock, balance):
        name = ("Activate "+omen+", then use " if omen else "Use ")+orb
        owned = dict(stock)
        value = bill = ZERO
        materials = []
        needed = [omen,orb] if omen else [orb]
        missing = [k for k in needed if not owned.get(k) and k not in self.prices]
        if missing and not self.ssf:
            self.missing.update(missing)
            self.reject(name,"UNPRICED","Missing quote for "+" and ".join(missing)+".")
            return None
        for material in needed:
            price = self.prices.get(material)
            held = int(owned.get(material,0)>0)
            if held:
                owned[material] -= 1
            elif self.ssf:
                self.reject(name,"NO_STOCK","Missing owned "+material+". Purchases disabled.")
                return None
            else:
                bill += price
            value = None if price is None or value is None else value+price
            materials.append(dict(name=material,quantity=1,owned=held,
                                  ex=_text(ZERO if held else price),unit_ex=_text(price)))
        if bill > balance:
            self.reject(name,"UNFUNDED","A bill of "+_text(bill)+" ex exceeds a branch balance.")
            return None
        return _Action(name,target,side,tuple(materials),bill,value,tuple((k,v) for k,v in owned.items() if v))

    def frontier(self, routes, limit=FRONTIER):
        """Only compare continuations already funded under the same starting balance."""
        if self.objective == 'chance':
            return [min(routes,key=_by_chance)]
        best = []
        for r in sorted(routes,key=_by_cost):
            if not best or _rank(r.success) > _rank(best[-1].success):
                best.append(r)
        if len(best)>limit:
            self.limits.add('cost frontier')
            # Keep the cheapest positive policy as well as both endpoints.
            return [best[i] for i in sorted({1, *(round(j*(len(best)-1)/(limit-2))
                                                 for j in range(limit-1))})]
        return best

    def search(self, rarity, added, hit, stock, balance):
        if hit == self.full:
            return [_DONE]
        steps = self.steps - len(added)
        if not steps:
            return [_STOP]
        balance = min(balance,self.cap * steps)
        if rarity == 'Rare' and not stock:
            reachable = self.thresholds[steps]
            balance = reachable[bisect_right(reachable,balance)-1]
        key = rarity, added, hit, stock, balance
        if key in self.memo:
            return self.memo[key]
        if self.states >= self.max_states or self.work >= LIMIT:
            self.limits.add("state or expansion limit")
            return [_STOP]
        blocked = self.root.blocked.copy()
        open_slots = self.max_open.copy()
        for row in added:
            blocked.update(self.families[row])
            open_slots[self.ordinary[row]['side']] -= 1
        if not self.possible(self.full ^ hit, blocked, open_slots, self.max_total-len(added), steps):
            self.memo[key] = [_STOP]
            if not added:
                self.reject("Current item","GOAL_CONFLICT",
                            "Check required levels, blocked families, open slots and step limit.")
            return [_STOP]

        self.states += 1
        routes = [_STOP]
        # Evaluate the most promising direct attempts first so extra optional
        # scenarios cannot consume the entire search before the baseline.
        choices = []
        for action,kind,target,side,omen in self.options(rarity,added):
            move = self.pay(action['name'],omen,target,side,stock,balance)
            if not move:
                continue
            draws = self.outcomes(added,blocked,rarity,kind,action['floor'],side)
            if not draws:
                self.reject(move.name,"UNKNOWN_POOL","Eligible modifier weights are unavailable or unverified.")
                continue
            if steps==1 and not any(hit|d.hit == self.full for d in draws):
                continue
            progress = sum(d.chance for d in draws if d.hit & ~hit)
            choices.append((-progress,side=='both',move.bill,move,draws))
        for _,_,_,move,draws in sorted(choices,key=lambda v:v[:3]):
            target, side = move.rarity, move.side
            if self.work >= LIMIT and added:
                self.limits.add("state or expansion limit")
                break
            start = _Route(ZERO,move.bill,move.bill,move.value,move,(),side=='both')
            partial = [start]
            stop_on_miss = start
            def follow(d):
                return self.search(target,tuple(sorted(added+(d.row,))),hit|d.hit,
                                   move.stock,balance-move.bill)

            # At the root the minimum applies to the whole policy. For two
            # clicks each child's best roll bounds that branch's contribution.
            # Discard combinations that cannot meet the requested probability
            # even with all remaining branches at their individual maxima.
            # Do not apply a global floor to a conditional continuation.
            prune = not added and steps==2 and self.objective=="cheapest" and self.minimum>0
            if prune:
                batches = [follow(d) for d in draws]
                remaining = [ZERO]*(len(draws)+1)
                for j in reversed(range(len(draws))):
                    ceiling = max(c.success for c in batches[j])
                    remaining[j] = remaining[j+1]+draws[j].chance*ceiling
            for j,d in enumerate(draws):
                children = batches[j] if prune else follow(d)
                self.work += len(partial)*len(children)
                # If a limit was crossed this partial route still has complete
                # outcome mass. Unsearched successors stop without spending.
                combinations = [_attach(p,d,c) for p in partial for c in children]
                if prune:
                    viable = [r for r in combinations if _rank(r.success+remaining[j+1])>=self.minimum]
                    # Keep a diagnostic best-effort route for an infeasible floor.
                    combinations = viable or [min(combinations,key=_by_chance)]
                # A two-click root never feeds another Cartesian product.
                partial = self.frontier(combinations, FRONTIER*2 if prune else FRONTIER)
                if not added and self.objective == 'chance':
                    stop_on_miss = _attach(stop_on_miss,d,children[0] if d.hit & ~hit else _STOP)
            routes.extend(r for r in partial if r.success)
            if not added and self.objective == 'chance' and stop_on_miss.success and (
                    stop_on_miss.expected < partial[0].expected or stop_on_miss.success < partial[0].success):
                routes.append(stop_on_miss)

        if not added:
            self.root_routes = routes[1:]
            return routes
        result = self.frontier(routes)
        self.memo[key] = result
        return result

    def describe(self,ids,goals):
        if len(ids)==1:
            r = self.ordinary[ids[0]]
            return " · ".join(x for x in (r.get("name"),r.get("text")) if x) or ids[0]
        # A low-tier Dexterity roll can rule out the requested tier, while
        # another type of miss can leave a valid retry. Name those outcomes.
        families = sorted({re.sub(r'(?<=[a-z])(?=[A-Z])',' ',f)
                           for key in ids for f in self.families[key]})
        if len(families) <= 4:
            names = [self.ordinary[key].get('name') for key in ids]
            details = (" / ".join(names) if len(names)<=4 and all(names)
                       else str(len(ids))+" eligible rows")
            return ", ".join(families)+" · "+details
        if goals:
            return "Goal " + " + ".join(map(str,goals)) + " (" + str(len(ids)) + " matching rows)"
        return "Other results ("+str(len(ids))+" modifier rows)"

    def display(self, route, hit, summary=False):
        # Aggregate terminal results sharing a decision. Where subtrees diverge
        # retain each observed family as a separate branch. Large trees remain
        # in the calculation even if only the first decisions fit in the UI.
        a = route.action
        groups = {}
        for draw, child in route.branches:
            goals = tuple(i+1 for i in range(6) if (draw.hit & ~hit) >> i & 1)
            key = goals, id(child) if not summary else (child.action.name if child.action else bool(child.success))
            branch = groups.setdefault(key, [ZERO, [], child, draw.hit])
            branch[0] += draw.chance
            branch[1].extend(draw.ids)
        branches = []
        for (goals,_),(chance,ids,child,gained) in groups.items():
            continued = None
            if child.action and not summary:
                if self.nodes_left:
                    self.nodes_left -= 1
                    continued = self.display(child, hit|gained)
                else:
                    self.display_truncated = True
            branches.append(dict(chance=float(chance),ids=ids,goals=list(goals),
                                 outcome=self.describe(ids,goals),
                                 next=child.action.name if child.action else (
                                     "Stop — goals met" if child.success else "Stop and keep the result"),
                                 continuation=continued))
        retries = any(not d.hit & ~hit and c.action for d,c in route.branches)
        return dict(action=a.name, side=a.side, cost=_text(a.bill), materials=list(a.materials),
                    success=float(min(ONE,route.success)), expected=_text(route.expected),
                    maximum=_text(route.maximum), value=_text(route.value), branches=branches,
                    assumed=route.assumed, strategy="Continue on selected misses" if retries else "Stop on a first miss")

    def run(self):
        have = 0
        for m in self.state.get('mods',[]):
            have |= self.mask.get(m.get('id'),0)
        status = "unsupported"
        best = None
        alternatives = []
        root = self.root
        if root.uncertain or root.frozen or root.unique or root.total is None:
            self.reject("Current item","UNSUPPORTED",root.frozen or root.uncertain or
                        "No supported ordinary modification for this item.")
        elif have == self.full:
            status = "complete"
        elif self.state.get('bias'):
            self.reject("Current item","BIAS_ACTIVE","Clear the hypothetical catalyst bias before optimizing.")
        else:
            _,self.max_open,self.max_total = root._slots("Magic" if root.rare_gate else "Rare")
            if not self.max_total:
                self.reject("Current item","NO_SLOT","No open slot is reachable by ordinary additions.")
            elif conflict := self.conflict(have):
                self.reject("Current item","GOAL_CONFLICT",conflict)
            else:
                self.search(root.rarity,(),have,self.stock,self.budget-self.reserve)
            rank = _by_chance if self.objective=='chance' else _by_cost
            candidates = sorted(self.root_routes,key=rank)
            valid = [r for r in candidates if _rank(r.success) >= self.minimum]
            status = "stop"
            if valid:
                winner = valid[0]
                self.nodes_left = 56
                best = self.display(winner,have)
                status = "recommend"
                candidates = [r for r in candidates if r is not winner]
            elif candidates:
                self.reject("Stop","BELOW_MINIMUM","No searched route met the requested success floor.")
            elif (any(code in {"UNKNOWN_SIDE","UNKNOWN_POOL"} for code,_ in self.rejected)
                    and not any(code in {"UNFUNDED","NO_STOCK"} for code,_ in self.rejected)):
                status = "unsupported"
            if not valid:
                self.warnings.add("No funded qualifying route found within this model and search horizon.")
            if self.limits:
                status = "partial"
                self.warnings.add("Bounded search reached the " + ", ".join(sorted(self.limits))
                                  + ". Unsearched branches stop. No global optimum is claimed.")
            if self.display_truncated:
                self.warnings.add("Longer continuations are omitted from the display. Recalculate after each roll.")
            if candidates:
                # Include the opposite extreme even if several cheap policies
                # use the very same first currency.
                samples = []
                seen = set()
                for r in candidates:
                    if r.action.name not in seen:
                        samples.append(r)
                        seen.add(r.action.name)
                    if len(samples)==7:
                        break
                if len(samples) < 7:
                    chosen = {id(r) for r in samples}
                    samples += [r for r in candidates if id(r) not in chosen][:7-len(samples)]
                samples.sort(key=rank)
                opposite = min(candidates,key=_by_cost if self.objective=='chance' else _by_chance)
                if not any(x is opposite for x in samples):
                    samples.append(opposite)
                alternatives = [self.display(r,have,summary=True) for r in samples]
        if self.equal_sides:
            self.warnings.add("Hypothesis enabled. Unrestricted rolls use a 50/50 side split when both sides are open.")
        if self.stock:
            self.warnings.add("Owned stock is used first. Spend counts new purchases. Value includes owned materials where priced.")
        if self.objective == 'cheapest' and not self.minimum:
            self.warnings.add("No success floor specified. Lowest expected spending can favor a very small chance. Review the alternatives.")
        self.warnings.add("Ordinary single additions only. Existing modifiers are preserved. Odds use community weights and target whole rows.")
        return dict(status=status,best=best,alternatives=alternatives,states=self.states,steps=self.steps,
                    warnings=sorted(self.warnings),rejected=list(self.rejected.values()),missing=sorted(self.missing),
                    budget=_text(self.budget),reserve=_text(self.reserve),truncated=bool(self.limits),
                    display_truncated=self.display_truncated,objective=self.objective,minimum=float(self.minimum))


def solve(category, item, state, rows, goals, prices, budget, *, reserve='0', objective='chance',
          minimum=0, equal_sides=False, steps=3, max_states=2500, inventory=None, ssf=False):
    """Optimize an item normalized by service.checked_state. All costs in Exalted Orbs.

    Prices are exact decimal quotes by English currency name. The success floor
    is a fraction in [0, 1]. Goals are AND across lists and OR within each list.
    Only explicitly enabled equal_sides scenarios model unforced rolls.
    """
    with localcontext() as ctx:
        ctx.prec = 96
        engine = _Search(category,item,state,rows,goals,prices,budget,reserve,objective,minimum,
                         equal_sides,steps,max_states,{} if inventory is None else inventory,ssf)
        return engine.run()
