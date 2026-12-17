"""Parse copied item text into an editable, conservative item state.

Headers give us occupied slots. Only a unique, compatible catalogue row can
supply a family and internal level. Text is always data, never a command.
"""

from functools import lru_cache
import re
import unicodedata


_CLASS = re.compile(r'^(?:Item Class|物品(?:類別|種類|分類|類型))\s*:\s*(.*)', re.I)
_RARITY = re.compile(r'^(?:Rarity|稀有度)\s*:\s*(.*)', re.I)
_LEVEL = re.compile(r'^(?:Item Level|物品等級)\s*:\s*(\d+)$', re.I)
_QUALITY = re.compile(r'^(?:Quality|品質)\s*(?:\(([^)]*)\))?\s*:\s*\+?(\d+)%', re.I)
_SOCKETS = re.compile(r'^(?:Sockets|插槽|鑲孔)\s*:\s*(.*)', re.I)
_DASH = re.compile(r'^-{3,}$')
_CJK = re.compile(r'[\u3400-\u9fff]')
_MARK = re.compile(r'\b(?:forge|blood)[ -]?mark(?:s|ed)?\b|熔爐標記|鍛造印記|鮮血(?:標記|印記)', re.I)
_TIER = re.compile(r'(?:Tier|階級|階層|等級|階)\s*:?\s*(\d+)', re.I)
_NAME = re.compile(r'["“「『]([^"”」』]+)["”」』]')
_RANGE = re.compile(r'(\d+(?:\.\d+)?)?\(\s*([+-]?\d+(?:\.\d+)?)\s*[-~]\s*([+-]?\d+(?:\.\d+)?)\s*\)|(\d+(?:\.\d+)?)')
_SUFFIX = re.compile(
    r'\s*\((implicit|enchant(?:ment)?|rune|augmented|crafted|fractured|desecrated|'
    r'固定|固有|附魔|符文|工藝|製作|破裂|分裂|褻瀆)\)$', re.I)
