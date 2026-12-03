# -*- coding: utf-8 -*-
"""把生成的样本逐个送进本机审单服务，跑 14 关，记录实测结果。"""
import json
import os
import sys
import urllib.parse
import urllib.request

BASE = 'http://127.0.0.1:8787'
OUT = r'E:\dsh\bot\workspace\_out\docx-sample2\out'


def req(path, data=None, raw=None, timeout=600, ctype='application/json'):
    url = BASE + path
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    r = urllib.request.Request(url, data=body, method='POST' if body is not None else 'GET')
    if body is not None:
        r.add_header('Content-Type', ctype)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read().decode('utf-8'))


def upload(cid, path):
    name = os.path.basename(path)
    with open(path, 'rb') as f:
        raw = f.read()
    q = urllib.parse.urlencode({'name': name})
    return req('/cases/%s/files?%s' % (cid, q), raw=raw, ctype='application/octet-stream')


def run_case(tag):
    d = os.path.join(OUT, tag)
    files = sorted(os.path.join(d, x) for x in os.listdir(d) if os.path.isfile(os.path.join(d, x)))
    c = req('/cases', {'name': tag})
    cid = c['id']
    for p in files:
        upload(cid, p)
    c = req('/cases/%s/run' % cid, {})
    return c


def main():
    tags = [x for x in sorted(os.listdir(OUT)) if os.path.isdir(os.path.join(OUT, x))]
    summary = []
    for tag in tags:
        c = run_case(tag)
        rv = c.get('review') or {}
        st = {s['id']: s['status'] for s in rv.get('stages', [])}
        line = ' '.join('%s:%s' % (k, st.get(k, '-')) for k in sorted(st, key=lambda x: int(x[1:])))
        print('%-14s verdict=%-5s %s' % (tag, rv.get('verdict'), line))
        for s in rv.get('stages', []):
            if s['status'] in ('fail', 'warn'):
                print('    %s %s  %s' % (s['id'], s['status'], (s['note'] or '')[:70]))
        summary.append({'case': tag, 'id': c['id'], 'verdict': rv.get('verdict'),
                        'stages': st, 'facts': rv.get('facts'),
                        'notes': {s['id']: s['note'] for s in rv.get('stages', [])}})
    with open(os.path.join(OUT, 'observed.json'), 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
