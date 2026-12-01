import datetime
from extract import first
CARDS = [('S1','合同字段抽取与证据坐标','抽取与核验'),('S2','用款申请与提款计划','抽取与核验'),
 ('S3','交易合同与发票','抽取与核验'),('S4','受托支付对象核验','抽取与核验'),
 ('S5','发票查验','抽取与核验'),('S6','用途合规与禁泛词','判定'),('S7','金额与方向','判定'),
 ('S8','日期与期限','判定'),('S9','交易对手与关联方','判定'),('S10','累计发放与限额','判定'),
 ('S11','差异清单','治理与留痕'),('S12','结论与署名','治理与留痕'),
 ('S13','抽检与自优化回写','治理与留痕'),('S14','例外与人工裁决包','治理与留痕')]
BAD = {'有限公','限公司','有限公司','股份有限','股份有限公司','份有限','股份有','有限','限公','公司','股份','分行'}
GENERIC = ['货款','其他','采购','材料','周转','备用']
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
        out.append({'quote': x['raw'], 'line': x['quote'], 'file': x['file'], 'page': x['page']})
    return out
def summ(v):
    if v is None:
        return '—'
    if v >= 100000000:
        return '%.2f 亿' % (v / 100000000)
    if v >= 10000:
        return '%.0f 万' % (v / 10000)
    return '%d 元' % v
def review(h, cfg=None):
    cfg = cfg or {}
    tol = int(cfg.get('tol', 200000))
    pct = float(cfg.get('limitPct', 100))
    amt = first(h, '合同金额'); ask = first(h, '申请金额'); paid = first(h, '放款金额')
    if cfg.get('ask'):
        ask = int(cfg['ask'])
    if cfg.get('paid'):
        paid = int(cfg['paid'])
    bor = first(h, '借款人'); seller = first(h, '销货方'); buyer = first(h, '购买方')
    use = first(h, '用途'); name = first(h, '品名')
    invs = [x['v'] for x in (h.get('价税合计') or []) if x['v']]
    invsum = sum(invs) if invs else 0
    R = {}
    def put(i, st, note, f=None):
        R[i] = {'status': st, 'note': note, 'findings': f or []}
    miss = [k for k, v in (('合同金额', amt), ('借款人', bor), ('用途', use)) if not v]
    put('S1', 'warn' if miss else 'pass', ('缺：' + '、'.join(miss)) if miss else '三项主字段齐全',
        ev(h, '合同金额') + ev(h, '借款人') + ev(h, '用途'))
    put('S2', 'pass' if ask else 'warn', ('本次申请 %s' % summ(ask)) if ask else '未抽到本次申请金额', ev(h, '申请金额'))
    if ask and invsum:
        gap = ask - invsum
        if gap > tol:
            put('S3', 'fail', '发票合计 %s，小于申请 %s，缺口 %s' % (summ(invsum), summ(ask), summ(gap)), ev(h, '价税合计', 3))
        elif gap > 0:
            put('S3', 'warn', '发票合计 %s，与申请差 %s（容差内）' % (summ(invsum), summ(gap)), ev(h, '价税合计', 3))
        else:
            put('S3', 'pass', '发票合计 %s，覆盖申请 %s' % (summ(invsum), summ(ask)), ev(h, '价税合计', 3))
    else:
        put('S3', 'warn', '缺发票金额或申请金额，无法比对', ev(h, '价税合计', 3))
    if buyer and bor and buyer.strip() == bor.strip():
        put('S4', 'pass', '发票购买方与借款人一致', ev(h, '购买方') + ev(h, '销货方'))
    elif buyer and bor:
        put('S4', 'warn', '购买方「%s」与借款人「%s」不一致' % (buyer, bor), ev(h, '购买方') + ev(h, '借款人'))
    else:
        put('S4', 'warn', '缺购买方或借款人，无法核验', ev(h, '销货方'))
    put('S5', 'warn', ('登记 %d 张发票，未接查验接口，真伪未核' % len(h.get('发票号码') or [])) if h.get('发票号码') else '未抽到发票号码', ev(h, '发票号码', 3))
    if use:
        u = use.strip()
        generic_only = u in GENERIC or (len(u) <= 4 and all(ch in ''.join(GENERIC) for ch in u))
        put('S6', 'warn' if generic_only else 'pass',
            ('用途为泛词「%s」，无具体标的' % u) if generic_only else '用途具体：%s' % u, ev(h, '用途'))
    else:
        put('S6', 'warn', '未抽到用途', [])
    if amt and ask:
        put('S7', 'fail' if ask > amt else 'pass', '申请 %s / 合同 %s' % (summ(ask), summ(amt)), ev(h, '合同金额'))
    else:
        put('S7', 'warn', '缺合同金额或申请金额', [])
    d = first(h, '签订日'); t = first(h, '期限')
    put('S8', 'pass' if (d and t) else 'warn', ('签订 %s，期限 %s' % (d, t)) if (d and t) else '缺签订日或期限', ev(h, '签订日') + ev(h, '期限'))
    c = common(bor or '', seller or '')
    put('S9', 'warn' if c else 'pass', ('借款人与收款方共用字号「%s」' % c) if c else '未见共用字号', ev(h, '借款人') + ev(h, '销货方'))
    if amt and ask is not None:
        cum = (paid or 0) + ask; cap = int(amt * pct / 100.0); over = cum - cap
        if over > tol:
            put('S10', 'fail', '累计 %s 超限额 %s（超 %s）' % (summ(cum), summ(cap), summ(over)), ev(h, '放款金额') + ev(h, '合同金额'))
        elif over > 0:
            put('S10', 'warn', '累计 %s 超限额 %s（%s，容差内）' % (summ(cum), summ(cap), summ(over)), ev(h, '放款金额') + ev(h, '合同金额'))
        else:
            put('S10', 'pass', '累计 %s，限额 %s' % (summ(cum), summ(cap)), ev(h, '放款金额') + ev(h, '合同金额'))
    else:
        put('S10', 'warn', '缺合同金额或申请金额，无法核算', [])
    diffs = [i for i in R if R[i]['status'] in ('fail', 'warn')]
    put('S11', 'warn' if diffs else 'pass', ('差异 %d 项：%s' % (len(diffs), '、'.join(diffs))) if diffs else '无差异', [])
    hard = [i for i in R if R[i]['status'] == 'fail']
    verdict = 'fail' if hard else ('warn' if diffs else 'pass')
    put('S12', 'pass', {'pass': '结论：通过', 'warn': '结论：转人工复核', 'fail': '结论：退回'}[verdict] + '（系统判定，须复核人署名）', [])
    put('S13', 'na', '演示环境无抽检样本，不触发回写', [])
    put('S14', 'warn' if verdict != 'pass' else 'pass', '需人工裁决 %d 项' % len(diffs) if verdict != 'pass' else '无需人工裁决', [])
    out = []
    off = set(cfg.get('disabled') or [])
    for cid, cn, cg in CARDS:
        r = R[cid]
        st = 'na' if cid in off else r['status']
        note = '后台已停用本关' if cid in off else r['note']
        out.append({'id': cid, 'name': cn, 'group': cg, 'status': st, 'note': note, 'evidence': r['findings']})
    return {'verdict': verdict, 'stages': out, 'facts': {
        '合同金额': amt, '申请金额': ask, '已发放': paid, '发票合计': invsum,
        '借款人': bor, '收款方': seller, '用途': use},
        'generatedAt': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