_RARITIES = {
    'normal': 'Normal', '一般': 'Normal', '普通': 'Normal', 'magic': 'Magic',
    '魔法': 'Magic', 'rare': 'Rare', '稀有': 'Rare', 'unique': 'Unique', '傳奇': 'Unique',
}
_FLAGS = {
    'corrupted': ('corrupted', '已汙染', '已污染', '已腐化', '腐化'),
    'mirrored': ('mirrored', '已複製', '複製品', '已鏡像', '鏡像'),
    'sanctified': ('sanctified', '已聖化', '已神聖化', '聖化'),
    'unidentified': ('unidentified', '未鑑定', '未辨識'),
    'pending': ('unrevealed', 'unrevealed modifier', 'desecrated (unrevealed)', '未揭露', '未揭露詞綴', '未揭示'),
    'revealed': ('reveal started', 'well of souls choices', '已揭露選項'),
}
_CLASSES = {
    '項鍊': 'Amulets', '護身符': 'Amulets', '戒指': 'Rings', '腰帶': 'Belts',
    '珠寶': 'Jewels', '手套': 'Gloves', '鞋子': 'Boots', '靴子': 'Boots', '長靴': 'Boots',
    '胸甲': 'Body_Armours', '頭盔': 'Helmets', '頭部': 'Helmets',
    '盾牌': 'Shields', '輕盾': 'Bucklers', '箭袋': 'Quivers', '焦點': 'Foci',
    '弓': 'Bows', '弩': 'Crossbows', '長杖': 'Staves', '法杖': 'Wands',
    '權杖': 'Sceptres', '單手錘': 'One_Hand_Maces', '雙手錘': 'Two_Hand_Maces',
    '單手劍': 'One_Hand_Swords', '雙手劍': 'Two_Hand_Swords', '匕首': 'Daggers',
    '單手斧': 'One_Hand_Axes', '雙手斧': 'Two_Hand_Axes', '長矛': 'Spears',
    '生命藥劑': 'Life_Flasks', '魔力藥劑': 'Mana_Flasks', '藥劑': 'Flasks',
    '護符': 'Charms', '技能寶石': 'Skill_Gems', '輔助寶石': 'Support_Gems',
    '通貨': 'Stackable_Currency', '可堆疊通貨': 'Stackable_Currency',
    '預兆': 'Omen', '換界石': 'Waystones', '遺物': 'Relics', '石板': 'Tablet',
    'omens': 'Omen', 'tablets': 'Tablet', 'augments': 'Augment', 'shields': 'Shields',
    'expedition logbooks': 'Expedition_Logbook', 'currency': 'Stackable_Currency',
}
_RELATED = {
    'Shields': {'Tower_Shields', 'Targes', 'Bucklers', 'Crest_Shields'},
    'Flasks': {'Life_Flasks', 'Mana_Flasks'},
    'Stackable_Currency': {'Omen', 'Essence', 'Catalysts', 'Splinter', 'Liquid_Emotions'},
    'Skill_Gems': {'Meta_Skill_Gem', 'Spirit_Gems'},
    'Support_Gems': {'Lineage_Supports'},
}
_ALIASES = {
    '月神項鍊': 'lunar amulet', '紅玉戒指': 'ruby ring', '藍玉戒指': 'sapphire ring',
    '黃玉戒指': 'topaz ring', '紅玉': 'ruby', '藍玉': 'sapphire', '翠綠': 'emerald',
    '崇高石': 'exalted orb', '神聖石': 'divine orb', '混沌石': 'chaos orb',
}
_STATS = {
    '敏捷': 'Dexterity', '智慧': 'Intelligence', '力量': 'Strength',
    '全能力': 'all Attributes', '所有能力': 'all Attributes', '最大生命': 'maximum Life',
    '最大魔力': 'maximum Mana', '最大能量護盾': 'maximum Energy Shield',
    '閃避值': 'Evasion Rating', '火焰抗性': 'Fire Resistance', '冰冷抗性': 'Cold Resistance',
    '閃電抗性': 'Lightning Resistance', '混沌抗性': 'Chaos Resistance',
    '全元素抗性': 'all Elemental Resistances', '閃電和混沌抗性': 'Lightning and Chaos Resistances',
}


def _clean(value):
    value = unicodedata.normalize('NFKC', value).translate(str.maketrans("–—−’", "---'"))
    return ' '.join(value.strip(' \t\\\ufeff').split())


def _identity(names, rarity, declared, catalog):
    """Use base text for rares and the unique name for uniques. Keep variants."""
    lookup = {}
    for category in catalog['categories']:
        for label in (category['id'].replace('_', ' '), category.get('label', ''), category.get('label_zh','')):
            if label:
                lookup[_clean(label).casefold()] = category['id']
    key = declared.casefold()
    category = lookup.get(key, _CLASSES.get(key, ''))
    allowed = {category} | _RELATED.get(category, set())
    if rarity == 'Unique':
        allowed.add('Unique_item')
    if not names:
        return category, []
    title = names[0] if rarity == 'Unique' else names[-1]
    title = title.casefold()
    if rarity == 'Magic':
        for alias, canonical in _ALIASES.items():
            if alias in title:
                title = title.replace(alias, ' ' + canonical + ' ')
                break
    title = _ALIASES.get(title, title).strip()
    base = names[-1].casefold()
    base = _ALIASES.get(base, base)
    options = []
    for item in catalog['items']:
        if category and item['category'] not in allowed:
            continue
        unique = item.get('rarity') == 'Unique'
        if (rarity == 'Unique' and not unique) or (unique and rarity and rarity != 'Unique'):
            continue
        if unique and len(names) > 1 and item.get('base') and base not in (
                _clean(item['base']).casefold(), _clean(item.get('base_zh','')).casefold()):
            continue
        labels = [item['name'], item.get('name_zh', ''), *item.get('aliases', [])]
        for label in labels:
            label = _clean(label).casefold()
            if not label or label not in title:
                continue
            exact = label == title
            generic = item['category'].replace('_', ' ').casefold().rstrip('s')
            if exact or (rarity == 'Magic' and label != generic and
                         (_CJK.search(label) or re.search(r"(?<!\w)" + re.escape(label) + r"(?!\w)", title))):
                options.append((exact, len(label), item))
                break
    if not options:
        return category, []
    best = max((exact, length) for exact, length, _ in options)
    return category, [item for exact, length, item in options if (exact, length) == best]


