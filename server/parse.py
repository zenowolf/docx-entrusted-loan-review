"""解析：PDF / 图片 / 表格 → 每页文本 + 每行坐标（供前台在原件上框选）。"""
import os

_eng = None


def eng():
    global _eng
    if _eng is None:
        from rapidocr import RapidOCR
        _eng = RapidOCR()
    return _eng


def _flat(box):
    try:
        bb = box.tolist() if hasattr(box, 'tolist') else box
        xs = [pt[0] for pt in bb]
        ys = [pt[1] for pt in bb]
        return [float(min(xs)), float(min(ys)), float(max(xs)), float(max(ys))]
    except Exception:
        return None


def ocr_lines(path):
    """OCR 一行一条：{'t': 文本, 'b': [x1,y1,x2,y2]（图片像素）}"""
    r = eng()(path)
    txts = list(getattr(r, 'txts', None) or ())
    boxes = getattr(r, 'boxes', None)
    out = []
    for i, t in enumerate(txts):
        if not t or not t.strip():
            continue
        b = None
        if boxes is not None and i < len(boxes):
            b = _flat(boxes[i])
        out.append({'t': t.strip(), 'b': b})
    return out


def parse(path):
    """返回 [(page, text, kind, lines)]；lines 为空表示无坐标（PDF 文字层）。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == '.pdf':
        import fitz
        doc = fitz.open(path)
        pages = []
        for p in doc:
            txt = p.get_text().strip()
            if len(txt) >= 40:
                pages.append((p.number + 1, txt, 'text', []))
                continue
            png = path + '.p%d.png' % p.number
            p.get_pixmap(dpi=200).save(png)
            try:
                ls = ocr_lines(png)
            finally:
                if os.path.exists(png):
                    os.remove(png)
            pages.append((p.number + 1, '\n'.join(x['t'] for x in ls), 'ocr', ls))
        return pages
    if ext in ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'):
        ls = ocr_lines(path)
        return [(1, '\n'.join(x['t'] for x in ls), 'ocr', ls)]
    if ext in ('.csv', '.txt', '.json', '.md', '.xml'):
        with open(path, encoding='utf-8', errors='ignore') as f:
            return [(1, f.read(), 'text', [])]
    if ext in ('.xlsx', '.xlsm'):
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        out = []
        for ws in wb.worksheets:
            out.append('## ' + str(ws.title))
            for row in ws.iter_rows(values_only=True):
                if any(c is not None and str(c).strip() for c in row):
                    out.append(' | '.join('' if c is None else str(c) for c in row))
        return [(1, '\n'.join(out), 'text', [])]
    return [(1, '', 'unsupported', [])]
