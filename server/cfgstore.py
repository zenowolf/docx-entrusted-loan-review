"""配置与留痕：设置项、14 关技能卡、模型端点、人工裁决、审计日志（PostgreSQL）。"""
import json

import store

DEFAULTS = {
    'limitPct': 100,
    'tol': 200000,
    'routing': {'extract': ['m1', 'm2'], 'judge': ['m1', 'm2'], 'compare': ['m1', 'm2'],
                'verdict': ['m1'], 'adjudicate': ['m1']},
    'harness': {'mode': 'http', 'endpoint': '', 'agent': 'docx-review'},
}


def _get(db, k):
    r = db.execute('SELECT v FROM settings WHERE k=%s', (k,)).fetchone()
    return json.loads(r['v']) if r else None


def get_setting(k, default=None):
    with store._lock, store.conn() as db:
        v = _get(db, k)
    return default if v is None else v


def set_setting(k, v):
    with store._lock, store.conn() as db:
        db.execute('INSERT INTO settings(k,v,updated_at) VALUES(%s,%s,%s) ON CONFLICT(k) '
                   'DO UPDATE SET v=excluded.v, updated_at=excluded.updated_at',
                   (k, json.dumps(v, ensure_ascii=False), store.now()))
    return v


def get_config(case):
    cfg = dict(DEFAULTS)
    cfg.update(get_setting('rules') or {})
    cfg.update((case or {}).get('config') or {})
    off = [s['id'] for s in list_skills() if not s['enabled']]
    cfg['disabled'] = sorted(set(list(cfg.get('disabled') or []) + off))
    return cfg


def list_skills():
    with store._lock, store.conn() as db:
        rows = db.execute('SELECT * FROM skills ORDER BY CAST(SUBSTR(id,2) AS INTEGER)').fetchall()
    return [{'id': r['id'], 'name': r['name'], 'grp': r['grp'],
             'enabled': bool(r['enabled']), 'config': json.loads(r['config_json'] or '{}'),
             'card': r['card_md'] or '', 'updatedAt': r['updated_at']} for r in rows]


def set_skill(sid, enabled=None, config=None, card=None):
    with store._lock, store.conn() as db:
        r = db.execute('SELECT * FROM skills WHERE id=%s', (sid,)).fetchone()
        if not r:
            return None
        en = r['enabled'] if enabled is None else (1 if enabled else 0)
        cf = json.dumps(config, ensure_ascii=False) if config is not None else r['config_json']
        cm = card if card is not None else r['card_md']
        db.execute('UPDATE skills SET enabled=%s, config_json=%s, card_md=%s, updated_at=%s '
                   'WHERE id=%s', (en, cf, cm, store.now(), sid))
    return next(s for s in list_skills() if s['id'] == sid)


def list_models():
    with store._lock, store.conn() as db:
        return [dict(r) for r in db.execute('SELECT * FROM model_endpoints ORDER BY id').fetchall()]


def set_model(mid, d):
    cols = ('name', 'base_url', 'model', 'key_ref', 'temperature', 'timeout_s', 'retries', 'enabled')
    with store._lock, store.conn() as db:
        if not db.execute('SELECT 1 FROM model_endpoints WHERE id=%s', (mid,)).fetchone():
            db.execute('INSERT INTO model_endpoints(id,name) VALUES(%s,%s)',
                       (mid, d.get('name') or mid))
        for k in cols:
            if k in d:
                db.execute('UPDATE model_endpoints SET ' + k + '=%s WHERE id=%s', (d[k], mid))
    return [m for m in list_models() if m['id'] == mid]


def add_adj(case_id, gate, decision, operator, reason):
    with store._lock, store.conn() as db:
        db.execute('INSERT INTO adjudications(case_id,gate,decision,operator,reason,ts) '
                   'VALUES(%s,%s,%s,%s,%s,%s)',
                   (case_id, gate, decision, operator, reason, store.now()))
    return list_adj(case_id)


def list_adj(case_id):
    with store._lock, store.conn() as db:
        rows = db.execute('SELECT * FROM adjudications WHERE case_id=%s ORDER BY id DESC',
                          (case_id,)).fetchall()
    return [dict(r) for r in rows]


def log(action, target=None, actor='system', payload=None):
    with store._lock, store.conn() as db:
        db.execute('INSERT INTO audit(ts,actor,action,target,payload_json) VALUES(%s,%s,%s,%s,%s)',
                   (store.now(), actor, action, target,
                    json.dumps(payload or {}, ensure_ascii=False)))


def audit_log(limit=100):
    with store._lock, store.conn() as db:
        rows = db.execute('SELECT * FROM audit ORDER BY id DESC LIMIT %s', (limit,)).fetchall()
    return [dict(r) for r in rows]