def _translate(text):
    if not _CJK.search(text):
        return text
    s = text.replace(' ', '')
    if m := re.fullmatch(r'(?:所有)?投射物技能(?:的)?等級(\+?\d+)', s):
        return f"+{m[1].lstrip('+')} to Level of all Projectile Skills"
    if m := re.fullmatch(r'(\+?\d+)(?:所有)?投射物技能(?:的)?等級', s):
        return f"+{m[1].lstrip('+')} to Level of all Projectile Skills"
    if m := re.fullmatch(r'增加(.+?%)(?:全域)?護甲(?:值)?、閃避(?:值)?(?:和|與)能量護盾', s):
        return m[1] + ' increased Global Armour, Evasion and Energy Shield'
    for zh, en in _STATS.items():
        if s.endswith(zh):
            num = s[:-len(zh)]
            if num.startswith('增加') and num.endswith('%'):
                return num[2:] + ' increased ' + en
            if num.startswith('+'):
                return num + ' to ' + en
    return text


def _signature(text):
    """Represent each stat by its wording and ordered numeric intervals."""
    values = []

    def slot(m):
        roll, low, high, fixed = m.groups()
        if fixed:
            low = high = fixed
        values.append((float(low), float(high), float(roll) if roll else None))
        return '#'

    text = _RANGE.sub(slot, _clean(text).casefold())
    return re.sub(r'[\s,;/|]+', '', text), tuple(values)


# Only cache public catalogue data. Player clipboard text stays request-local.
_row_signature = lru_cache(maxsize=16384)(_signature)


def _compatible(observed, reference):
    pattern, numbers = observed
    template, ranges = reference
    if pattern != template or len(numbers) != len(ranges):
        return False
    for (a, b, roll), (low, high, _) in zip(numbers, ranges):
        if roll is not None and not min(low, high) <= roll <= max(low, high):
            return False
        if roll is not None or a != b:
            if (a, b) != (low, high):
                return False
        elif not min(low, high) <= a <= max(low, high):
            return False
    return True


def _meta(header):
    h = header.casefold()
    side = ('P' if re.search(r'\bprefix\b|前綴', h) else
            'S' if re.search(r'\bsuffix\b|後綴', h) else '')
    return {
        'name': m[1] if (m := _NAME.search(header)) else '',
        'tier': int(t[1]) if (t := _TIER.search(header)) else None,
        'side': side, 'keep': False,
        'crafted': bool(re.search(r'\bcrafted\b|工藝|製作', h)),
        'fractured': bool(re.search(r'\bfractured\b|破裂|分裂', h)),
        'desecrated': bool(re.search(r'\bdesecrated\b|褻瀆', h)),
    }


def _resolve(header, lines, pool, number):
    meta = _meta(header)
    observed = _signature(' '.join(_translate(line) for line in lines))
    localized = _signature(' '.join(lines)) if any(_CJK.search(line) for line in lines) else None
    if not meta['side'] and header.startswith('{'):
        sources = set()
    elif meta['crafted']:
        sources = {'essence', 'perfect_essence', 'liquid', 'master'}
    elif meta['desecrated']:
        sources = {'normal', 'desecrated'}
    else:
        sources = {'normal'}
    choices = []
    for row in pool:
        if row['source'] not in sources or row['side'] not in ('P', 'S'):
            continue
        if meta['side'] and row['side'] != meta['side']:
            continue
        if (meta['name'] and not meta['crafted'] and not _CJK.search(meta['name'])
                and _clean(row['name']).casefold() != meta['name'].casefold()):
            continue
        if (_compatible(observed, _row_signature(row['text'])) or
                (localized and row.get('text_zh') and _compatible(localized, _row_signature(row['text_zh'])))):
            choices.append(row)
    meta.update(text='\n'.join(lines), header=header, candidates=[c['id'] for c in choices])
    if len(choices) == 1:
        row = choices[0]
        meta.update(id=row['id'], source=row['source'], name=meta['name'] or row['name'],
                    level=row['level'], families=list(row['families']), side=row['side'])
    else:
        meta.update(id=f'unresolved-{number}', source='unknown', level=None, families=[])
    return meta


