"""Private opt-in crafting observations, patch comparison and removal review."""
import argparse
import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import affixes
from market import load_json, number


def database(path, rows=None):
    """Store short structured observations only. Replaying a batch is idempotent."""
    if rows is None and not Path(path).is_file():
        raise ValueError("No existing journal")
    conn = sqlite3.connect(path)
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS observations (
                id TEXT PRIMARY KEY, patch TEXT, league TEXT, cohort TEXT,
                target TEXT, hit INTEGER, spent_ex REAL, observed TEXT)""")
            if rows is not None:
                if not isinstance(rows, list) or not rows:
                    raise ValueError("Expected a non-empty JSON list")
                for row in rows:
                    fields = ["id", "patch", "league", "cohort", "target"]
                    if set(row) != set(fields + ["hit", "spent_ex"]):
                        raise ValueError("Invalid observation fields")
                    values = tuple(row[k] for k in fields)
                    if not all(isinstance(v, str) and v.strip() and len(v) <= 256 for v in values):
                        raise ValueError("Use non-empty, short labels")
                    if type(row["hit"]) is not bool:
                        raise ValueError("Hit must be a boolean")
                    values += (int(row["hit"]), number(row["spent_ex"]))
                    old = conn.execute("SELECT * FROM observations WHERE id=?", (row["id"],)).fetchone()
                    if old and old[:-1] != values:
                        raise ValueError("Existing ID has different data. Choose a distinct ID.")
                    if not old:
                        conn.execute("INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)",
                                     (*values, datetime.now(timezone.utc).isoformat()))
            groups = conn.execute("""SELECT patch, league, cohort, target, COUNT(*), SUM(hit),
                SUM(spent_ex) FROM observations GROUP BY patch, league, cohort, target
                ORDER BY patch, league, cohort, target""")
            result = []
            for patch, league, cohort, target, n, hits, spend in groups:
                p, z = hits / n, 1.95996398454
                center = (p + z*z / (2*n)) / (1 + z*z/n)
                margin = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
                result.append(dict(patch=patch, league=league, cohort=cohort, target=target,
                                   trials=n, hits=hits, observed_rate=p, total_ex=spend,
                                   wilson_95=[max(0, center-margin), min(1, center+margin)]))
            return result
    finally:
        conn.close()


def normalized(data):
    result = {}
    for pool, rows in data.items():
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or "str" not in row or "ModFamilyList" not in row:
                continue
            key = row.get("Code") or (
                str(row.get("ModGenerationTypeID")) + "/" + ",".join(sorted(row["ModFamilyList"]))
                + "/" + affixes.plain(row.get("Name", "")))
            label = f"{pool}/{key}"
            value = {k: row.get(k) for k in ("Level", "DropChance", "ModGenerationTypeID", "reqlvl")}
            value.update(name=affixes.plain(row.get("Name", "")), effect=affixes.plain(row["str"]))
            for k in ("ModFamilyList", "fossil_no", "spawn_no", "adds_no"):
                value[k] = sorted(row.get(k) or [])
            result.setdefault(label, []).append(value)
    if not result:
        raise ValueError("No comparable modifier rows")
    for group in result.values():
        group.sort(key=lambda x: json.dumps(x, sort_keys=True))
    return result


def changes(before, after):
    old, new = normalized(before), normalized(after)
    return dict(removed=sorted(old.keys() - new.keys()), added=sorted(new.keys() - old.keys()),
                changed={k: {"before": old[k], "after": new[k]}
                         for k in sorted(old.keys() & new.keys()) if old[k] != new[k]})


def removal(item):
    """Audit candidates only, before spending. No claim of replacement legality."""
    if not isinstance(item, list) or not item:
        raise ValueError("Provide the complete explicit modifier list")
    ids = set()
    for x in item:
        if set(x) != {"name", "side", "level", "keep", "removable"}:
            raise ValueError("Expected name, side, level, keep, removable")
        if x["name"] in ids or not x["name"] or x["side"] not in ("P", "S"):
            raise ValueError("Use distinct modifier names and P or S")
        ids.add(x["name"])
        if type(x["keep"]) is not bool or type(x["removable"]) is not bool:
            raise ValueError("Use explicit boolean flags")
        if x["level"] is not None and (type(x["level"]) is not int or x["level"] < 1):
            raise ValueError("Invalid modifier level")
    def audit(lines):
        return {"candidates": [x["name"] for x in lines],
                "keepers_at_risk": [x["name"] for x in lines if x["keep"]],
                "sole_target": lines[0]["name"] if len(lines) == 1 else None}
    eligible = [x for x in item if x["removable"]]
    result = {s: audit([x for x in eligible if x["side"] == s]) for s in ("P", "S")}
    result["any"] = audit(eligible)
    if not eligible or any(x["level"] is None for x in eligible):
        result["lowest"] = None
    else:
        floor = min(x["level"] for x in eligible)
        result["lowest"] = audit([x for x in eligible if x["level"] == floor])
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="mode", required=True)
    journal = sub.add_parser("journal")
    journal.add_argument("database")
    journal.add_argument("--append")
    diff = sub.add_parser("diff")
    diff.add_argument("old")
    diff.add_argument("new")
    sub.add_parser("removal").add_argument("item")
    args = cli.parse_args()
    try:
        if args.mode == "journal":
            output = database(args.database, load_json(args.append) if args.append else None)
        elif args.mode == "diff":
            output = changes(affixes.table(args.old), affixes.table(args.new))
        else:
            output = removal(load_json(args.item))
        print(json.dumps(output, indent=2, allow_nan=False))
    except (TypeError, ValueError, KeyError, OSError, sqlite3.Error) as exc:
        cli.error(str(exc))
