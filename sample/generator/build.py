# -*- coding: utf-8 -*-
import json
import os
import shutil

import build_cases as BC
import cases as C
import gen as G
import forms as FM
import render as R
import pdfutil as P
import data1
import data2

OUT = r'E:\dsh\bot\workspace\_out\docx-sample2\out'
NAMES = {1: '01-委托贷款合同', 2: '02-用款申请书', 3: '03-增值税发票1', 4: '04-增值税发票2',
         5: '05-银行流水', 6: '06-审单流转单', 7: '07-受托支付指令'}


def render_png(cfg, d):
    con = C.contract(cfg['no'], cfg['dcon'], cfg['amount'], cfg['cap'], cfg['purpose'],
                     cfg['payee'], cfg['payee_acc'])
    ap = C.apply(cfg['no'] + '-T01', cfg['apply_amt'], cfg['apply_cap'], cfg['apply_day'],
                 cfg['purpose'], cfg['order_payee'], cfg['order_acc'])
    bills = [BC.inv(no, dt, name, model, qty, price, cfg['no'])
             for no, dt, name, model, qty, price in cfg['invs']]
    st = R.stmt(cfg['stmt'], cfg['tail'])
    fl = R.flow(cfg['no'], cfg['flow_rows'] or [('—', '—', '—', '—', '—')], cfg['ord_amt'])
    od = R.order(cfg['no'], cfg['ord_amt'], cfg['ord_cap'], cfg['ord_inv'], cfg['ord_day'],
                 cfg['order_payee'], cfg['order_acc'].split(' ')[-1])
    os.makedirs(d, exist_ok=True)
    out = {}
    if 'contract' not in cfg['skip']:
        out[1] = os.path.join(d, '01.png')
        G.contract(con, out[1])
    if 'apply' not in cfg['skip']:
        out[2] = os.path.join(d, '02.png')
        G.apply(ap, out[2])
    if 'inv1' not in cfg['skip']:
        out[3] = os.path.join(d, '03.png')
        G.invoice({'bills': [bills[0]]}, out[3])
    if 'inv2' not in cfg['skip'] and len(bills) > 1:
        out[4] = os.path.join(d, '04.png')
        G.invoice({'bills': [bills[1]]}, out[4])
    out[5] = os.path.join(d, '05.png')
    G.statement(st, out[5])
    if 'flow' not in cfg['skip']:
        out[6] = os.path.join(d, '06.png')
        FM.flow(fl, out[6])
    if 'order' not in cfg['skip']:
        out[7] = os.path.join(d, '07.png')
        FM.order(od, out[7])
    return con, out


def finish(cfg, d, out, con):
    fmt = cfg['fmt']
    files = []
    if fmt == 'contract_pdf':
        pages = P.split_pages(con, 3)
        pngs = []
        for i, sub in enumerate(pages):
            p = os.path.join(d, 'p%d.png' % i)
            G.contract(sub, p)
            pngs.append(p)
        dst = os.path.join(d, NAMES[1] + '.pdf')
        P.img_pdf(pngs, dst)
        for p in pngs:
            os.remove(p)
        os.remove(out[1])
        out[1] = dst
    elif fmt == 'text_pdf':
        dst = os.path.join(d, NAMES[1] + '.pdf')
        P.text_pdf(P.contract_lines(con), dst)
        os.remove(out[1])
        out[1] = dst
    elif fmt == 'single_pdf':
        dst = os.path.join(d, '案卷-全册.pdf')
        P.img_pdf([out[k] for k in sorted(out)], dst)
        for k in list(out):
            os.remove(out[k])
        return [dst]
    for k, p in sorted(out.items()):
        if fmt == 'scan' and p.lower().endswith('.png'):
            dst = os.path.join(d, NAMES.get(k, os.path.basename(p)) + '.jpg')
            BC.scan(p, dst)
            os.remove(p)
            p = dst
        elif fmt == 'csv' and k == 5:
            dst = os.path.join(d, '05-银行流水.csv')
            BC.write_csv(cfg['stmt'], dst)
            os.remove(p)
            p = dst
        else:
            dst = os.path.join(d, NAMES.get(k, os.path.basename(p)) + os.path.splitext(p)[1])
            if p != dst:
                os.replace(p, dst)
            p = dst
        files.append(p)
    return files

def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    man = []
    for mod in (data1, data2):
        for name in ('C1', 'D1', 'E1', 'F1', 'G1', 'H1'):
            fn = getattr(mod, name, None)
            if not fn:
                continue
            cfg = fn()
            d = os.path.join(OUT, cfg['tag'])
            tmp = os.path.join(d, '_png')
            con, out = render_png(cfg, tmp)
            files = finish(cfg, d, out, con)
            if os.path.isdir(tmp):
                shutil.rmtree(tmp)
            man.append({'case': cfg['tag'], 'no': cfg['no'], 'format': cfg['fmt'],
                        'files': [os.path.basename(x) for x in files],
                        'expect': cfg['expect']})
            print('== %s  %s' % (cfg['tag'], ', '.join(os.path.basename(x) for x in files)))
    with open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(man, f, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()