def _adjustments(lines):
    result = {'P': 0, 'S': 0}
    for line in lines:
        for n, side in re.findall(r'([+-]\d+) (Prefix|Suffix) Modifiers? allowed\b', line, re.I):
            result[side[0].upper()] += int(n)
        for n, side in re.findall(r'([+-]\d+)\s*(?:個)?(前綴|後綴)詞綴上限', line):
            result['P' if side == '前綴' else 'S'] += int(n)
    return result


def _parse_blocks(lines, state, pool, unresolved):
    """Keep every advanced modifier header with its effect lines."""
    header, effects = '', []
    in_body = False
    header_seen = False

    def record(label, values):
        if re.search(r'^(?:\{\s*)?(?:implicit|固定|固有)', label, re.I):
            state['implicit'].extend(values)
            return
        if re.search(r'^(?:\{\s*)?(?:enchant|rune|socket|附魔|符文|插槽)', label, re.I):
            state['enchant'].extend(values)
            return
        block = ' '.join([label, *values])
        # Unrevealed Forgemarks resolve at the bench, never at the Well.
        if _MARK.search(block):
            state['flags'].append('marked')
            return
        if re.search('unrevealed|未揭露|未揭示', block, re.I):
            state['flags'].append('pending')
            side = _meta(label)['side']
            if side:
                state['pending_side'] = side
            return
        if not values:
            unresolved.append(label)
            return
        mod = _resolve(label, values, pool, len(state['mods']))
        if any(prior['id'] == mod['id'] for prior in state['mods']):
            mod.update(id=f"unresolved-{len(state['mods'])}", families=[], source='unknown', level=None)
        if mod['source'] == 'unknown':
            unresolved.append(' '.join([label, *values]).strip())
        state['mods'].append(mod)

    def flush():
        if header:
            record(header, effects)
        elif effects:
            # Without advanced headers a pair of displayed lines might be a
            # hybrid. Do not silently split that into two occupied slots.
            for value in effects:
                unresolved.append(value)

    for line in lines:
        if _DASH.match(line) or _LEVEL.match(line):
            flush()
            header, effects = '', []
            in_body = in_body or bool(_LEVEL.match(line))
        elif line.startswith('{') and line.endswith('}'):
            flush()
            header, effects = line, []
            in_body = header_seen = True
        elif header:
            effects.append(re.sub(r'\s*\(augmented\)$', '', line, flags=re.I))
        elif m := _SUFFIX.search(line):
            if m[1].casefold() != 'augmented':
                record(m[1], [line[:m.start()].strip()])
        elif in_body and state['rarity'] in ('Rare', 'Magic') and _MARK.search(line):
            record('', [line])
        elif in_body and not re.match(r'^(?:[a-zA-Z ]{1,24}|[\u3400-\u9fff]{1,12})\s*:', line):
            if re.search('unrevealed|未揭露|未揭示', line, re.I):
                record('', [line])
            elif state['rarity'] in ('Rare', 'Magic', 'Normal'):
                effects.append(line)
    flush()
    if (state['rarity'] in ('Rare', 'Magic') and not state['mods'] and not header_seen
            and not set(state['flags']).intersection(('pending', 'unidentified', 'marked')) and not unresolved):
        unresolved.append('No advanced explicit modifier headers detected.')


