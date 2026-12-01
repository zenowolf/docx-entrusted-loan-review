"""案件与审核相关接口：建案、传文件、跑 14 关、取结论。"""
import json
import os
import time
import uuid

import cfgstore
import extract as E
import parse as P
import rules as R
import store


def health():
    return {'ok': True, 'root': store.ROOT, 'db': store.dbinfo(),
            'cases': len(store.list_cases()), 'skills': len(cfgstore.list_skills())}


def create(d):
    cid = time.strftime('%Y%m%d') + '-' + uuid.uuid4().hex[:6]
    cfg = {'limitPct': float(d.get('limitPct') or 100),
           'tol': int(d.get('tol') or 200000)}
    if d.get('ask'):
        cfg['ask'] = int(float(d['ask']))
    c = {'id': cid, 'name': (d.get('name') or '未命名案件').strip()[:60],
         'applicant': (d.get('applicant') or '').strip()[:60] or None,
         'createdAt': store.now(), 'updatedAt': store.now(),
         'status': 'draft', 'files': [], 'config': cfg}
    store.save_case(c)
    cfgstore.log('case.create', cid, payload={'name': c['name']})
    return c


def add_file(cid, name, data):
    c = store.load_case(cid)
    if not c:
        return None
    fid = uuid.uuid4().hex[:8]
    ext = os.path.splitext(name)[1].lower()
    stored = fid + ext
    with open(os.path.join(store.case_dir(cid), stored), 'wb') as f:
        f.write(data)
    item = {'id': fid, 'name': name, 'stored': stored, 'size': len(data),
            'addedAt': store.now()}
    c.setdefault('files', []).append(item)
    c['status'] = 'uploaded'
    c['updatedAt'] = store.now()
    store.save_case(c)
    cfgstore.log('case.upload', cid, payload={'file': name, 'size': len(data)})
    return item


def del_file(cid, fid):
    c = store.load_case(cid)
    if not c:
        return None
    f = next((x for x in (c.get('files') or []) if x['id'] == fid), None)
    if not f:
        return None
    p = os.path.join(store.case_dir(cid), f['stored'])
    if os.path.exists(p):
        os.remove(p)
    c['files'] = [x for x in c['files'] if x['id'] != fid]
    store.save_case(c)
    return c


def run(cid):
    c = store.load_case(cid)
    if not c:
        return None
    cfg = cfgstore.get_config(c)
    parsed = []
    for f in c.get('files') or []:
        fp = os.path.join(store.case_dir(cid), f['stored'])
        pages = P.parse(fp)
        f['pages'] = [{'page': it[0], 'kind': it[2], 'chars': len(it[1] or ''),
                       'lines': (it[3] if len(it) > 3 else []) or []} for it in pages]
        parsed.append({'id': f['id'], 'name': f['name'], 'pages': pages})
    hits = E.extract(parsed)
    rv = R.review(hits, cfg)
    c['extraction'] = {k: [{'v': x['v'], 'raw': x['raw'], 'quote': x['quote'],
                            'file': x['file'], 'fid': x['fid'], 'page': x['page'],
                            'box': x.get('box')}
                           for x in v]
                       for k, v in hits.items()}
    c['review'] = rv
    c['status'] = 'reviewed'
    c['updatedAt'] = store.now()
    store.save_case(c)
    cfgstore.log('case.run', cid, payload={'verdict': rv.get('verdict')})
    return c


def file_blob(cid, fid):
    c = store.load_case(cid)
    if not c:
        return None, None
    f = next((x for x in (c.get('files') or []) if x['id'] == fid), None)
    if not f:
        return None, None
    p = os.path.join(store.case_dir(cid), f['stored'])
    if not os.path.exists(p):
        return None, None
    with open(p, 'rb') as fh:
        return f, fh.read()
