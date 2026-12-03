# -*- coding: utf-8 -*-
import os

from PIL import Image

import fitz


def text_pdf(lines, out):
    doc = fitz.open()
    pg = doc.new_page(width=595, height=842)
    y = 60
    for ln in lines:
        pg.insert_text((50, y), ln, fontsize=9, fontname='china-s')
        y += 16
    doc.save(out)
    doc.close()
    print('%-52s %8d B' % (os.path.basename(out), os.path.getsize(out)))


def img_pdf(paths, out):
    import io
    doc = fitz.open()
    for p in paths:
        r = Image.open(p).convert('RGB')
        buf = io.BytesIO()
        r.save(buf, 'JPEG', quality=78)
        pg = doc.new_page(width=r.width * 0.5, height=r.height * 0.5)
        pg.insert_image(pg.rect, stream=buf.getvalue())
    doc.save(out, deflate=True)
    doc.close()
    print('%-52s %8d B' % (os.path.basename(out), os.path.getsize(out)))


def contract_lines(c):
    out = [c['title'], '合同编号：' + c['no']]
    for k, v in c['parties']:
        out.append('%s：%s' % (k, v))
    for head, lines in c['clauses']:
        out.append(head)
        for ln in lines:
            out.append('    ' + ln)
    out.append('签订日期：' + c['day'])
    return out


def split_pages(doc, sizes):
    """把合同 clauses 按页数切开，返回每页的子文档。"""
    pages, idx = [], 0
    per = max(1, (len(doc['clauses']) + sizes - 1) // sizes)
    for p in range(sizes):
        sub = dict(doc)
        sub['clauses'] = doc['clauses'][idx:idx + per]
        if p == 0:
            sub['parties'] = doc['parties']
        else:
            sub['parties'] = [('续页', '合同编号 ' + doc['no'] + '（第 %d 页）' % (p + 1))]
        if p == sizes - 1:
            sub['day'] = doc['day']
        else:
            sub['day'] = '—'
        pages.append(sub)
        idx += per
    return pages