def parse_tooltip(text, catalog, item_id=None):
    """Resolve an advanced tooltip. A selected candidate can disambiguate variants."""
    if not isinstance(text, str) or not text.strip() or len(text) > 24000:
        raise ValueError('Enter one copied item, up to 24,000 characters.')
    lines = [line for raw in text.splitlines() if (line := _clean(raw))]
    if len(lines) > 256 or any(len(line) > 1200 for line in lines):
        raise ValueError('Paste one item with each property on its own line.')
    warnings, unresolved, flags, visible = [], [], [], []
    names, declared, rarity, rarity_label = [], '', '', ''
    level = None
    quality, quality_type, sockets = 0, '', ''
    first = True
    for line in lines:
        if m := _CLASS.match(line):
            if declared or not first:
                raise ValueError('Paste only one item at a time.')
            declared = m[1].strip()
        elif m := _RARITY.match(line):
            if rarity_label or not first:
                raise ValueError('Paste only one item at a time.')
            rarity_label = m[1].strip()
        elif m := _LEVEL.match(line):
            if level is not None:
                raise ValueError('Multiple item levels detected.')
            level = int(m[1])
            if not 1 <= level <= 100:
                raise ValueError('Item level must be between 1 and 100.')
            first = False
            visible.append(line)
        elif m := _QUALITY.match(line):
            quality_type, quality = m[1] or '', int(m[2])
            if quality > 100:
                raise ValueError('Invalid quality.')
        elif m := _SOCKETS.match(line):
            sockets = m[1]
        elif flag := next((flag for flag, labels in _FLAGS.items() if line.casefold() in labels), None):
            if not (flag == 'pending' and visible and _MARK.search(visible[-1])):
                flags.append(flag)
            if flag == 'pending' and visible and visible[-1].startswith('{'):
                visible.append(line)
        elif first and not (_DASH.match(line) or line.startswith('{') or ':' in line):
            names.append(line)
        else:
            first = False
            visible.append(line)

    rarity = _RARITIES.get(rarity_label.casefold(), '')
    category, options = _identity(names, rarity, declared, catalog)
    matches = [item['id'] for item in options]
    item = options[0] if len(options) == 1 else {}
    if item_id:
        item = next((i for i in catalog['items'] if i['id'] == item_id), None)
        if item is None or (matches and item_id not in matches):
            raise ValueError('Select a matching base variant.')
        if not matches:
            warnings.append('Using the manually selected base. Verify the original item and profile.')
            if category and item['category'] not in ({category} | _RELATED.get(category, set())):
                unresolved.append('The selected base conflicts with the copied item class.')
            if rarity and ((rarity == 'Unique') != (item.get('rarity') == 'Unique')):
                unresolved.append('The selected base conflicts with the copied rarity.')
    if not item:
        warnings.append('Choose the exact variant.' if matches else 'No exact item match. Select a catalogue entry.')
        unresolved.append(' / '.join(names) or declared or 'Missing base name')
    if declared and not category:
        warnings.append('Unrecognized item class. Check the base before continuing.')
        if not item_id:
            unresolved.append(declared)
    category = item.get('category', category)
    role = next((c.get('role') for c in catalog['categories'] if c['id'] == category), None)
    if item.get('status') in ('disabled', 'unresolved'):
        warnings.append('This base requires additional verification.')
        unresolved.append(item['name'])
    if not rarity and role not in ('currency', 'cosmetic', 'gem', 'special'):
        unresolved.append('Rarity')
    if level is None and role not in ('currency', 'cosmetic', 'gem', 'special'):
        warnings.append('Item level missing. The character requirement cannot substitute for it.')
    profile = item.get('profile') or ''
    state = dict(level=level, rarity=rarity, profile=profile, mods=[], flags=flags,
                 implicit=[], enchant=[], sockets=sockets, quality=quality,
                 quality_type=quality_type, adjust=_adjustments(visible))
    _parse_blocks(visible, state, catalog['pools'].get(profile, []), unresolved)
    if len(state['mods']) > 16:
        raise ValueError('Too many explicit modifiers. Check the pasted item.')
    if unresolved:
        flags.append('uncertain')
        warnings.append('Confirm unresolved fields with the advanced tooltip before crafting.')
    state['flags'] = list(dict.fromkeys(flags))
    return dict(item_id=item.get('id', ''), category=category, matches=matches,
                state=state, warnings=warnings, unresolved=unresolved)
