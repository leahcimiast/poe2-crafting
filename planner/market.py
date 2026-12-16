"""Read-only PoE 2 exchange snapshots. See https://poe.ninja/docs/api.

One on-demand collection per league per window, revalidated by ETag. The
snapshot time is when the API was checked, not when a particular trade settled.
Only the fixed league and exchange endpoints get requests. No item data,
character identity or build details are transmitted.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
import hashlib
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import tempfile
from threading import RLock
import time
from urllib.parse import urlencode


ROOT = "https://poe.ninja/poe2/api/economy/"
LEAGUES = ROOT + "leagues"
OVERVIEW = ROOT + "exchange/current/overview?"
TYPES = ("Currency", "Ritual", "Essences", "Abyss", "Breach", "Forgemarks",
         "Delirium", "Runes", "SoulCores", "Idols", "Expedition", "Verisium")
CACHE = Path(__file__).resolve().parents[1] / "reports" / "market-cache"
WINDOW = 900  # PoE 2 prices update about hourly. No polling.
MAX_BODY = 2 * 1024 * 1024
ETAG = re.compile(r"[\x21-\x7e]{1,192}")


def _iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _number(n):
    if type(n) not in (int, Decimal):
        raise ValueError("Missing exchange rate.")
    n = Decimal(n)
    if not n.is_finite() or not Decimal("1e-24") <= n <= 10**18:
        raise ValueError("Invalid exchange rate.")
    return n


def _string(n):
    return format(n.normalize(), "f")


def _object(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("Duplicate key in exchange response.")
        result[k] = v
    return result


def _decode(raw):
    try:
        return json.loads(raw, parse_float=Decimal, object_pairs_hook=_object)
    except (ValueError, ArithmeticError, RecursionError):
        raise ValueError("Invalid poe.ninja data.") from None


def _label(s):
    if not isinstance(s, str) or not 0 < len(s) <= 160 or not s.isprintable() or s != s.strip():
        raise ValueError("Invalid exchange label.")
    return s


def _leagues(data):
    if type(data) is not list or not data or len(data) > 100:
        raise ValueError("Missing poe.ninja league list.")
    ids = [_label(row["id"]) for row in data if isinstance(row, dict) and "id" in row]
    if len(set(ids)) != len(data):
        raise ValueError("Invalid or repeated league ID.")
    return ids


def _quotes(data, kind, url, seen):
    """Return name, quote pairs. Keep duplicates for the ambiguity check."""
    core = data["core"]
    primary = _label(core["primary"])
    rate = Decimal(1) if primary == "exalted" else _number(core["rates"]["exalted"])
    labels = {}
    for item in data["items"] + core.get("items", []):
        key, name = _label(item["id"]), _label(item["name"])
        if ((key == "exalted") != (name == "Exalted Orb")
                or (key == "divine") != (name == "Divine Orb")):
            raise ValueError("Unknown reference currency ID.")
        if labels.setdefault(key, name) != name:
            raise ValueError("Conflicting exchange item IDs.")
    lines = data["lines"]
    if not isinstance(lines, list) or not lines:
        raise ValueError("No active exchange prices.")
    results, dropped = [], 0
    for line in lines:
        try:
            key = _label(line["id"])
            name = labels[key]
            price = _number(line["primaryValue"])
            volume = line.get("volumePrimaryValue")
            if volume is not None:
                volume = float(_number(volume))
        except (TypeError, AttributeError, KeyError, ValueError):
            dropped += 1
            continue
        # The rounded Exalted line can be slightly off one after conversion.
        ex = Decimal(1) if key == "exalted" else price * rate
        if key == primary:
            ex = rate
        results.append((name, dict(ex=_string(ex), primary=primary, primary_value=_string(price),
                                    ex_per_primary=_string(rate), volume=volume,
                                    category=kind, source=url, as_of=seen)))
    if not results:
        raise ValueError("No valid exchange rows.")
    if kind == "Currency":
        # These are defined by the core, even when this feed omits its own
        # reference currencies from lines. Never extrapolate any other item.
        names = {name for name, _ in results}
        for key, name in (("exalted", "Exalted Orb"), ("divine", "Divine Orb")):
            if name in names or (key != primary and key != "exalted"):
                continue
            ex = rate if key == primary else Decimal(1)
            results.append((name, dict(ex=_string(ex), primary=primary, primary_value=_string(ex / rate),
                                       ex_per_primary=_string(rate), volume=None,
                                       category=kind, source=url, as_of=seen)))
    return results, dropped


def _delay(header, now):
    try:
        if header.isdigit():
            return int(header)
        return max(0, int(parsedate_to_datetime(header).timestamp() - now))
    except (ValueError, OverflowError, TypeError, OSError):
        return 0


def _agent():
    contact = os.environ.get("CRAFT_ATLAS_CONTACT", "")
    suffix = "; " + contact if re.fullmatch(r"[!-~]{1,160}", contact) else ""
    return "CraftAtlas/1.0 (PoE2 crafting planner" + suffix + ")"


class _Client:
    """Serial, fixed-host HTTPS. Reuse the connection within one collection."""
    def __init__(self):
        self.conn = HTTPSConnection("poe.ninja", timeout=4)

    def close(self):
        self.conn.close()

    def get(self, url, etag):
        headers = {"User-Agent": _agent(), "Accept": "application/json"}
        if ETAG.fullmatch(etag):
            headers["If-None-Match"] = etag
        self.conn.request("GET", url.removeprefix("https://poe.ninja"), headers=headers)
        with self.conn.getresponse() as r:
            meta = {k.lower(): v for k, v in r.getheaders()}
            body = r.read(MAX_BODY + 1)
            if len(body) > MAX_BODY:
                raise ValueError("Oversized poe.ninja response.")
            if r.status == 200 and "application/json" not in meta.get("content-type", "").lower():
                raise ValueError("Non-JSON response from poe.ninja.")
            return r.status, meta, body.decode("utf-8-sig") if r.status == 200 else ""


class Market:
    """A single instance serves the app's request threads and its local cache."""

    def __init__(self, *, client=_Client, clock=time.time, cache_dir=CACHE):
        self.client = client
        self.clock = clock
        self.folder = Path(cache_dir) if cache_dir else None
        self.lock = RLock()
        self.batches = {}
        self.retry_at = 0
        self.failures = 0

    def _read(self, key, urls):
        if key not in self.batches and self.folder:
            try:
                path = self.folder / (key + ".json")
                if path.stat().st_size > MAX_BODY * len(TYPES) * 2:
                    return {}
                d = json.loads(path.read_text(encoding="utf8"))
                if (isinstance(d, dict) and isinstance(d.get("docs"), dict)
                        and next(iter(urls)) in d["docs"] and d["docs"].keys() <= urls.keys()
                        and type(d.get("time")) is int and type(d.get("ttl")) is int
                        and 0 <= d["time"] <= self.clock() and 0 < d["ttl"] <= WINDOW
                        and isinstance(d.get("warnings"), list)
                        and all(type(w) is str for w in d["warnings"])
                        and all(type(doc) is dict and type(doc.get("etag")) is str and
                                type(doc.get("text")) is str and type(doc.get("seen")) is int and
                                d["time"] <= doc["seen"] <= self.clock()
                                for doc in d["docs"].values())):
                    self.batches[key] = d
            except (OSError, ValueError, RecursionError):
                pass
        return self.batches.get(key, {})

    def _save(self, key, batch):
        self.batches[key] = batch
        if not self.folder:
            return
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=self.folder) as td:
                tmp = Path(td) / "snapshot"
                tmp.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
                tmp.replace(self.folder / (key + ".json"))
        except OSError:
            pass  # Read-only checkout. In-process cache still works.

    def _backoff(self, delay=0):
        self.failures += 1
        self.retry_at = self.clock() + max(delay, min(900, 30 * 2**min(5, self.failures-1)))

    def _collect(self, urls):
        """A failed refresh cannot silently reuse expired rows or another league."""
        key = _hash(["exchange-v1", urls])
        old = self._read(key, urls)
        now = int(self.clock())
        if old and old["time"] <= now < old["time"] + old["ttl"]:
            return old
        if self.retry_at > now:
            raise ValueError(f"poe.ninja temporarily unavailable. Retry in {int(self.retry_at-now)+1} seconds.")
        batch = {"time": now, "ttl": WINDOW, "warnings": [], "docs": {}}
        client, store = self.client(), True
        try:
            for kind, url in urls.items():
                if self.clock() - now >= 14:
                    batch["warnings"].append("Market request time limit. Some categories are unavailable.")
                    break
                prev = old.get("docs", {}).get(kind, {})
                tag = prev.get("etag", "")
                try:
                    status, headers, text = client.get(url, tag)
                    if status == 304 and ETAG.fullmatch(tag):
                        text = prev["text"]
                    elif status != 200:
                        if status in (401, 403, 429, 503) or "retry-after" in headers:
                            self._backoff(_delay(headers.get("retry-after", ""), self.clock()))
                        raise ValueError(f"poe.ninja HTTP {status}.")
                    store &= "no-store" not in headers.get("cache-control", "").lower()
                    # The local pricing snapshot is immutable for WINDOW. On
                    # the next collection always validate, even after 304.
                    data = _decode(text)
                    if kind == "Leagues":
                        _leagues(data)
                    elif not isinstance(data, dict) or not {"core", "items", "lines"} <= data.keys():
                        raise ValueError("Unexpected exchange response format.")
                    new_tag = headers.get("etag", tag if status == 304 else "")
                    batch["docs"][kind] = {"etag": new_tag if ETAG.fullmatch(new_tag) else "",
                                           "text": text, "seen": int(self.clock())}
                except (HTTPException, OSError, ValueError) as exc:
                    if not isinstance(exc, ValueError):
                        self._backoff()
                    reason = str(exc) if isinstance(exc, ValueError) else "Cannot reach poe.ninja."
                    if not batch["docs"]:
                        if self.retry_at <= self.clock():
                            self._backoff()
                        raise ValueError(f"{kind} unavailable. {reason}") from None
                    batch["warnings"].append(f"{kind} unavailable. {reason}")
                    if self.retry_at > self.clock():
                        batch["warnings"].append("Paused remaining categories to respect the exchange service.")
                        break
        finally:
            client.close()
        if not batch["docs"]:
            raise ValueError("No prices returned by poe.ninja.")
        if not batch["warnings"]:
            self.failures = 0
        else:
            batch["ttl"] = 300
        if store:
            self._save(key, batch)
        return batch

    def leagues(self):
        with self.lock:
            batch = self._collect({"Leagues": LEAGUES})
            ids = _leagues(_decode(batch["docs"]["Leagues"]["text"]))
            return dict(leagues=ids, default=ids[0], source=LEAGUES,
                        as_of=_iso(batch["time"]), expires_at=_iso(batch["time"]+batch["ttl"]))

    def snapshot(self, league):
        with self.lock:
            if not isinstance(league, str) or not league or league not in self.leagues()["leagues"]:
                raise ValueError("Select an active poe.ninja PoE 2 economy league.")
            urls = {kind: OVERVIEW + urlencode({"league": league, "type": kind}) for kind in TYPES}
            batch = self._collect(urls)
            end = batch["time"] + batch["ttl"]
            if self.clock() >= end:
                raise ValueError("Exchange collection has expired. Refresh prices.")
            quotes, ambiguous, sources = {}, set(), {}
            warnings = list(batch["warnings"])
            for kind, url in urls.items():
                doc = batch["docs"].get(kind)
                if not doc:
                    if kind == "Currency":
                        raise ValueError("Currency overview is missing.")
                    continue
                try:
                    data = _decode(doc["text"])
                    if data.get("league", league) != league or data.get("type", kind) != kind:
                        raise ValueError("Exchange response does not match request.")
                    entries, dropped = _quotes(data, kind, url, _iso(doc["seen"]))
                except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError):
                    if kind == "Currency":
                        raise ValueError("Invalid currency overview or missing Exalted exchange rate.") from None
                    warnings.append(f"{kind} has no usable rates. Prices omitted.")
                    continue
                sources[kind] = url
                if dropped:
                    warnings.append(f"{kind} omitted {dropped} invalid or inactive price rows.")
                for name, quote in entries:
                    if name in quotes:
                        ambiguous.add(name)
                    quotes[name] = quote
            for name in ambiguous:
                del quotes[name]
            if ambiguous:
                warnings.append(f"Skipped {len(ambiguous)} duplicate exchange names.")
            if "Exalted Orb" not in quotes:
                raise ValueError("Ambiguous Exalted Orb reference rate.")
            result = dict(league=league, as_of=_iso(batch["time"]), expires_at=_iso(end),
                          stale=False, quotes=quotes, warnings=warnings, sources=sources)
            return dict(result, id=_hash(result)[:24])
