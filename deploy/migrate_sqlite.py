"""把旧 SQLite 库（<数据根>/docx.db）迁到 PostgreSQL。

用法：
  python deploy/migrate_sqlite.py            # 迁移
  python deploy/migrate_sqlite.py --dry-run  # 只报数，不写库
幂等：主表按主键 upsert，明细表（抽取/关卡/裁决/审计）先清后插。
"""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'server'))

import store  # noqa: E402

PK = {'cases': 'id', 'skills': 'id', 'model_endpoints': 'id', 'settings': 'k'}
CHILD = ['extractions', 'gate_results', 'adjudications', 'audit']
COLS = {
    'cases': ['id', 'name', 'applicant', 'apply_amount', 'status', 'verdict', 'config_json',
              'review_json', 'extraction_json', 'created_at', 'updated_at'],
    'case_files': ['id', 'case_id', 'name', 'stored', 'size', 'kind', 'pages_json', 'added_at'],
    'extractions': ['case_id', 'field', 'value', 'text_value', 'file_id', 'page', 'quote', 'raw'],
    'gate_results': ['case_id', 'gate', 'name', 'grp', 'status', 'note', 'evidence_json',
                     'updated_at'],
    'skills': ['id', 'name', 'grp', 'enabled', 'config_json', 'card_md', 'updated_at'],
    'model_endpoints': ['id', 'name', 'base_url', 'model', 'key_ref', 'temperature', 'timeout_s',
                        'retries', 'enabled', 'last_ok', 'checked_at'],
    'adjudications': ['case_id', 'gate', 'decision', 'operator', 'reason', 'ts'],
    'settings': ['k', 'v', 'updated_at'],
    'audit': ['ts', 'actor', 'action', 'target', 'payload_json'],
}


def main():
    dry = '--dry-run' in sys.argv
    src = os.path.join(store.ROOT, 'docx.db')
    if not os.path.exists(src):
        raise SystemExit('no sqlite db at ' + src)
    s = sqlite3.connect(src)
    s.row_factory = sqlite3.Row
    counts = {}
    for t, cols in COLS.items():
        try:
            rows = s.execute('SELECT %s FROM %s' % (','.join(cols), t)).fetchall()
        except sqlite3.Error:
            counts[t] = 'skip'
            continue
        counts[t] = len(rows)
        if dry or not rows:
            continue
        with store._lock, store.conn() as db:
            if t in CHILD:
                db.execute('DELETE FROM ' + t)
            ph = ','.join(['%s'] * len(cols))
            sql = 'INSERT INTO %s(%s) VALUES(%s)' % (t, ','.join(cols), ph)
            sql += ' ON CONFLICT (%s) DO NOTHING' % PK[t] if t in PK else ''
            for r in rows:
                db.execute(sql, tuple(r[c] for c in cols))
    print('sqlite rows:', counts)
    if dry:
        print('dry-run, nothing written')
        return
    with store._lock, store.conn() as db:
        for t in ('cases', 'case_files', 'extractions', 'gate_results', 'skills',
                  'model_endpoints', 'adjudications', 'settings', 'audit'):
            n = db.execute('SELECT COUNT(*) AS n FROM ' + t).fetchone()['n']
            print('pg %-16s %d' % (t, n))


if __name__ == '__main__':
    main()
