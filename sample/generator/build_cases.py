# -*- coding: utf-8 -*-
"""组装六组样本，输出 PNG / JPEG / PDF / CSV，并写 manifest.json。"""
import csv
import json
import os
import random
from decimal import Decimal as D

from PIL import Image, ImageFilter

import render as R
import cases as C
import gen as G
import forms as FM

DIG = '零壹贰叁肆伍陆柒捌玖'
UNIT = ['', '拾', '佰', '仟']
BIG = ['', '万', '亿']


def money(x):
    return '{:,.2f}'.format(x)


def cn_int(n):
    s = str(int(n))
    out, zero = '', False
    groups = []
    while s:
        groups.append(s[-4:])
        s = s[:-4]
    for gi in range(len(groups) - 1, -1, -1):
        g = groups[gi]
        seg, z = '', False
        for i, ch in enumerate(g):
            d = int(ch)
            pos = len(g) - i - 1
            if d == 0:
                z = True
            else:
                if z and seg:
                    seg += '零'
                seg += DIG[d] + UNIT[pos]
                z = False
        if seg:
            out += seg + BIG[gi]
        elif out and not out.endswith('零'):
            out += '零'
    out = out.rstrip('零')
    return out or '零'


def cap_of(total):
    return cn_int(total) + '元整'


def inv(no, date, name, model, qty, price, cno):
    price = str(price).replace(',', '')
    amt = D(str(qty)) * D(price)
    tax = (amt * D('0.13')).quantize(D('0.01'))
    total = amt + tax
    return C.bill(1, no, date, name, model, str(qty), money(D(price)),
                  money(amt), money(tax), money(total), cap_of(total), cno)


def scan(src, dst, angle=0.7, noise=7):
    im = Image.open(src).convert('RGB')
    im = im.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=(252, 252, 250))
    px = im.load()
    rnd = random.Random(20261203)
    w, h = im.size
    for _ in range(int(w * h * 0.02)):
        x, y = rnd.randrange(w), rnd.randrange(h)
        r, g, b = px[x, y]
        k = rnd.randint(-noise, noise)
        px[x, y] = (max(0, min(255, r + k)), max(0, min(255, g + k)), max(0, min(255, b + k)))
    im = im.filter(ImageFilter.GaussianBlur(0.4))
    im.save(dst, 'JPEG', quality=82)


def write_csv(rows, path):
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        wr = csv.writer(f)
        wr.writerow([c[1] for c in R.COLS])
        for r in rows:
            wr.writerow(list(r))
