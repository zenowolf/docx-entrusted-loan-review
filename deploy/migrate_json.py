"""把旧版目录式案件（cases/<id>/case.json + files/）迁移进数据库。

用法：
  python deploy/migrate_json.py [源目录]
默认源目录：$env:DOCX_JSON_CASES，否则 <DOCX_DATA>/cases（旧库位置）
源文件会被复制到新的 files/<id>/ 下，旧文件保留不动。
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'server'))

import store  # noqa: E402


def main(src=None):
    src = src or os.environ.get('DOCX_JSON_CASES') or os.path.join(store.ROOT, 'cases')
    if not os.path.isdir(src):
        print('skip: no such dir', src)
        return 0
    n = 0
    for cid in sorted(os.listdir(src)):
        p = os.path.join(src, cid, 'case.json')
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8') as f:
            c = json.load(f)
        dst = store.case_dir(cid)
        od = os.path.join(src, cid, 'files')
        if os.path.isdir(od):
            for fn in os.listdir(od):
                sp = os.path.join(od, fn)
                dp = os.path.join(dst, fn)
                if os.path.isfile(sp) and not os.path.exists(dp):
                    shutil.copy2(sp, dp)
        store.save_case(c)
        n += 1
        print('imported', cid, c.get('name'))
    print('total imported:', n)
    return n


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
