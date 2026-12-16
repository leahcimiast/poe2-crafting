"""Compile the shared PoE 2 catalogue from local PoE2DB US snapshots.

Rebuild with python -m planner.catalog --sources ../sources. No browser, game
client, private data, web requests or execution of page scripts is involved.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import html
import json
from pathlib import Path
import re
import tempfile
import time
import urllib.request
from urllib.parse import unquote

DATA = Path(__file__).parent / 'data' / 'catalog.json.gz'
DB = 'https://poe2db.tw/us/'
SCHEMA = 1
ARMOUR = ('Body_Armours', 'Helmets', 'Gloves', 'Boots')
WAYSTONES = ('Waystones_low_tier', 'Waystones_mid_tier', 'Waystones_top_tier')
EXTRA_PROFILES = (*WAYSTONES, 'Strongbox', 'Inscribed_Ultimatum', 'Relics')
ROLES = {
    "unique": "Unique_item Vaal_Cultivation_Orb",
    "gem": "Gem Skill_Gems Support_Gems Meta_Skill_Gem Spirit_Gems Lineage_Supports",
    "flask": "Flasks Life_Flasks Mana_Flasks",
    "charm": "Charms",
    "jewel": "Jewels",
    "relic": "Relics",
    "currency": "Stackable_Currency Augment Omen Incubators Liquid_Emotions Essence Splinter Catalysts",
    "encounter": ("Waystones Map_Fragments Misc_Map_Items Inscribed_Ultimatum Tablet "
                  "Trial_Coins Pinnacle_Keys Vault_Keys Expedition_Logbook Strongbox"),
    "cosmetic": "Hideout Hideout_Doodads",
    "special": "Prosperos_Coin",
    "equipment": ("Claws Daggers Wands One_Hand_Swords One_Hand_Axes One_Hand_Maces Sceptres "
                  "Spears Flails Bows Staves Two_Hand_Swords Two_Hand_Axes Two_Hand_Maces "
                  "Quarterstaves Crossbows Traps Talismans Quivers Tower_Shields Targes Bucklers "
                  "Crest_Shields Foci Gloves Boots Body_Armours Helmets Amulets Rings Belts"),
}
ROLE = {k: role for role, keys in ROLES.items() for k in keys.split()}
SECTIONS = {
    'Stackable_Currency': 'Stackable Currency Item', 'Catalysts': 'Catalyst Item',
    'Essence': 'Essence', 'Liquid_Emotions': 'Liquid Item', 'Hideout': 'Hideouts',
    'Hideout_Doodads': 'Hideout Doodads', 'Vaal_Cultivation_Orb': 'Cultivated Uniques',
}
GEM_GROUPS = ('Skill_Gems', 'Support_Gems', 'Spirit_Gems', 'Meta_Skill_Gem', 'Lineage_Supports')
INDEXES = ('Flasks', 'Unique_item', 'Gem')
UNRESOLVED = ('Misc_Map_Items', 'Prosperos_Coin', 'Expedition_Logbook')
# Refuse to advertise league availability for retired entries still present in
# the general category list. Owned legacy copies require a separate review.
LEGACY = {'Omen of ' + n: ver for ver, names in {
    '0.3.0': ['Greater Annulment', 'Sinistral Alchemy', 'Dextral Alchemy',
              'Sinistral Coronation', 'Dextral Coronation'],
    '0.4.0': ['Homogenising Coronation', 'Homogenising Exaltation'],
    '0.5.0': ['Corruption'],
}.items() for n in names}
HEADER = re.compile(r'<h5 class="card-header">\s*([^<>]+?) /(\d+)\s*</h5>')
ANCHOR = re.compile(r'<a\b[^>]*?href="(?:/us/)?([^"]+)"[^>]*>(.*?)</a>', re.S)
COL = '<div class="col">'
ICON_URL = re.compile(r'https://cdn\.poe2db\.tw/image/(?:[a-zA-Z0-9_-]+/)+(?:[a-zA-Z0-9_-]|%20)+\.webp')
GGG_ICON_URL = re.compile(r'https://web\.poecdn\.com/gen/image/[A-Za-z0-9_-]{32,512}/'
                          r'[a-f0-9]{10}/[A-Za-z0-9_-]{1,128}\.png')
# The gem index lists these three as text links. Pin the distinct itemboximage
# URLs verified at https://poe2db.tw/us/<slug> on 2026-12-17 for offline builds.
UNCUT_ICONS = {
    'Uncut_Skill_Gem': 'https://cdn.poe2db.tw/image/Art/2DItems/Gems/UncutSkillGem.webp',
    'Uncut_Spirit_Gem': 'https://cdn.poe2db.tw/image/Art/2DItems/Gems/UncutSkillGemBuff.webp',
    'Uncut_Support_Gem': 'https://cdn.poe2db.tw/image/Art/2DItems/Gems/UncutSupportGem.webp',
}


def icon_url(value):
    """Accept exact image references only. Never synthesize or download an asset."""
    if not isinstance(value, str) or not (ICON_URL.fullmatch(value) or GGG_ICON_URL.fullmatch(value)):
        return ''
    if re.search(r'placeholder|unknown|missingicon|noicon|/blank|/default\.webp', value, re.I):
        return ''
    return value


def card_icon(header, slug):
    # Only the dedicated icon before the matching item heading. Body images
    # are often skills, effects or crafting ingredients rather than the item.
    anchor = ANCHOR.search(header)
    if anchor and anchor[1] != slug:
        return ''
    images = re.findall(r'<img\b[^>]*?\ssrc="([^"]+)"', anchor[2] if anchor else header)
    return icon_url(images[0]) if len(images) == 1 else ''


def plain(s):
    s = re.sub(r'<(?:br\s*/?|/div|/p|/li)>', ' ', str(s or ''), flags=re.I)
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', '', s)).split())


def url(slug):
    """Keep anchors on the public source and reject unexpected links."""
    if not re.fullmatch(r"[a-zA-Z0-9_'.%()+,&~!-]+", slug):
        raise ValueError(f"Invalid source slug {slug!r}")
    return DB + slug


def identity(*keys):
    return hashlib.sha256(json.dumps(keys, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()[:20]


class Snapshot:
    def __init__(self, root, fetch_missing=False):
        self.root = Path(root)
        self.hashes = {}
        self.fetch_missing = fetch_missing

    def get(self, slug):
        if not re.fullmatch('[A-Za-z0-9_-]+', slug):
            raise ValueError('Unexpected page name')
        path = self.root / (slug + '.html')
        # The original capture was augmented with a separate category check.
        supplement = self.root / 'scope-check-20261217' / path.name
        if not path.exists() and supplement.is_file():
            path = supplement
        if not path.exists() and self.fetch_missing:
            # Explicit offline build option only. No automatic updates during play.
            req = urllib.request.Request(url(slug), headers={'User-Agent': 'PoE2CraftingPlanner/1.0 (manual catalogue build)'})
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read(24 * 1024 * 1024)
                if b'PoE2DB' not in data or b'</html>' not in data:
                    raise ValueError(f'{slug}: invalid or truncated source')
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(data)
            time.sleep(1.5)
        data = path.read_bytes()
        self.hashes[slug] = hashlib.sha256(data).hexdigest()
        return data.decode('utf-8-sig')


def profile_data(raw, profile):
    marker = 'new ModsView('
    if raw.count(marker) != 1:
        raise ValueError(f'{profile}: expected one calculator')
    db, _ = json.JSONDecoder().raw_decode(raw.partition(marker)[2])
    rows, used = [], Counter()
    for key, group in db.items():
        if not isinstance(group, list):
            continue
        for r in group:
            if not isinstance(r, dict) or 'str' not in r:
                continue
            weight = int(r['DropChance']) if key == 'normal' else None
            if weight is not None and weight < 0:
                raise ValueError(f'{profile}: negative ordinary weight')
            row = dict(source=key, name=plain(r.get('Name')), text=plain(r['str']),
                       level=int(r.get('Level') or 0), weight=weight,
                       side={'1': 'P', '2': 'S'}.get(str(r.get('ModGenerationTypeID')), ''),
                       families=r.get('ModFamilyList') or [], tags=r.get('fossil_no') or [])
            # Weight changes must not silently change a line's identity.
            code = identity(profile, key, row['side'], row['name'], row['level'],
                            row['families'], row['text'])
            used[code] += 1
            row['id'] = code if used[code] == 1 else f"{code}-{used[code]}"
            rows.append(row)
    weights = {row['weight'] for row in rows if row['source'] == 'normal'}
    if not weights:
        raise ValueError(f'{profile}: missing ordinary rows')
    quality = ('zero' if weights == {0} else 'unit' if weights == {1}
               else 'mixed' if len(weights) > 1 and min(weights) > 0 else 'unknown')
    return rows, quality


def sections(raw, title):
    """Yield only the requested named card groups, never unrelated sidebars."""
    for h in HEADER.finditer(raw):
        if h[1] == title:
            count = int(h[2])
            body = raw[h.end():].partition('<div class="tab-pane')[0]
            cards = body.split(COL, count + 1)[1:count + 1]
            if len(cards) != count:
                raise ValueError(f'{title}: expected {count} cards, found {len(cards)}')
            yield from cards


def card_data(card):
    header, _, body = card.partition('<div class="flex-grow-1 ms-2">')
    body = re.split(r'<(?:form|section|h5|script)\b|<div class="description"', body, maxsplit=1)[0]
    m = ANCHOR.search(body)
    if not m or not plain(m[2]):
        raise ValueError(f'Unrecognized card {plain(body)[:70]}')
    label = m[2]
    unique = re.search(r'class="uniqueName">(.*?)</span>', label, re.S)
    base = re.search(r'class="uniqueTypeLine">(.*?)</span>', label, re.S)
    name = plain(unique[1] if unique else label)
    tail = body[m.end():]
    # Item stats only. Avoid flavour text, images, editor tools and other unrelated content.
    fields = [plain(x) for x in re.findall(
        r'<div class="(?:property|requirements|implicitMod|explicitMod|bondedMod|default|gem_tags small)">(.*?)</div>',
        tail, re.S)]
    fields += [plain(x) for x in re.findall(r'<div>(Tier: [^<]+)</div>', tail)]
    fields += [plain(x) for x in re.findall(r'<div class="poe2 mutatedMod"><div>(.*?)</div>', tail, re.S)]
    fields = [s for s in fields if s]
    # Keep all stats. Long lists of granted skills may precede slot limits.
    if any('Modifier allowed' in x for x in fields):
        fields.sort(key=lambda x: x.startswith('Grants Skill:'))
    return dict(slug=m[1], name=name, base=plain(base[1]) if base else name,
                detail=' · '.join(fields), icon=card_icon(header, m[1]))


def armour_membership(page, raw):
    group = page.split('_str')[0].split('_dex')[0].split('_int')[0]
    title = {'Helmets': 'Helmet', 'Body_Armours': 'Body Armour'}.get(group, group)
    for card in sections(raw, title + ' BaseItem'):
        data = card_data(card)
        yield (group, data['slug'], data['detail'])


def profile_for(category, data, membership, profiles, bases):
    slug = data['slug']
    if category in ARMOUR:
        found = membership.get((category, slug, data['detail']), set())
        if not found:
            found = bases.get((category, data['base']), set())
        return next(iter(found)) if len(found) == 1 else ''
    if category in ('Jewels', 'Tablet', 'Relics'):
        page = data['base'].replace(' ', '_')
        return page if page in profiles else ''
    if category == 'Waystones':
        tier = re.search(r'Tier (\d+)', data['name'])
        if tier and 1 <= int(tier[1]) <= 15:
            return WAYSTONES[(int(tier[1]) - 1) // 5]
        return ''
    return category if category in profiles else ''


def gem_records(snapshot):
    """Reconcile the summary, skill filters and overlapping special gem groups."""
    memberships = defaultdict(list)
    for group in GEM_GROUPS:
        raw = snapshot.get(group)
        if group == 'Lineage_Supports':
            slugs = {card_data(x)['slug'] for x in sections(raw, 'lineage GemTags')}
        else:
            slugs = set(re.findall(r'<tr data-filters="[^"]*"><td><a [^>]*href="(?:/us/)?([^"]+)"', raw))
        if not slugs:
            raise ValueError(f'No membership found for {group}')
        for slug in sorted(slugs):
            memberships[slug].append(group)
    seen = set()
    summary = snapshot.get('Gem')
    for card in sections(summary, 'Gems Summary'):
        d = card_data(card)
        groups = memberships[d['slug']]
        seen.add(d['slug'])
        cat = groups[-1] if groups else 'Gem'
        yield cat, d, groups, 'available' if groups else 'unresolved'
    for slug in sorted(memberships.keys() - seen):
        groups = memberships[slug]
        name = unquote(slug).replace('_', ' ')
        yield groups[-1], dict(slug=slug, name=name, base=name, detail=''), groups, 'unresolved'
    for slug in sorted(set(re.findall(r'href="(?:/us/)?(Uncut_[a-zA-Z_]+)"', summary))):
        name = slug.replace('_', ' ')
        yield 'Gem', dict(slug=slug, name=name, base=name, detail='Uncut gem',
                          icon=UNCUT_ICONS.get(slug, '')), [], 'unresolved'


def strongbox_records(snapshot):
    raw = snapshot.get('Strongbox')
    for h in HEADER.finditer(raw):
        if h[1] not in ('Strongbox', 'Unique Strongbox'):
            continue
        unique = h[1] == 'Unique Strongbox'
        table = raw[h.end():].partition('</table>')[0]
        rows = re.findall(r'<tr><td>(.*?)</td></tr>', table, re.S)
        if len(rows) != int(h[2]):
            raise ValueError('Strongbox table layout changed')
        for row in rows:
            first, _, rest = re.split(r'(<br>|</td><td>)', row, maxsplit=1)
            slug = re.search(r"href='/us/([^']+)'", first)
            name = plain(first)
            # The parent table includes scenery, area rewards, empty rows and
            # quest props. Never attach the Strongbox pool to a random chest.
            if not unique and 'Strongbox' not in name:
                continue
            base = name
            if unique:
                found = re.search(r"(Blacksmith's|Armourer's|Jeweller's|Researcher's|Arcane|Large|Ornate) Strongbox$|Strongbox$|Relic Vault$", name)
                if found:
                    base = found[0]
                    name = name.removesuffix(base).strip()
            yield dict(slug=slug[1] if slug else 'Strongbox', name=name, base=base,
                       detail=plain(rest)[:300]), unique


def build_catalog(folder, date='2026-12-17', patch='1.0', fetch_missing=False):
    snap = Snapshot(folder, fetch_missing)
    index = snap.get('Items')
    nav = re.findall(r'<div class="py-1 itemList"><ul>(.*?)</ul>', index, re.S)
    names = list(dict.fromkeys(link for group in nav for link in
                              re.findall(r'href="(?:/us/)?([^"]+)"', group) if link != 'Items'))
    names.extend(('Expedition_Logbook', 'Prosperos_Coin'))
    if set(names) != set(ROLE):
        raise ValueError(f'Review new or removed catalogue roles: {set(names) ^ set(ROLE)}')
    disabled = set(re.findall(r'<a class="ItemClasses disabled[^"]*" href="([^"]+)"', index))
    tables = re.findall(r'href="(?:/us/)?([^"/]+)#ModifiersCalc"', snap.get('Modifiers'))
    pools, qualities = {}, {}
    membership = defaultdict(set)
    bases = defaultdict(set)
    for page in (*tables, *EXTRA_PROFILES):
        raw = snap.get(page)
        pools[page], qualities[page] = profile_data(raw, page)
        if page.startswith(tuple(k + '_' for k in ARMOUR)):
            for key in armour_membership(page, raw):
                membership[key].add(page)
    categories = {}
    groups = {'Jewels': ('Ruby', 'Emerald', 'Sapphire', 'Diamond'),
              'Relics': ('_Relic', 'Relics'), 'Tablet': ('_Tablet',),
              'Flasks': ('_Flasks',)}
    for k in names:
        profiles = [p for p in pools if p == k or p.startswith(k + '_')
                    or p.endswith(groups.get(k, ()))]
        status = ('disabled' if k in disabled else 'index' if k in INDEXES else
                  'unresolved' if k in UNRESOLVED else 'available')
        categories[k] = dict(id=k, label={"Prosperos_Coin": "Prospero's Coin",
                                          "Unique_item": "Unique items"}.get(k, k.replace('_', ' ')),
                             role=ROLE[k], status=status, source=url(k), profiles=profiles)
    records = []
    unique_bases = defaultdict(set)
    unique_index = snap.get('Unique_item')
    for section in ('Weapon Unique', 'Armour Unique', 'Other Unique'):
        for card in sections(unique_index, section):
            info = card_data(card)
            unique_bases[info['name']].add(info['base'])
    specialized = {}
    for k in ('Liquid_Emotions', 'Essence'):
        for card in sections(snap.get(k), SECTIONS[k]):
            item = card_data(card)
            specialized[item['slug'], item['detail']] = k
    shared = set()

    def add(cat, d, rarity='', variant='', status='', **extras):
        profile = profile_for(cat, d, membership, pools, bases)
        if not status:
            status = categories[cat]['status']
        if rarity == 'Normal' and not profile and status == 'available':
            status = 'unresolved'
        if 'Grasping Mail' in d['name'] and rarity == 'Normal':
            # Exceptional ring modifiers and catalyst eligibility.
            status, profile = 'unresolved', ''
        if d['name'].startswith('[DNT') or d['name'] in LEGACY:
            status = 'disabled'
        if d['name'] in LEGACY:
            extras['retired'] = url('Version_' + LEGACY[d['name']])
        if cat == 'Omen' and not d['detail']:
            status = 'unresolved'
        if rarity == 'Normal' and profile:
            bases[cat, d['base']].add(profile)
        code = identity(cat, d['slug'], d['base'], d['name'], rarity, variant)
        records.append(dict(id=code, category=cat, name=d['name'], base=d['base'],
                            profile=profile, variant=variant or profile.replace('_', ' '),
                            rarity=rarity, source=url(d['slug']), detail=d['detail'],
                            status=status, icon=d.get('icon', ''), **extras))

    for cat in names:
        if cat in INDEXES or cat in GEM_GROUPS or cat in ('Misc_Map_Items', 'Strongbox', 'Prosperos_Coin'):
            continue
        source = snap.get(cat)
        label = cat.replace('_', ' ')
        title = SECTIONS.get(cat, label + ' Item')
        target = bool(categories[cat]['profiles']) or cat == 'Expedition_Logbook'
        start = len(records)
        for card in sections(source, title):
            d = card_data(card)
            pair = d['slug'], d['detail']
            if cat == 'Stackable_Currency' and pair in specialized:
                shared.add(pair)
                continue
            if cat == 'Stackable_Currency' and d['slug'] == 'Crimson_Copper' and any(
                    i['category'] == cat and i['name'] == d['name'] and
                    i['detail'].endswith(d['detail']) for i in records):
                continue
            if cat == 'Vaal_Cultivation_Orb':
                choices = unique_bases.get(d['name'], set())
                d['base'] = next(iter(choices)) if len(choices) == 1 else ''
                add(cat, d, 'Unique', 'Cultivated')
            elif pair in shared:
                add(cat, d, groups=[cat, 'Stackable_Currency'])
            else:
                add(cat, d, 'Normal' if target else '')
        if start == len(records):
            raise ValueError(f'Missing section for {cat} ({title})')
        for card in sections(source, label + ' Unique'):
            add(cat, card_data(card), 'Unique')
    for cat, d, groups, status in gem_records(snap):
        add(cat, d, variant=categories[cat]['label'], groups=groups, status=status)
    for d, unique in strongbox_records(snap):
        add('Strongbox', d, 'Unique' if unique else '', status='unresolved')
    coin_page = snap.get('Prosperos_Coin')
    coins = sorted(set(re.findall('Metadata/Items/AssassinCoins/(AssassinCoin[0-9]+)', coin_page)))
    for coin in coins:
        section = coin_page.partition(f'<div id="ProsperosCoin{coin}"')[2].partition('<div id="')[0]
        images = re.findall(r'<div class="itemboximage">\s*<img\b[^>]*?\ssrc="([^"]+)"', section)
        icon = icon_url(images[0]) if len(images) == 1 else ''
        add('Prosperos_Coin', dict(slug='Prosperos_Coin', name="Prospero's Coin",
                                  base="Prospero's Coin", detail="Check Prospero's Blade.", icon=icon),
            variant=coin)
    # Preserve distinct same-name variants even when the source collapses
    # them to one link. Disambiguate by content before using a collision rank.
    aliases = Counter(i['id'] for i in records)
    used = Counter()
    for item in records:
        if aliases[item['id']] > 1:
            key = identity(item['id'], item['profile'], item['detail'])
            used[key] += 1
            item['id'] = key if used[key] == 1 else f"{key}-{used[key]}"
    represented = {(r['name'], r['base']) for r in records if r['rarity'] == 'Unique'
                   and r['category'] != 'Vaal_Cultivation_Orb'}
    missing = {(n, b) for n, variants in unique_bases.items() for b in variants} - represented
    if missing:
        raise ValueError(f'Unmapped unique records: {sorted(missing)[:10]}')
    counts = Counter(i['category'] for i in records)
    for k, c in categories.items():
        c['count'] = counts[k]
    meta = dict(schema=SCHEMA, patch=patch, date=date, source=DB+'Items',
                attribution='PoE2DB • Grinding Gear Games', disclaimer=DB+'General_disclaimer',
                weights=qualities, profiles=len(pools), categories=len(categories),
                ordinary=sum(r['source'] == 'normal' for rows in pools.values() for r in rows),
                modifiers=sum(map(len, pools.values())), items=len(records),
                icons=sum(bool(item['icon']) for item in records),
                hashes=dict(sorted(snap.hashes.items())))
    return dict(categories=list(categories.values()), pools=pools, items=records, meta=meta)


def load_catalog(path=DATA):
    with gzip.open(path, 'rt', encoding='utf8') as f:
        data = json.load(f)
    if data['meta']['schema'] != SCHEMA:
        raise ValueError('Unknown catalogue schema. Rebuild from the current importer.')
    if any(item.get('icon') != icon_url(item.get('icon')) for item in data['items']):
        raise ValueError('Missing or unsafe catalogue icon URL')
    return data


def write_catalog(data, path=DATA):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        temp = Path(td) / 'snapshot.gz'
        with temp.open('wb') as f:
            with gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0, compresslevel=6) as z:
                z.write(encoded)
        if load_catalog(temp) != data:
            raise ValueError('Snapshot round trip failed')
        temp.replace(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sources', type=Path, required=True)
    p.add_argument('--output', type=Path, default=DATA)
    p.add_argument('--date', help='Date of the supplied data (YYYY-MM-DD)')
    p.add_argument('--patch', help='Reviewed game rules version')
    p.add_argument('--fetch-missing', action='store_true',
                   help='Download absent public pages sequentially to the source folder')
    args = p.parse_args()
    if args.fetch_missing and not (args.date and args.patch):
        p.error('Provide --date and --patch for newly fetched snapshots')
    data = build_catalog(args.sources, args.date or '2026-12-17',
                         args.patch or '1.0', args.fetch_missing)
    write_catalog(data, args.output)
    print({k: data['meta'][k] for k in ('categories', 'profiles', 'items', 'modifiers', 'ordinary')})


if __name__ == '__main__':
    main()
