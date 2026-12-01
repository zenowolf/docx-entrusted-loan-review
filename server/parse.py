import os
_eng = None
def eng():
    global _eng
    if _eng is None:
        from rapidocr import RapidOCR
        _eng = RapidOCR()
    return _eng
def ocr_image(path):
    r = eng()(path)
    t = getattr(r, 'txts', None) or ()
    return [x for x in t if x and x.strip()]
def ocr_pdf(path):
    import fitz
    doc = fitz.open(path)
    pages = []
    for p in doc:
        txt = p.get_text().strip()
        if len(txt) >= 40:
            pages.append((p.number + 1, txt, 'text'))
        else:
            png = path + '.p%d.png' % p.number
            p.get_pixmap(dpi=200).save(png)
            try:
                t = '\n'.join(ocr_image(png))
            finally:
                if os.path.exists(png):
                    os.remove(png)
            pages.append((p.number + 1, t, 'ocr'))
    return pages
def parse(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.pdf':
        return ocr_pdf(path)
    if ext in ('.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'):
        return [(1, '\n'.join(ocr_image(path)), 'ocr')]
    if ext in ('.csv', '.txt', '.json', '.md', '.xml'):
        with open(path, encoding='utf-8', errors='ignore') as f:
            return [(1, f.read(), 'text')]
    if ext in ('.xlsx', '.xlsm'):
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        out = []
        for ws in wb.worksheets:
            out.append('## ' + str(ws.title))
            for row in ws.iter_rows(values_only=True):
                if any(c is not None and str(c).strip() for c in row):
                    out.append(' | '.join('' if c is None else str(c) for c in row))
        return [(1, '\n'.join(out), 'text')]
    return [(1, '', 'unsupported')]
