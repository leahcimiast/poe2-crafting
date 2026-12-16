"""Conditional ordinary rolls and unweighted desecration candidates from PoE2DB."""
import argparse
import html
import json
import math
from pathlib import Path
import re


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', str(s)))


def table(path):
    raw = Path(path).read_text(encoding="utf-8-sig")
    if 'new ModsView(' not in raw:
        raise ValueError("Expected a cached PoE2DB calculator page, not a generated planner")
    data, _ = json.JSONDecoder().raw_decode(raw.split('new ModsView(', 1)[1])
    return data


def load(path):
    return table(path)['normal']


def label_for(x):
    return plain(x.get('Name','')) + ' | ' + plain(x['str']) + ' | ' + ','.join(x['ModFamilyList'])


def eligible(rows, side, level, floor, blocked, tag, factor, keep_best=False):
    if level < floor or not 1 <= level <= 100:
        raise ValueError("Illegal item level for selected floor")
    if not math.isfinite(factor) or factor < 1 or (factor != 1 and not tag):
        raise ValueError("A bias requires a tag and finite multiplier >= 1")
    known = {g for x in rows for g in x.get('ModFamilyList', [])}
    if not set(blocked) <= known:
        raise ValueError(f"Unrecognized blocked family {set(blocked)-known}")
    pool = [x for x in rows if str(x['ModGenerationTypeID']) == {'P':'1','S':'2'}[side]
            and int(x['Level']) <= level and not set(x['ModFamilyList']).intersection(blocked)]
    if not pool or any(not x['ModFamilyList'] for x in pool):
        raise ValueError("Empty pool or missing family data")
    above = [x for x in pool if int(x['Level']) >= floor]
    excluded = {tuple(x['ModFamilyList']) for x in pool} - {tuple(x['ModFamilyList']) for x in above}
    if excluded and keep_best:
        for family in sorted(excluded):
            options = [x for x in pool if tuple(x['ModFamilyList']) == family]
            highest = max(int(x['Level']) for x in options)
            above.extend(x for x in options if int(x['Level']) == highest)
    elif excluded:
        raise ValueError(f"Floor would eliminate {excluded}. Check the family exception before modelling.")
    if tag and not any(tag in x.get('fossil_no', []) for x in above):
        raise ValueError("No eligible row carries that tag")
    for x in above:
        weight = float(x.get('DropChance') or 0)
        if not math.isfinite(weight) or weight <= 0:
            raise ValueError("Missing or nonpositive ordinary weight")
    if all(float(x['DropChance']) == 1 for x in above):
        raise ValueError("All unit weights. Numerical odds unsupported.")
    return above


def mass(x, tag, factor):
    return float(x['DropChance']) * (factor if tag and tag in x.get('fossil_no', []) else 1)


def estimate(rows, side, level, floor, blocked, target, tag=None, factor=1):
    above = eligible(rows, side, level, floor, blocked, tag, factor)
    pattern = re.compile(target, re.I)
    total = success = 0
    hits = []
    for x in above:
        weight = mass(x, tag, factor)
        total += weight
        label = label_for(x)
        if pattern.search(label):
            success += weight
            hits.append([label, int(x['Level']), weight])
    return dict(eligible=len(above), matches=hits, hit_weight=success, total_weight=total,
                conditional_percent=round(100*success/total, 5),
                unit_weight_rows=sum(float(x['DropChance']) == 1 for x in above),
                assumption=f"One {side} addition, checked side open by caller, {tag or 'no tag'} x{factor}. Community weights, not server odds.")


def compare_pair(rows, side, level, floor, blocked, target, tag=None, factor=1):
    """Enumerate ordered pairs, renormalizing after excluding every shared family."""
    above = eligible(rows, side, level, floor, blocked, tag, factor)
    pattern = re.compile(target, re.I)
    flags = [int(bool(pattern.search(label_for(x)))) for x in above]
    groups = [set(x['ModFamilyList']) for x in above]
    rest = [[j for j,other in enumerate(groups) if not family & other] for family in groups]
    if any(not r for r in rest):
        raise ValueError('Cannot guarantee two legal draws from this pool')
    scenarios = {'unbiased': (1,1)}
    if factor != 1:
        scenarios.update(first_only=(factor,1), both=(factor,factor))
    out = {}
    for name, (f1,f2) in scenarios.items():
        w1 = [mass(x, tag, f1) for x in above]
        w2 = [mass(x, tag, f2) for x in above]
        start = sum(w1)
        prob = [0.,0.,0.]
        for i, candidates in enumerate(rest):
            denominator = sum(w2[j] for j in candidates)
            for j in candidates:
                prob[flags[i]+flags[j]] += w1[i]/start * w2[j]/denominator
        if not math.isclose(sum(prob), 1.0):
            raise ValueError("Invalid probability mass")
        out[name] = {k:round(100*v,5) for k,v in zip(
            ('neither','exactly_one','two_matching','at_least_one'), [*prob,prob[1]+prob[2]])}
    return dict(side=side, open_slots_required=2, tag=tag, assumed_factor=factor,
                target_rows=[label_for(x) for x,hit in zip(above,flags) if hit],
                unit_weight_rows=sum(float(x['DropChance'])==1 for x in above),
                percentages=out, assumption="Two same-side ordinary additions. Scenarios only. Two matches need distinct families.")


def lich_candidates(data, side, level, blocked, target, lich):
    if not 1 <= level <= 100:
        raise ValueError("Check item level")
    rows = data['desecrated']
    known = {g for key in ('normal','desecrated','essence','perfect_essence','bloodmark')
             for x in data.get(key,[]) for g in x.get('ModFamilyList',[])}
    if set(blocked)-known:
        raise ValueError(f"Unknown family {set(blocked)-known}")
    pattern = re.compile(target, re.I)
    available, conflicts = [], []
    for x in rows:
        if (str(x['ModGenerationTypeID']) != {'P':'1','S':'2'}[side] or
            int(x['Level']) > level or lich+'_mod' not in x.get('fossil_no',[])):
            continue
        if not x.get('ModFamilyList'):
            raise ValueError("Missing family data")
        label = label_for(x)
        (conflicts if set(x['ModFamilyList']).intersection(blocked) else available).append(label)
    return dict(eligible=available,blocked=conflicts,matching=[s for s in available if pattern.search(s)],
                warning="Exclusive entries only. No weights or reveal odds. Check bone, slot, level and Omen compatibility separately.")


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('page')
    p.add_argument('side', choices=['P','S'])
    p.add_argument('level', type=int)
    p.add_argument('target', help="Regex on name | effect | families, inspect the returned matches")
    p.add_argument('--floor', type=int, choices=[0,35,40,44,50,70], default=0)
    p.add_argument('--block', nargs='*', default=[])
    p.add_argument('--tag')
    p.add_argument('--factor', type=float, default=1)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--pair',action='store_true',help="Two open slots on the specified side, compare bias assumptions")
    mode.add_argument('--lich',choices=['amanamu','ulaman','kurgal'],help="List exclusive family candidates only")
    a = p.parse_args()
    try:
        if a.lich:
            if a.tag or a.factor!=1 or a.floor:
                p.error("Bias and floor options apply only to ordinary rolls")
            result=lich_candidates(table(a.page), a.side, a.level, a.block, a.target, a.lich)
        else:
            fn = compare_pair if a.pair else estimate
            result = fn(load(a.page), a.side, a.level, a.floor, a.block, a.target, a.tag, a.factor)
    except (OSError, KeyError, ValueError, re.error) as e:
        p.error(str(e))
    print(json.dumps(result, indent=2))
