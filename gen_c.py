import os,json,csv,zipfile
d=r'E:\dsh\bot\workspace\_out\el-review\sample'
def rd(name):
    with open(os.path.join(d,name),encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
ct=rd('01-合同.csv'); inv=rd('02-发票.csv'); fl=rd('03-流水.csv')
cases=[]
for c in ct:
    cid=c['单号']
    cases.append({
      'id':cid,
      'contract':c,
      'invoices':[x for x in inv if x['单号']==cid],
      'flows':[x for x in fl if x['单号']==cid],
      'expect':{
        'EL-2026-0417':{'verdict':'fail','stage':'S7','why':'已发 8000 万 + 本次 1 亿 = 1.8 亿，超合同 1 亿'},
        'EL-2026-0409':{'verdict':'pass','stage':'-','why':'14 关全过，累计正好等于合同额'},
        'EL-2026-0423':{'verdict':'warn','stage':'S6','why':'用途只写「货款」无具体标的，且收款方与借款人共用字号'}
      }[cid]
    })
p=os.path.join(d,'sample-data.json')
json.dump({'version':'1.0','unit':'CNY','cases':cases},open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2)
print('json',os.path.getsize(p))
print('cases',len(cases),'inv',len(inv),'flows',len(fl))
