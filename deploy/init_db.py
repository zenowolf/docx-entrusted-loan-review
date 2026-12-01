"""建表与初始化（PostgreSQL）：幂等执行 schema.postgres.sql，并写入 14 关技能卡与默认设置。

用法：
  python deploy/init_db.py
连接串：环境变量 DOCX_PGDSN，或数据根下 .pgdsn 文件。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'server'))

import store          # noqa: E402
import cfgstore       # noqa: E402
import rules          # noqa: E402
import gatecards      # noqa: E402
import extract        # noqa: E402

DEFAULT_MODELS = [
    ('m1', '主模型', 'https://api.deepseek.com/v1', 'deepseek-chat', 'DSH_SECRET_DOCX_LLM_KEY', 1),
    ('m2', '备用模型', '', '', 'DSH_SECRET_DOCX_LLM_KEY2', 0),
]


def main():
    name = store.init()
    with store._lock, store.conn() as db:
        for sid, sname, grp in rules.CARDS:
            db.execute('INSERT INTO skills(id,name,grp,enabled,config_json,updated_at)'
                       ' VALUES(%s,%s,%s,1,%s,%s) ON CONFLICT (id) DO NOTHING',
                       (sid, sname, grp, '{}', store.now()))
        for mid, mname, base, model, kref, en in DEFAULT_MODELS:
            db.execute('INSERT INTO model_endpoints(id,name,base_url,model,key_ref,enabled)'
                       ' VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING',
                       (mid, mname, base, model, kref, en))
        for k, v in cfgstore.DEFAULTS.items():
            db.execute('INSERT INTO settings(k,v,updated_at) VALUES(%s,%s,%s)'
                       ' ON CONFLICT (k) DO NOTHING', (k, json.dumps(v, ensure_ascii=False), store.now()))
        tables = [r['table_name'] for r in db.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
        ).fetchall()]
        for sid, cfg in gatecards.CARDS.items():
            db.execute("UPDATE skills SET config_json=%s, updated_at=%s WHERE id=%s"
                       " AND (config_json IS NULL OR config_json IN ('{}',''))",
                       (json.dumps(cfg, ensure_ascii=False), store.now(), sid))
        n = db.execute('SELECT COUNT(*) AS n FROM field_rules').fetchone()['n']
        if not n:
            for sort, (field, pats) in enumerate(extract.PATS):
                for p in pats:
                    db.execute('INSERT INTO field_rules(field,pattern,money,sort)'
                               ' VALUES(%s,%s,%s,%s)',
                               (field, p, 1 if field in extract.MONEY else 0, sort))
    print('db ready:', name)
    print('tables:', ', '.join(sorted(tables)))
    print('skills:', len(cfgstore.list_skills()), 'models:', len(cfgstore.list_models()))


if __name__ == '__main__':
    main()
