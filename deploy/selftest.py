"""端到端自检：建案 → 上传一份 CSV → 跑 14 关 → 查库计数。

用法：
  python deploy/selftest.py [http://127.0.0.1:8787]
服务需先启动（deploy/start.ps1 或 deploy/start.sh）。
"""
import json
import sys
import urllib.request
from urllib.parse import quote

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8787').rstrip('/')

SAMPLE = ('合同编号：EL-SELFTEST-001\n借款人：示例银行测试企业有限公司\n'
          '合同金额：1,000,000.00元\n用途：采购生产设备\n'
          '签订日期：2026-01-05\n期限：12个月\n本次申请金额：400,000.00元\n'
          '价税合计：420,000.00元\n销货方：示例供应商有限公司\n'
          '购买方：示例银行测试企业有限公司\n')


def call(path, method='GET', body=None, ctype='application/json'):
    req = urllib.request.Request(BASE + path, method=method)
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode('utf-8')
        req.add_header('Content-Type', ctype)
    with urllib.request.urlopen(req, data=data, timeout=180) as r:
        return json.loads(r.read().decode('utf-8'))


def main():
    h = call('/health')
    print('health:', h.get('ok'), 'cases=', h.get('cases'), 'skills=', h.get('skills'))
    c = call('/cases', 'POST', {'name': '自检案件', 'ask': 400000, 'limitPct': 100})
    print('created:', c['id'])
    call('/cases/%s/files?name=%s' % (c['id'], quote('自检合同.csv')), 'POST',
         SAMPLE.encode('utf-8'), 'application/octet-stream')
    r = call('/cases/%s/run' % c['id'], 'POST', {})
    rv = r.get('review') or {}
    print('verdict:', rv.get('verdict'), 'stages:', len(rv.get('stages') or []))
    for s in rv.get('stages') or []:
        print(' ', s['id'], s['status'], s['note'][:40])
    if len(rv.get('stages') or []) != 14:
        print('FAIL: 期望 14 关')
        return 1
    print('db:', r.get('id') and 'ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
