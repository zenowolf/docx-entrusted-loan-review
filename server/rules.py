"""14 关引擎（v2）：按卡执行，判据在库里，不在代码里。

卡来源：skills 表 → config_json 覆盖 gatecards.CARDS 默认值。
换业务线 = 换卡包；调阈值 = 改 config，不发版。
"""
import datetime

import cfgstore
import gatecards
from extract import first

CARD_META = [
 ('S1', '合同字段抽取与证据坐标', '抽取与核验'), ('S2', '用款申请与提款计划', '抽取与核验'),
 ('S3', '交易合同与发票', '抽取与核验'), ('S4', '受托支付对象核验', '抽取与核验'),
 ('S5', '发票查验', '抽取与核验'), ('S6', '用途合规与禁泛词', '判定'),
 ('S7', '金额与方向', '判定'), ('S8', '日期与期限', '判定'),
 ('S9', '交易对手与关联方', '判定'), ('S10', '累计发放与限额', '判定'),
 ('S11', '差异清单', '治理与留痕'), ('S12', '结论与署名', '治理与留痕'),
 ('S13', '抽检与自优化回写', '治理与留痕'), ('S14', '例外与人工裁决包', '治理与留痕')]
CARDS = CARD_META
BAD = {'有限公', '限公司', '有限公司', '股份有限', '股份有限公司', '份有限', '股份有', '有限', '限公', '公司', '股份', '分行'}
MONEY = {'合同金额', '价税合计', '申请金额', '放款金额'}


def summ(v):
    if v is None:
        return '—'
    if v >= 100000000:
        return '%.2f 亿' % (v / 100000000)
    if v >= 10000:
        return '%.0f 万' % (v / 10000)
    return '%d 元' % v


def common(a, b):
    if not a or not b:
        return ''
    best = ''
    for i in range(len(a)):
        for j in range(i + 3, len(a) + 1):
            s = a[i:j]
            if s in b and len(s) > len(best) and s not in BAD:
                best = s
    return best


def ev(h, k, n=2):
    out = []
    for x in (h.get(k) or [])[:n]:
        out.append({'quote': x['raw'], 'line': x['quote'], 'file': x['file'],
                    'fid': x.get('fid'), 'page': x['page'], 'box': x.get('box')})
    return out


def _ctx(h, cfg):
    amt = first(h, '合同金额')
    ask = first(h, '申请金额')
    paid = first(h, '放款金额')
    if cfg.get('ask'):
        ask = int(cfg['ask'])
    if cfg.get('paid'):
        paid = int(cfg['paid'])
    return {'h': h, 'amt': amt, 'ask': ask, 'paid': paid,
            'invsum': sum(x['v'] for x in (h.get('价税合计') or []) if x['v']),
            'tol': int(cfg.get('tol') or 200000), 'pct': float(cfg.get('limitPct') or 100),
            'bor': first(h, '借款人'), 'seller': first(h, '销货方'),
            'buyer': first(h, '购买方'), 'use': first(h, '用途'),
            'day': first(h, '签订日'), 'term': first(h, '期限'),
            'verdict': None, 'res': {}}


def t_required(card, c):
    miss = [k for k in card['fields'] if not first(c['h'], k)]
    if miss:
        return 'warn', card['miss'].format(fields='、'.join(miss))
    return 'pass', card['ok']


def t_present(card, c):
    v = first(c['h'], card['field'])
    if v in (None, ''):
        return 'warn', card['miss']
    return 'pass', card['ok'].format(v=summ(v) if card['field'] in MONEY else v)


def t_sum_gap(card, c):
    s, b = c['invsum'], c['ask']
    if not b or not s:
        return 'warn', card['miss']
    gap = b - s
    if gap > c['tol']:
        return 'fail', card['fail'].format(s=summ(s), b=summ(b), gap=summ(gap))
    if gap > 0:
        return 'warn', card['warn'].format(s=summ(s), b=summ(b), gap=summ(gap))
    return 'pass', card['ok'].format(s=summ(s), b=summ(b), gap=summ(gap))


def t_equal(card, c):
    a, b = c['buyer'], c['bor']
    if a and b and a.strip() == b.strip():
        return 'pass', card['ok']
    if a and b:
        return 'warn', card['bad'].format(a=a, b=b)
    return 'warn', card['miss']


def t_count_note(card, c):
    n = len(c['h'].get(card['field']) or [])
    if not n:
        return 'warn', card['miss']
    return 'warn', card['ok'].format(n=n)


def t_forbid_generic(card, c):
    u = (c['use'] or '').strip()
    if not u:
        return 'warn', card['miss']
    g = ''.join(card['generic'])
    if u in card['generic'] or (len(u) <= 4 and all(ch in g for ch in u)):
        return 'warn', card['bad'].format(v=u)
    return 'pass', card['ok'].format(v=u)
def t_cmp(card, c):
    l, r = c['ask'], c['amt']
    if l is None or r is None:
        return 'warn', card['miss']
    hit = l > r if card.get('op', '>') == '>' else l < r
    st = card.get('bad', 'fail') if hit else 'pass'
    return st, card['ok'].format(l=summ(l), r=summ(r))


