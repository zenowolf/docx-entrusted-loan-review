"""建表与初始化：幂等执行 schema.sql，并写入 14 关技能卡与默认设置。

用法：
  python deploy/init_db.py
可选环境变量：DOCX_DATA（数据根，默认 ~/.docx-data）、DOCX_DB（库文件路径）
"""
import os
import sys
import json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'server'))

import store          # noqa: E402
import cfgstore       # noqa: E402
import rules          # noqa: E402

DEFAULT_MODELS = [
    ('m1', '主模型', 'https://api.deepseek.com/v1', 'deepseek-chat', 'DSH_SECRET_DOCX_LLM_KEY', 1),
    ('m2', '备用模型', '', '', 'DSH_SECRET_DOCX_LLM_KEY2', 0),
]


def main():
    path = store.init()
    with store._lock, store.conn() as db:
        for sid, name, grp in rules.CARDS:
            db.execute('INSERT OR IGNORE INTO skills(id,name,grp,enabled,config_json,updated_at)'
                       ' VALUES(?,?,?,1,?,?)', (sid, name, grp, '{}', store.now()))
        for mid, name, base, model, kref, en in DEFAULT_MODELS:
            db.execute('INSERT OR IGNORE INTO model_endpoints(id,name,base_url,model,key_ref,'
                       'enabled) VALUES(?,?,?,?,?,?)', (mid, name, base, model, kref, en))
        for k, v in cfgstore.DEFAULTS.items():
            db.execute('INSERT OR IGNORE INTO settings(k,v,updated_at) VALUES(?,?,?)',
                       (k, json.dumps(v, ensure_ascii=False), store.now()))
    print('db ready:', path)
    print('tables:', ', '.join(sorted(
        r[0] for r in store.conn().execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"))))
    print('skills:', len(cfgstore.list_skills()), 'models:', len(cfgstore.list_models()))


if __name__ == '__main__':
    main()
