# -*- coding: utf-8 -*-
"""生成六组新样本：格式覆盖图片、扫描件、多页 PDF、文本层 PDF、CSV。"""
import csv
import os
import random
import sys

from PIL import Image

sys.path.insert(0, r'E:\dsh\bot\workspace\_out\docx-sample')
import gen as G          # noqa: E402
import forms as FM       # noqa: E402
import cases as C        # noqa: E402

OUT = r'E:\dsh\bot\workspace\_out\docx-sample2\out'
COLS = [(80, '交易日期'), (320, '摘要'), (490, '对方户名'), (890, '对方账号'),
        (1180, '借方发生额'), (1420, '贷方发生额'), (1660, '余额'), (1880, '对方开户机构')]
HEAD = [('户名', C.BUY), ('账号', C.ACC), ('开户行', '示例银行苏州分行营业部'),
        ('币种', '人民币'), ('账户性质', '一般存款账户'), ('查询期间', '2026-01-01 至 2026-12-31')]


def stmt(rows, tail):
    return {'bank': C.BANK, 'head': HEAD, 'cols': COLS, 'rows': rows, 'tail': tail}


def flow(no, rows, head_amt):
    return {'title': '委托贷款受托支付审单流转单（样本）', 'no': no + '-LC',
            'head': [('关联合同', no), ('借款人', C.BUY), ('收款方', C.SELL),
                     ('提款金额', head_amt)],
            'rows': rows}


def order(no, amt, cap, inv, day, payee=None, acc=None):
    payee = payee or C.SELL
    acc = acc or '1052010104008765432'
    return {'title': '委托贷款受托支付指令（样本）', 'no': no + '-PZ',
            'rows': [('付款人', C.BANK + '（受托人代付）'), ('付款账号', '1053010104005551234'),
                     ('收款人', payee), ('收款账号', acc),
                     ('收款开户行', '示例银行吴中支行'),
                     ('支付金额', '人民币 %s 元' % amt), ('金额大写', cap),
                     ('对应发票', inv), ('合同编号', no), ('用途', '设备采购款'),
                     ('指令日期', day)]}


def save_pdf(paths, out, text_layer=None):
    import fitz
    doc = fitz.open()
    for p in paths:
        img = Image.open(p)
        r = img.convert('RGB')
        pg = doc.new_page(width=r.width * 0.5, height=r.height * 0.5)
        pg.insert_image(pg.rect, filename=p)
    if text_layer:
        for i, lines in text_layer.items():
            pg = doc[i]
            y = 40
            for ln in lines:
                pg.insert_text((40, y), ln, fontsize=9, fontname='china-s')
                y += 14
    doc.save(out)
    doc.close()
    print('%-52s %8d B' % (os.path.basename(out), os.path.getsize(out)))
