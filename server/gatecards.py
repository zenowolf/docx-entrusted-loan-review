"""14 关默认判据卡（v2）：判据在卡里，不在代码里。

每张卡 = {'type': 判据类型, ...参数}，引擎 rules.py 按 type 执行。
换业务线只换卡包，不动引擎；改阈值只改 config，不用发版。
"""

CARDS = {
 'S1': {'type': 'required', 'fields': ['合同金额', '借款人', '用途'],
        'ok': '三项主字段齐全', 'miss': '缺：{fields}'},
 'S2': {'type': 'present', 'field': '申请金额',
        'ok': '本次申请 {v}', 'miss': '未抽到本次申请金额'},
 'S3': {'type': 'sum_gap', 'sum': '价税合计', 'base': '申请金额', 'tol': 'tol',
        'fail': '发票合计 {s}，小于申请 {b}，缺口 {gap}',
        'warn': '发票合计 {s}，与申请差 {gap}（容差内）',
        'ok': '发票合计 {s}，覆盖申请 {b}',
        'miss': '缺发票金额或申请金额，无法比对'},
 'S4': {'type': 'equal', 'a': '购买方', 'b': '借款人',
        'ok': '发票购买方与借款人一致',
        'bad': '购买方「{a}」与借款人「{b}」不一致',
        'miss': '缺购买方或借款人，无法核验'},
 'S5': {'type': 'count_note', 'field': '发票号码',
        'ok': '登记 {n} 张发票，未接查验接口，真伪未核', 'miss': '未抽到发票号码'},
 'S6': {'type': 'forbid_generic', 'field': '用途',
        'generic': ['货款', '其他', '采购', '材料', '周转', '备用'],
        'bad': '用途为泛词「{v}」，无具体标的', 'ok': '用途具体：{v}', 'miss': '未抽到用途'},
 'S7': {'type': 'cmp', 'left': '申请金额', 'right': '合同金额', 'op': '>', 'bad': 'fail',
        'ok': '申请 {l} / 合同 {r}', 'miss': '缺合同金额或申请金额'},
 'S8': {'type': 'both', 'fields': ['签订日', '期限'],
        'ok': '签订 {a}，期限 {b}', 'miss': '缺签订日或期限'},
 'S9': {'type': 'common_seg', 'a': '借款人', 'b': '销货方', 'min': 3,
        'bad': '借款人与收款方共用字号「{seg}」', 'ok': '未见共用字号'},
 'S10': {'type': 'cum_limit', 'paid': '放款金额', 'ask': '申请金额', 'amt': '合同金额',
         'pct': 'limitPct', 'tol': 'tol',
         'fail': '累计 {cum} 超限额 {cap}（超 {over}）',
         'warn': '累计 {cum} 超限额 {cap}（{over}，容差内）',
         'ok': '累计 {cum}，限额 {cap}', 'miss': '缺合同金额或申请金额，无法核算'},
 'S11': {'type': 'diff', 'ok': '无差异', 'bad': '差异 {n} 项：{ids}'},
 'S12': {'type': 'verdict', 'pass': '结论：通过', 'warn': '结论：转人工复核',
         'fail': '结论：退回', 'suffix': '（系统判定，须复核人署名）'},
 'S13': {'type': 'static', 'status': 'na', 'note': '演示环境无抽检样本，不触发回写'},
 'S14': {'type': 'human', 'ok': '无需人工裁决', 'bad': '需人工裁决 {n} 项'},
}
