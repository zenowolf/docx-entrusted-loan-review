# -*- coding: utf-8 -*-
import os
from PIL import Image, ImageDraw, ImageFont
RED=(219,0,17); WHITE=(255,255,255)
OUT=r"E:\dsh\bot\workspace\_out\docx-logo-red"
F=r"C:\Windows\Fonts"

def square(size=1024, ss=4, radius=0.225):
    S=size*ss
    img=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(img)
    d.rounded_rectangle([0,0,S-1,S-1],radius=int(S*radius),fill=RED)
    f1=ImageFont.truetype(os.path.join(F,'arialbd.ttf'),int(0.215*S))
    f2=ImageFont.truetype(os.path.join(F,'msyhbd.ttc'),int(0.128*S))
    d.text((S/2,0.487*S),'DocX',font=f1,fill=WHITE,anchor='ms')
    d.text((S/2,0.682*S),'文鉴',font=f2,fill=WHITE,anchor='ms')
    return img.resize((size,size),Image.LANCZOS)

def wide(w=2400,h=840,ss=2):
    W,H=w*ss,h*ss
    img=Image.new('RGB',(W,H),RED); d=ImageDraw.Draw(img)
    f1=ImageFont.truetype(os.path.join(F,'arialbd.ttf'),int(0.400*H))
    f2=ImageFont.truetype(os.path.join(F,'msyhbd.ttc'),int(0.235*H))
    d.text((0.100*W,0.475*H),'DocX',font=f1,fill=WHITE,anchor='ls')
    d.text((0.104*W,0.845*H),'文鉴',font=f2,fill=WHITE,anchor='ls')
    return img.resize((w,h),Image.LANCZOS)

sq=square(); sq.save(os.path.join(OUT,'docx-red-square-1024.png'))
wide().save(os.path.join(OUT,'docx-red-wide-2400.png'))
sq.resize((512,512),Image.LANCZOS).save(os.path.join(OUT,'docx-red-512.png'))
print('ok')