def t_both(card, c):
    vals = [{'签订日': c['day'], '期限': c['term']}.get(k) for k in card['fields']]
    if all(v not in (None, '') for v in vals):
        return 'pass', card['ok'].format(a=vals[0], b=vals[1])
    return 'warn', card['miss']


def t_common_seg(card, c):
    a, b = {'借款人': c['bor'], '销货方': c['seller']}.get(card['a']), \
        {'借款人': c['bor'], '销货方': c['seller']}.get(card['b'])
    seg = common(a or '', b or '')
    if seg:
        return 'warn', card['bad'].format(seg=seg)
    return 'pass', card['ok']


def t_cum_limit(card, c):
    amt, ask, paid = c['amt'], c['ask'], c['paid'] or 0
    if not amt or ask is None:
        return 'warn', card['miss']
    cum = paid + ask
    cap = int(amt * c['pct'] / 100.0)
    over = cum - cap
    if over > c['tol']:
        return 'fail', card['fail'].format(cum=summ(cum), cap=summ(cap), over=summ(over))
    if over > 0:
        return 'warn', card['warn'].format(cum=summ(cum), cap=summ(cap), over=summ(over))
    return 'pass', card['ok'].format(cum=summ(cum), cap=summ(cap), over=summ(over))


DERIVED = {'S11', 'S12', 'S13', 'S14'}


def t_diff(card, c):
    ids = [k for k, v in c['res'].items() if v['status'] in ('fail', 'warn') and k not in DERIVED]
    if ids:
        return 'warn', card['bad'].format(n=len(ids), ids='、'.join(ids))
    return 'pass', card['ok']


def t_verdict(card, c):
    hard = [k for k, v in c['res'].items() if v['status'] == 'fail']
    diffs = [k for k, v in c['res'].items() if v['status'] in ('fail', 'warn')]
    c['verdict'] = 'fail' if hard else ('warn' if diffs else 'pass')
    return 'pass', card[c['verdict']] + card.get('suffix', '')


def t_static(card, c):
    return card.get('status', 'na'), card.get('note', '')


def t_human(card, c):
    if c['verdict'] and c['verdict'] != 'pass':
        n = len([k for k, v in c['res'].items()
                 if v['status'] in ('fail', 'warn') and k not in DERIVED])
        return 'warn', card['bad'].format(n=n)
    return 'pass', card['ok']


TYPES = {'required': t_required, 'present': t_present, 'sum_gap': t_sum_gap,
         'equal': t_equal, 'count_note': t_count_note, 'forbid_generic': t_forbid_generic,
         'cmp': t_cmp, 'both': t_both, 'common_seg': t_common_seg, 'cum_limit': t_cum_limit,
         'diff': t_diff, 'verdict': t_verdict, 'static': t_static, 'human': t_human}


def _cards():
    want = dict((cid, (name, grp)) for cid, name, grp in CARD_META)
    out = []
    for s in cfgstore.list_skills():
        cfg = dict(gatecards.CARDS.get(s['id']) or {})
        cfg.update(s.get('config') or {})
        name, grp = want.get(s['id'], (s['name'], s['grp']))
        out.append({'id': s['id'], 'name': name, 'group': grp,
                    'enabled': s['enabled'], 'card': cfg})
    return out


def review(h, cfg=None):
    cfg = cfg or {}
    c = _ctx(h, cfg)
    stages = []
    for it in _cards():
        card = it['card']
        fn = TYPES.get(card.get('type'))
        if not fn:
            st, note = 'warn', '卡未定义判据类型：%s' % (card.get('type') or '空')
        else:
            try:
                st, note = fn(card, c)
            except Exception as e:
                st, note = 'warn', '卡执行失败：%s' % e
        r = {'status': st, 'note': note}
        c['res'][it['id']] = r
        stages.append({'id': it['id'], 'name': it['name'], 'group': it['group'],
                       'status': st, 'note': note,
                       'evidence': _ev(h, it['id'])})
    off = set(cfg.get('disabled') or [])
    for s in stages:
        if s['id'] in off:
            s['status'] = 'na'
            s['note'] = '后台已停用本关'
    return {'verdict': c['verdict'] or 'warn', 'stages': stages,
            'facts': {'合同金额': c['amt'], '申请金额': c['ask'], '已发放': c['paid'],
                      '发票合计': c['invsum'], '借款人': c['bor'],
                      '收款方': c['seller'], '用途': c['use']},
            'generatedAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}


_EVK = {'S1': ['合同金额', '借款人', '用途'], 'S2': ['申请金额'], 'S3': ['价税合计'],
        'S4': ['购买方', '借款人'], 'S5': ['发票号码'], 'S6': ['用途'],
        'S7': ['合同金额'], 'S8': ['签订日', '期限'], 'S9': ['借款人', '销货方'],
        'S10': ['放款金额', '合同金额']}


def _ev(h, cid):
    """每关要带的证据字段；一张卡可带多段。"""
    out = []
    for k in (_EVK.get(cid) or []):
        out.extend(ev(h, k, 3))
    return out
