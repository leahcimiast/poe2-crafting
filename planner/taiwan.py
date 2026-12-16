"""Offline Traditional Chinese companion for the pinned PoE2DB catalogue.

Run python -m planner.taiwan --sources ../sources --taiwan reports/taiwan.
Use --fetch-missing only for a deliberate, rate-limited capture of public pages.
An untranslated field is empty and listed in meta.unresolved. Never substitute
English data, invent an affix, or send a user's item text to a translation API.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import gzip
from http.client import HTTPSConnection
import json
from pathlib import Path
import re
import time

from .catalog import (ANCHOR, COL, DB, GEM_GROUPS, HEADER, SECTIONS, UNCUT_ICONS,
                      Snapshot, card_data, load_catalog, plain, profile_data)

DATA = Path(__file__).parent / 'data' / 'taiwan.json.gz'
SOURCE = 'https://poe2db.tw/tw/'
LATIN = re.compile('[A-Za-z]')
SCHEMA = 1


def capture(pages, folder):
    """Fetch only missing catalogue pages. A challenge or rate limit stops the batch."""
    folder.mkdir(parents=True, exist_ok=True)
    connection = HTTPSConnection('poe2db.tw', timeout=30)
    try:
        for page in pages:
            if not re.fullmatch('[a-zA-Z0-9_-]+', page):
                raise ValueError('Unexpected source page')
            path = folder / (page + '.html')
            if path.exists():
                continue
            connection.request('GET', '/tw/' + page, headers={
                'User-Agent': 'PoE2CraftingPlanner/1.0 (manual catalogue build)',
                'Accept-Encoding': 'gzip'})
            response = connection.getresponse()
            raw = response.read(24 * 1024 * 1024)
            if response.getheader('Content-Encoding') == 'gzip':
                raw = gzip.decompress(raw)
            if response.status != 200 or b'<html lang="tw"' not in raw or b'</html>' not in raw:
                raise ValueError(f'{page}: invalid or truncated response ({response.status})')
            with path.open('xb') as f:
                f.write(raw)
            time.sleep(1.5)
    finally:
        connection.close()


def title(raw):
    return plain(raw.partition('<title>')[2].partition(' - ')[0])


def categories(tw, data):
    groups = re.findall(r'<div class="py-1 itemList"><ul>(.*?)</ul>', tw.get('Items'), re.S)
    names = {slug: plain(label) for group in groups
             for slug, label in ANCHOR.findall(group.replace('/tw/', '/us/'))}
    # The navigation leaves the meta gem heading in English. The gem tag itself
    # is rendered as 主要 on the traditional Chinese Meta_Skill_Gem table.
    names.update(Meta_Skill_Gem='主要技能寶石', Spirit_Gems='精魂寶石')
    for slug in ('Expedition_Logbook', 'Prosperos_Coin'):
        names[slug] = title(tw.get(slug))
    return {cat['id']: names[cat['id']] for cat in data['categories']}


def local(value):
    # Normalize client glossary markup and tier numerals, never transliterate
    # an English item, modifier or effect.
    value = re.sub(r'\[[A-Za-z_]+\|([^\]]+)\]', r'\1', value)
    value = re.sub(r'(?<=[\u3400-\u9fff ])(III|II|IV|I|V)$',
                   lambda m: {'I': 'Ⅰ', 'II': 'Ⅱ', 'III': 'Ⅲ', 'IV': 'Ⅳ', 'V': 'Ⅴ'}[m[0]], value)
    return '' if LATIN.search(value) else value.strip()


def detail(value):
    """Retain available localized lines even when a card mixes in internal data.

    These short generic labels are our UI translations of the remaining English
    headings on /tw/, not names of game objects. Never infer stats from an ID.
    """
    labels = {
        'Free': '免費', 'Cost: ': '費用：', 'Passive Skill': '被動技能',
        'Throw Time: ': '投擲時間：', ' Sec': ' 秒',
        'Detonation Type: Proximity': '引爆方式：接近時引爆',
        'Detonation Type: Manual': '引爆方式：手動引爆',
        'Wager Type': '押注類型',
    }
    translated = []
    partial = False
    for field in value.split(' · '):
        if not field:
            continue
        if LATIN.search(field):
            for source, target in labels.items():
                field = field.replace(source, target)
            field = re.sub(r'Has (\d+) (Augment|Jewel) Sockets? \(Hidden\)',
                           lambda m: f'有 {m[1]} 個' + ('增幅' if m[2] == 'Augment' else '珠寶') +
                           '插槽（隱藏）', field)
            # Item cards append internal stat keys in the same div as the
            # visible effect. Only remove a complete trailing internal field.
            visible = re.sub(r'(?<=\s)[a-z][a-z %+\d\[\],.-]*\[-?[\d,.-]+\]$', '', field)
            partial |= field != visible
            field = visible
        if rendered := local(field):
            translated.append(rendered)
        else:
            partial = True
    return ' · '.join(translated), partial


def verify_variant(slug, en, zh):
    """Distinguish same-link variants by their rolls and discriminating effects."""
    def numbers(s):
        return sorted(re.findall(r'\d+(?:\.\d+)?', s))
    if numbers(en.replace('are zero', 'are 0')) != numbers(zh):
        raise ValueError(f'{slug}: numeric variant mismatch')
    # These otherwise identical cards share the exact slug, icon and rolls.
    variants = {
        'Two-Stone_Ring': {'Fire': '火焰', 'Cold': '冰冷', 'Lightning': '閃電'},
        'Shrouded_Mail': {'Fire': '火焰', 'Cold': '冰冷', 'Lightning': '閃電'},
        'Shrine_Sceptre': {'Fire': '火焰', 'Ice': '冰霜', 'Lightning': '閃電', 'Impurity': '不淨'},
        'Parry': {'Sword': '劍'}, 'Decompose': {'Trigger': '觸發'},
        'Lightning_Bolt': {'Trigger': '觸發'}, 'Megalomaniac': {'Allocates': '配置'},
    }
    checks = variants.get(slug.removeprefix('Runeforged_'), {})
    for original, target in [*checks.items(), ('Raven-Touched', '渡鴉所觸')]:
        if en.count(original) != zh.count(target):
            raise ValueError(f'{slug}: untranslated or misplaced variant {original}')


def item_cards(page, raw, translated):
    """Use the same sections as the US build, excluding sidebars and unrelated cards.

    Verify both linked slug and exact catalogue icon for every single card.
    Repeated variants are checked separately below. Header labels can differ
    across locales, including two different Traditional Chinese relic headings.
    """
    label = page.replace('_', ' ')
    wanted = {'Gems Summary'} if page == 'Gem' else {
        SECTIONS.get(page, label + ' Item'), label + ' Unique'}
    localized = list(HEADER.finditer(translated))
    for index, header in enumerate(HEADER.finditer(raw)):
        if header[1] not in wanted:
            continue
        count = int(header[2])
        head = localized[index]
        if int(head[2]) != count:
            raise ValueError(f'{page}: card counts do not agree')
        def extract(source, h):
            body = source[h.end():].partition('<div class="tab-pane')[0]
            group = body.split(COL, count + 1)[1:count + 1]
            cards = []
            for c in group:
                d = card_data(c)
                if page == 'Gem' and (tier := re.search(r'<div>(階級: \d+)</div>', c)):
                    d['detail'] = ' · '.join(filter(None, (d['detail'], tier[1])))
                cards.append(d)
            return cards
        cards = extract(raw, header)
        matches = extract(translated, head)
        if len(cards) != count or len(matches) != count:
            raise ValueError(f'{page}: missing cards')
        variants = Counter((c['slug'], c['icon']) for c in cards)
        for src, dst in zip(cards, matches):
            if any(src[key] != dst[key] for key in ('slug', 'icon')):
                raise ValueError(f'{page}: mismatched card {src["slug"]} and {dst["slug"]}')
            if variants[src['slug'], src['icon']] > 1:
                verify_variant(src['slug'], src['detail'], dst['detail'])
            yield src, dst


def strongboxes(tw):
    # The two tables have different row counts between languages. Look up
    # ordinary chests by reviewed label, uniques by exact link and base.
    names = {
        "Blacksmith's Strongbox": '鐵匠的保險箱', "Armourer's Strongbox": '護甲鍛造師的保險箱',
        "Jeweller's Strongbox": '工匠的保險箱', "Researcher's Strongbox": '研究者的保險箱',
        "Cartographer's Strongbox": '製圖師的保險箱', 'Arcane Strongbox': '秘術保險箱',
        'Large Strongbox': '大型保險箱', 'Strongbox': '保險箱', 'Ornate Strongbox': '華麗的保險箱',
        'Abyssal Coffer Strongbox': '深淵保險箱', 'Abyssal Arsenal Strongbox': '深淵兵工保險箱',
        'Abyssal Armoury Strongbox': '深淵防具保險箱', 'Abyssal Cache Strongbox': '深淵密盒保險箱',
        'Abyssal Trove Strongbox': '深淵保險庫', 'Relic Vault': '遺產寶庫',
    }
    raw = tw.get('Strongbox')
    entries = {}
    for h in HEADER.finditer(raw):
        if h[1] not in ('保險箱', '傳奇 保險箱'):
            continue
        rows = re.findall(r'<tr><td>(.*?)</td></tr>', raw[h.end():].partition('</table>')[0], re.S)
        for line in rows:
            first, _, rest = re.split(r'(<br>|</td><td>)', line, maxsplit=1)
            link = re.search(r"href='/tw/([^']+)'", first)
            text = plain(first)
            if not link and text not in names.values():
                continue
            prefix, _, base = text.rpartition(' ')
            slug = link[1] if link else 'Strongbox'
            entries[slug, base] = dict(name=prefix or base, base=base, detail=plain(rest))
    return names, entries


def items(data, us, tw, missing):
    by_page = defaultdict(list)
    for item in data['items']:
        page = item['category']
        by_page['Gem' if page in GEM_GROUPS else page].append(item)
    labels, boxes = strongboxes(tw)
    bases = defaultdict(set)
    result = {}
    for page in sorted(by_page, key=lambda p: p == 'Vaal_Cultivation_Orb'):
        raw, translated = us.get(page), tw.get(page).replace('/tw/', '/us/')
        cards = {}
        if page not in ('Strongbox', 'Prosperos_Coin'):
            for a, b in item_cards(page, raw, translated):
                key = a['slug'], a['icon'], a['name'], a['detail']
                if key in cards and cards[key] != b:
                    raise ValueError(f'{page}: ambiguous card {key[0]}')
                cards[key] = b
        uncut = {k: plain(v) for k, v in ANCHOR.findall(translated) if k in UNCUT_ICONS}
        for item in by_page[page]:
            slug = item['source'].removeprefix(DB)
            if page == 'Strongbox':
                d = boxes[slug, labels[item['base']]]
            elif page == 'Prosperos_Coin':
                if 'Metadata/Items/AssassinCoins/' + item['variant'] not in translated:
                    raise ValueError('Missing coin variant')
                d = dict(name=title(translated), base=title(translated), detail='請查看普洛斯彼羅之刃。')
            elif slug in UNCUT_ICONS:
                d = dict(name=uncut[slug], base=uncut[slug], detail='未切割的寶石')
            else:
                d = cards[slug, item['icon'], item['name'], item['detail']].copy()
            if page == 'Vaal_Cultivation_Orb':
                choices = bases[item['name'], item['base']]
                d['base'] = next(iter(choices)) if len(choices) == 1 else ''
            elif item['rarity'] == 'Unique':
                bases[item['name'], item['base']].add(d['base'])
            record = {k: local(d[k]) for k in ('name', 'base')}
            record['detail'], partial = detail(d['detail'])
            if partial and record['detail']:
                missing['item_partial'].append(item['id'])
            for k, value in record.items():
                if not value and (item[k] or d[k]):
                    missing['item_' + k].append(item['id'])
            result[item['id']] = record
    return result


def raw_rows(raw):
    db, _ = json.JSONDecoder().raw_decode(raw.partition('new ModsView(')[2])
    for key, group in db.items():
        if isinstance(group, list):
            for r in group:
                if isinstance(r, dict) and 'str' in r:
                    yield key, r


def signature(row):
    # Mod family IDs, source pool, generation side, minimum level, roll weight,
    # spawn classes and tag arrays are language-neutral. The CDN hover hashes
    # are locale-specific, so cannot be used as primary keys across languages.
    key, r = row
    return (key, *(r.get(k) for k in ('Level', 'ModGenerationTypeID', 'ModFamilyList',
                                     'fossil_no', 'adds_no', 'spawn_no', 'DropChance')))


def verify_roll(en, zh):
    """A level/family match alone is insufficient if two tiers have different values."""
    numbers = lambda s: Counter(re.findall(r'\d+(?:\.\d+)?', s))
    original, translated = numbers(en), numbers(zh)
    # Common localized forms of "an additional", "every ...", "two", etc.
    if translated - original:
        for n, word in [('2', 'two'), ('4', 'four'), ('5', 'five'), ('8', 'eight')]:
            if word in en:
                original[n] += 1
        if (translated - original) == Counter({'1': 1}):
            original['1'] += 1
    if original != translated:
        # The published /tw/ wording of this effect omits the US duration.
        # Surface the discrepancy rather than presenting an incomplete roll.
        if en.startswith('Gain Guard equal to 10% of maximum Life for 4 seconds'):
            return False
        raise ValueError(f'Numeric mismatch in modifier: {en!r}, {zh!r}')
    return True


def modifiers(data, us, tw, missing, records):
    result, tags = {}, {}
    material = {i['name']: records[i['id']]['name'] for i in data['items'] if i['category'] == 'Augment'}
    seen = {}
    for page, pool in data['pools'].items():
        raw = us.get(page)
        if profile_data(raw, page)[0] != pool:
            raise ValueError(f'{page}: different US modifier snapshot')
        a = list(raw_rows(raw))
        b = list(raw_rows(tw.get(page)))
        if len(a) != len(b) or len(a) != len(pool):
            raise ValueError(f'{page}: row counts differ')
        for row, original, localized in zip(pool, a, b):
            if signature(original) != signature(localized):
                raise ValueError(f'{page}: structural mismatch {row["id"]}')
            src = localized[1]
            name, text = plain(src.get('Name')), plain(src['str'])
            if row['source'] == 'bonded' and material.get(row['name']) != name:
                raise ValueError(f'{page}: different rune variant {row["id"]}')
            # A repeated CDN link for the same modifier in several equipment
            # classes must yield the same translated name and effect.
            if hover := original[1].get('hover'):
                key = (hover, row['name'], row['text'])
                if seen.setdefault(key, (name, text)) != (name, text):
                    raise ValueError(f'{page}: conflicting translations {row["id"]}')
            visible = plain(re.sub(r'<span class="secondary">[^<]*?</span>', '', src['str']))
            rendered, _ = detail(visible)
            if not verify_roll(row['text'], text):
                rendered = ''
            if rendered and visible != text:
                missing['row_partial'].append(row['id'])
            record = dict(name=local(name), text=rendered)
            for k, value in record.items():
                if not value and row[k]:
                    missing['row_' + k].append(row['id'])
            result[row['id']] = record
            for span in src.get('mod_no') or []:
                tag = re.search('data-tag="([^"]+)"', span)
                label = local(plain(span))
                if tag and label:
                    if tags.setdefault(tag[1], label) != label:
                        raise ValueError(f'Conflicting tag {tag[1]}')
    return result, tags


def build_taiwan(data, us, tw):
    missing = defaultdict(list)
    labels = categories(tw, data)
    records = items(data, us, tw, missing)
    rows, tags = modifiers(data, us, tw, missing, records)
    if any(data['meta']['hashes'][page] != digest for page, digest in us.hashes.items()):
        raise ValueError('English source files changed since catalogue generation')
    if len(records) != data['meta']['items'] or len(rows) != data['meta']['modifiers']:
        raise ValueError('Unmatched entries')
    if any(LATIN.search(name) for name in labels.values()):
        raise ValueError('Untranslated category')
    meta = dict(schema=SCHEMA, patch=data['meta']['patch'], source=SOURCE + 'Items',
                items=len(records), modifiers=len(rows), unresolved=dict(missing),
                hashes=dict(sorted(tw.hashes.items())))
    return dict(meta=meta, categories=labels, tags=tags, items=records, rows=rows)


def load_taiwan(path=DATA):
    with gzip.open(path, 'rt', encoding='utf8') as f:
        data = json.load(f)
    if data['meta']['schema'] != SCHEMA:
        raise ValueError('Unknown Traditional Chinese catalogue schema')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', type=Path, required=True)
    parser.add_argument('--taiwan', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=DATA)
    parser.add_argument('--fetch-missing', action='store_true')
    args = parser.parse_args()
    data = load_catalog()
    if args.fetch_missing:
        capture(data['meta']['hashes'], args.taiwan)
    result = build_taiwan(data, Snapshot(args.sources), Snapshot(args.taiwan))
    encoded = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()
    args.output.write_bytes(gzip.compress(encoded, compresslevel=6, mtime=0))
    print('Unresolved fields', {k: len(v) for k, v in result['meta']['unresolved'].items()})


if __name__ == '__main__':
    main()
