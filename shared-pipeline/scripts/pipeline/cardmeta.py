"""Per-card display metadata shared by the HTML / MD / PDF builders."""
import json, re, os, html

MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                      'September', 'October', 'November', 'December'], 1)}


def meta(K):
    S = '/mnt/project-files/shared-zh'
    W = f'/mnt/project-files/{K}-zh/work'
    en = json.load(open(f'{S}/cards.json'))[K]
    zh = json.load(open(f'{S}/cards_zh.json'))[K]
    units = json.load(open(f'{W}/units.json'))
    date_zh = ''
    for u in units[:12]:
        t = html.unescape(re.sub(r'<[^>]+>', '', u['text']))
        m = re.search(r'(' + '|'.join(MONTHS) + r')\s+(\d{1,2}),\s+(\d{4})', t)
        if m:
            date_zh = f'{m.group(3)} 年 {MONTHS[m.group(1)]} 月 {m.group(2)} 日'
            break
    ex = json.load(open(f'{W}/excluded.json'))
    blocked = ex.get('blocked', [])
    user22 = os.path.exists(f'{W}/ret22/zh_2_2.json')
    pages = sorted({u['page'] for u in units if u['id'] in set(ex['excluded_2_2'])})
    span = f'原文第 {pages[0]}–{pages[-1]} 页' if pages else ''
    if not pages:  # 2.2 节和其他章节一样由 Claude 翻译，没有译注
        note22 = ''
    elif user22:
        note22 = (f'Claude 的安全机制不允许它翻译本节（2.2 节，{span}），因此本节译文由项目发起人另行翻译提供，'
                  '经脚本做格式与数字检查后排入，未经 Claude 阅读或审校。')
    else:
        note22 = (f'本节（2.2 节，{span}）涉及化学与生物风险评估，其内容会触发 Claude 的安全机制，Claude 无法翻译，'
                  '因此保留英文原文。')
    extra = (f'；另有 {len(blocked)} 处与化学和生物风险相关的零散段落出于同样原因'
             + ('一并由项目发起人翻译' if user22 else '保留英文')) if blocked else ''
    who = 'Claude' if K == 'opus56-sonnet56' else 'Claude Opus 5.5'
    about = (f'本文译自 Anthropic 公开发布的 <i>{html.escape(en)}</i>，由 {who} 翻译并经多轮交叉校对。'
             + ('' if not pages else
                '其中 2.2 节（化学与生物风险评估）的内容会触发 Claude 的安全机制，无法由 Claude 翻译，'
                + ('改由项目发起人另行翻译，未经 Claude 审校' if user22 else '暂保留英文原文') + extra + '。') +
             '译文力求与原文逐页对应；模型名、基准测试名、机构名及参考文献保留英文。如与原文有出入，以英文原版为准。')
    return dict(title_en=en, title_zh=zh, date_zh=date_zh, note22=note22, about=about, blocked=blocked,
                pages22=pages, user22=user22)


def merged_json(path, d):
    """path (optional) plus every d/*.json, merged: dict values that are dicts merge per key, lists concatenate."""
    import glob
    out = {}
    for f in ([path] if os.path.exists(path) else []) + sorted(glob.glob(f'{d}/*.json')):
        for k, v in json.load(open(f)).items():
            if isinstance(v, dict):
                out.setdefault(k, {}).update(v)
            elif isinstance(v, list):
                out.setdefault(k, []).extend(v)
            else:
                out[k] = v
    return out


def load_units(K, path=None):
    """units.json with the card's layout.json applied: {"units": {id: {field: value}}, "add": [unit, ...]}.
    Added units are placed in reading order after the unit named by their "after" field (or by page/y)."""
    W = f'/mnt/project-files/{K}-zh/work'
    units = json.load(open(path or f'{W}/units.json'))
    L = merged_json(f'{W}/layout.json', f'{W}/layout.d')
    L.setdefault('units', {}); L.setdefault('add', [])
    by = {u['id']: u for u in units}
    for uid, ch in L.get('units', {}).items():
        if uid in by:
            by[uid].update(ch)
    for a in L.get('add', []):
        a = dict(a); a.setdefault('lines', [a['bbox']]); a.setdefault('text', ''); a['added'] = True
        after = a.pop('after', None)
        if after in by:
            units.insert(units.index(by[after]) + 1, a)
        else:
            i = next((i for i, u in enumerate(units) if (u['page'], u['bbox'][1]) > (a['page'], a['bbox'][1])), len(units))
            units.insert(i, a)
        by[a['id']] = a
    return units


def fold_added_cells(units, zh):
    """HTML/MD only: a table cell added by a layout file (no table/row/col) is merged into the extracted cell it
    overlaps most; its Chinese is appended to that cell's (or replaces it when that cell has none)."""
    keep = []
    cells = [u for u in units if u['kind'] == 'cell' and 'table' in u]
    for u in units:
        if u['kind'] != 'cell' or 'table' in u:
            keep.append(u); continue
        def ov(c):
            a, b = c['bbox'], u['bbox']
            return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
        host = max((c for c in cells if c['page'] == u['page']), key=ov, default=None)
        t = zh.get(u['id'])
        if host is not None and ov(host) > 0 and t:
            h = zh.get(host['id'])
            zh[host['id']] = f'{h}<br>{t}' if h and h.strip() else t
    units[:] = keep
    # other added units (e.g. coloured tag chips) that sit inside an extracted unit become an inline label of it
    added = [u for u in units if u.get('added')]
    base = [u for u in units if not u.get('added') and u['kind'] not in ('image', 'cell')]
    drop = set()
    for u in added:
        t = zh.get(u['id'])
        b = u['bbox']; cy = (b[1] + b[3]) / 2
        hosts = [h for h in base if h['page'] == u['page'] and h['bbox'][1] - 2 <= cy <= h['bbox'][3] + 2
                 and h['bbox'][0] - 200 < b[0] < h['bbox'][2]]
        if not hosts or not t:
            continue
        h = min(hosts, key=lambda h: (h['bbox'][3] - h['bbox'][1]) * (h['bbox'][2] - h['bbox'][0]))
        if not zh.get(h['id']):
            continue
        first = (h.get('lines') or [h['bbox']])[0]
        lab = f'〔{t}〕'
        zh[h['id']] = (lab + ' ' + (zh.get(h['id']) or '')) if cy <= first[3] + 1 else ((zh.get(h['id']) or '') + ' ' + lab)
        drop.add(u['id'])
    units[:] = [u for u in units if u['id'] not in drop]
