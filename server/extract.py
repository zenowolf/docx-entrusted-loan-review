import re

MONEY = {'合同金额', '价税合计', '申请金额', '放款金额'}
UNIT = {'亿': 100000000, '万': 10000, '元': 1}
PATS = [
 ('合同金额', [r'合同(?:总)?金额[^0-9\n]{0,12}([\d,，\.]+)\s*(亿|万|元)?']),
 ('借款人', [r'借款人\s*[:：]?\s*([^\s，,。;；]{2,40})']),
 ('委托人', [r'委托人\s*[:：]?\s*([^\s，,。;；]{2,40})']),
 ('用途', [r'(?:合同)?用途\s*[:：]?\s*([^\n]{2,40})']),
 ('发票号码', [r'发票号码\s*[:：]?\s*(\d{8,20})']),
 ('价税合计', [r'价税合计[^0-9\n]{0,12}([\d,，\.]+)\s*(亿|万|元)?']),
 ('销货方', [r'(?:销货方|销售方|收款方|收款人)\s*[:：]?\s*([^\s，,。;；]{2,40})']),
 ('购买方', [r'购买方\s*[:：]?\s*([^\s，,。;；]{2,40})']),
 ('品名', [r'(?:品名|货物名称|项目名称)\s*[:：]?\s*([^\n]{1,40})']),
 ('签订日', [r'(?:签订日期|签约日期|签署日期)\s*[:：]?\s*(\d{4}[-年/]\d{1,2}[-月/]\d{1,2})']),
 ('利率', [r'利率\s*[:：]?\s*([\d\.]+)\s*%']),
 ('受托支付比例', [r'受托支付(?:比例)?\s*[:：]?\s*([\d\.]+)\s*%']),
 ('期限', [r'期限\s*[:：]?\s*(\d{1,3})\s*(?:个月|月)']),
 ('申请金额', [r'(?:本次)?申请(?:金额|额)\s*[:：]?\s*([\d,，\.]+)\s*(亿|万|元)?']),
 ('放款金额', [r'(?:已发放|已放款|放款金额)[^0-9\n]{0,12}([\d,，\.]+)\s*(亿|万|元)?']),
]


def to_yuan(s, unit):
    s = (s or '').replace(',', '').replace('，', '')
    try:
        return int(round(float(s) * UNIT.get(unit or '', 1)))
    except Exception:
        return None


def line_of(text, pos):
    a = text.rfind('\n', 0, pos) + 1
    b = text.find('\n', pos)
    if b < 0:
        b = len(text)
    return text[a:b].strip()[:160]


def find_box(lines, raw):
    """在当页 OCR 行里找回命中行，返回像素框，供前台在原件上高亮。"""
    if not raw or not lines:
        return None
    for ln in lines:
        t = ln.get('t') or ''
        if raw in t or t.replace(' ', '') in raw.replace(' ', ''):
            return ln.get('b')
    return None


_CACHE = None


def _load():
    """字段规则优先读库（field_rules 表），库空或连不上用内置默认；换业务线只导规则。"""
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    rules = []
    try:
        import store
        with store.conn() as c:
            rows = c.execute('SELECT field, pattern FROM field_rules WHERE enabled=1 '
                             'ORDER BY sort, id').fetchall()
        order, by = [], {}
        for r in rows:
            f = r['field']
            if f not in by:
                by[f] = []
                order.append(f)
            by[f].append(r['pattern'])
        rules = [(f, by[f]) for f in order]
    except Exception:
        rules = []
    _CACHE = rules or list(PATS)
    return _CACHE


def reload():
    global _CACHE
    _CACHE = None
    return _load()


def extract(files):
    hits = {}
    pats_all = _load()
    for f in files:
        for item in f['pages']:
            pg, text, kind = item[0], item[1], item[2]
            lines = item[3] if len(item) > 3 else []
            if not text:
                continue
            for name, pats in pats_all:
                for p in pats:
                    for m in re.finditer(p, text):
                        if name in MONEY:
                            v = to_yuan(m.group(1), m.group(2) if m.lastindex and m.lastindex >= 2 else '')
                        else:
                            v = m.group(1).strip()
                        if v in (None, ''):
                            continue
                        if isinstance(v, str) and any(w in v for w in ('盖章', '签字', '签章', '、')):
                            continue
                        idx = text.count('\n', 0, m.start())
                        ln = lines[idx] if 0 <= idx < len(lines) else None
                        box = (ln.get('b') if ln else None) or find_box(lines, m.group(0))
                        hits.setdefault(name, []).append({
                            'v': v, 'raw': m.group(0), 'file': f['name'],
                            'fid': f['id'], 'page': pg, 'kind': kind,
                            'quote': line_of(text, m.start()),
                            'box': box})
    return hits


def first(h, k):
    a = h.get(k) or []
    return a[0]['v'] if a else None
