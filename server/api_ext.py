"""配置类接口：技能卡、规则设置、模型端点、人工裁决、审计。"""
import cfgstore
import store


def skills():
    return {'skills': cfgstore.list_skills()}


def set_skill(sid, d):
    s = cfgstore.set_skill(sid, enabled=d.get('enabled'),
                           config=d.get('config'),
                           card=d.get('card'))
    cfgstore.log('skill.update', sid, payload={k: d.get(k) for k in ('enabled', 'config')})
    return s


def settings():
    return {'rules': cfgstore.get_setting('rules'),
            'routing': cfgstore.get_setting('routing'),
            'harness': cfgstore.get_setting('harness')}


def set_rules(rules):
    v = cfgstore.get_setting('rules') or {}
    v.update(rules or {})
    cfgstore.set_setting('rules', v)
    cfgstore.log('settings.rules', payload=v)
    return v


def set_routing(d):
    v = cfgstore.get_setting('routing') or {}
    v.update(d or {})
    cfgstore.set_setting('routing', v)
    cfgstore.log('settings.routing', payload=v)
    return v


def set_harness(d):
    v = cfgstore.get_setting('harness') or {}
    v.update(d or {})
    cfgstore.set_setting('harness', v)
    cfgstore.log('settings.harness', payload=v)
    return v


def models():
    return {'models': cfgstore.list_models()}


def set_model(mid, d):
    r = cfgstore.set_model(mid, d)
    cfgstore.log('model.update', mid, payload={k: d.get(k) for k in d if k != 'key'})
    return r


def adjudicate(cid, d):
    c = store.load_case(cid)
    if not c:
        return None
    gate = d.get('gate') or 'S12'
    decision = d.get('decision') or 'keep'
    cfgstore.add_adj(cid, gate, decision, d.get('operator') or '未署名', d.get('reason') or '')
    rv = c.get('review') or {}
    stages = rv.get('stages') or []
    mapping = {'accept': 'pass', 'reject': 'fail', 'escalate': 'warn', 'keep': None}
    st = mapping.get(decision)
    for s in stages:
        if s['id'] == gate and st:
            s['status'] = st
            s['note'] = '人工裁决：%s' % {'accept': '判为可接受', 'reject': '维持退回',
                                          'escalate': '转专家', 'keep': '维持原判'}[decision]
    hard = [s for s in stages if s['status'] == 'fail']
    soft = [s for s in stages if s['status'] == 'warn']
    if decision == 'accept':
        hard = [s for s in hard if s['id'] != gate]
    rv['verdict'] = 'fail' if hard else ('warn' if soft else 'pass')
    rv['adjudicated'] = True
    rv['verdictNote'] = '经人工裁决（%s，署名 %s）' % (decision, d.get('operator') or '未署名')
    c['review'] = rv
    c['updatedAt'] = store.now()
    store.save_case(c)
    cfgstore.log('case.adjudicate', cid, payload={'gate': gate, 'decision': decision})
    return {'case': c, 'ledger': cfgstore.list_adj(cid)}


def audit(limit=100):
    return {'audit': cfgstore.audit_log(int(limit or 100))}
