"""SQLite 数据访问层：案件、源文件、抽取、14 关结果。

环境变量：
  DOCX_DATA  数据根目录（默认 ~/.docx-data），源文件与默认库都在这里
  DOCX_DB    数据库文件路径（默认 <DOCX_DATA>/docx.db）
"""
import os, json, sqlite3, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('DOCX_DATA') or os.path.join(os.path.expanduser('~'), '.docx-data')
DB_PATH = os.environ.get('DOCX_DB') or os.path.join(ROOT, 'docx.db')
SCHEMA = os.path.join(os.path.dirname(HERE), 'deploy', 'schema.sql')
_lock = threading.RLock()


def now():
    return time.strftime('%Y-%m-%d %H:%M:%S')


def conn():
    d = os.path.dirname(DB_PATH)
    if d:
        os.makedirs(d, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys = ON')
    return c


def init():
    with _lock, conn() as c:
        with open(SCHEMA, encoding='utf-8') as f:
            c.executescript(f.read())
    return DB_PATH


def case_dir(cid):
    p = os.path.join(ROOT, 'files', cid)
    os.makedirs(p, exist_ok=True)
    return p


def load_case(cid):
    with _lock, conn() as c:
        r = c.execute('SELECT * FROM cases WHERE id=?', (cid,)).fetchone()
        if not r:
            return None
        d = {'id': r['id'], 'name': r['name'], 'applicant': r['applicant'],
             'createdAt': r['created_at'], 'updatedAt': r['updated_at'],
             'status': r['status'], 'config': json.loads(r['config_json'] or '{}'),
             'files': []}
        if r['review_json']:
            d['review'] = json.loads(r['review_json'])
        if r['extraction_json']:
            d['extraction'] = json.loads(r['extraction_json'])
        for f in c.execute('SELECT * FROM case_files WHERE case_id=? ORDER BY added_at', (cid,)):
            it = {'id': f['id'], 'name': f['name'], 'stored': f['stored'],
                  'size': f['size'], 'addedAt': f['added_at']}
            if f['kind']:
                it['kind'] = f['kind']
            if f['pages_json']:
                it['pages'] = json.loads(f['pages_json'])
            d['files'].append(it)
    return d


def save_case(c):
    rid = c['id']
    rv = c.get('review') or {}
    with _lock, conn() as db:
        db.execute(
            'INSERT INTO cases(id,name,applicant,apply_amount,status,verdict,config_json,'
            'review_json,extraction_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?) '
            'ON CONFLICT(id) DO UPDATE SET name=excluded.name, applicant=excluded.applicant, '
            'apply_amount=excluded.apply_amount, status=excluded.status, verdict=excluded.verdict, '
            'config_json=excluded.config_json, review_json=excluded.review_json, '
            'extraction_json=excluded.extraction_json, updated_at=excluded.updated_at',
            (rid, c.get('name') or '未命名案件', c.get('applicant'),
             (c.get('config') or {}).get('ask'), c.get('status') or 'draft', rv.get('verdict'),
             json.dumps(c.get('config') or {}, ensure_ascii=False),
             json.dumps(rv, ensure_ascii=False) if rv else None,
             json.dumps(c.get('extraction') or {}, ensure_ascii=False),
             c.get('createdAt') or now(), c.get('updatedAt') or now()))
        db.execute('DELETE FROM case_files WHERE case_id=?', (rid,))
        for f in c.get('files') or []:
            db.execute('INSERT INTO case_files(id,case_id,name,stored,size,kind,pages_json,added_at)'
                       ' VALUES(?,?,?,?,?,?,?,?)',
                       (f['id'], rid, f['name'], f['stored'], int(f.get('size') or 0),
                        f.get('kind'), json.dumps(f.get('pages'), ensure_ascii=False)
                        if f.get('pages') else None, f.get('addedAt') or now()))
        db.execute('DELETE FROM gate_results WHERE case_id=?', (rid,))
        for s in rv.get('stages') or []:
            db.execute('INSERT INTO gate_results(case_id,gate,name,grp,status,note,evidence_json,'
                       'updated_at) VALUES(?,?,?,?,?,?,?,?)',
                       (rid, s['id'], s.get('name'), s.get('group'), s.get('status'),
                        s.get('note'), json.dumps(s.get('evidence') or [], ensure_ascii=False),
                        now()))
        db.execute('DELETE FROM extractions WHERE case_id=?', (rid,))
        for field, arr in (c.get('extraction') or {}).items():
            for x in arr or []:
                v = x.get('v')
                num = float(v) if isinstance(v, (int, float)) else None
                db.execute('INSERT INTO extractions(case_id,field,value,text_value,file_id,page,'
                           'quote,raw) VALUES(?,?,?,?,?,?,?,?)',
                           (rid, field, num, None if num is not None else str(v),
                            x.get('fid'), x.get('page'), x.get('quote'), x.get('raw')))
    return c


def list_cases(limit=200):
    out = []
    with _lock, conn() as c:
        rows = c.execute(
            'SELECT c.*, (SELECT COUNT(*) FROM case_files f WHERE f.case_id=c.id) AS nfiles '
            'FROM cases c ORDER BY c.created_at DESC LIMIT ?', (limit,)).fetchall()
        for r in rows:
            out.append({'id': r['id'], 'name': r['name'], 'createdAt': r['created_at'],
                        'updatedAt': r['updated_at'], 'status': r['status'],
                        'verdict': r['verdict'], 'files': r['nfiles']})
    return out


def delete_case(cid):
    with _lock, conn() as c:
        c.execute('DELETE FROM cases WHERE id=?', (cid,))
    return True
