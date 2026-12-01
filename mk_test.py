import io,os,re
d=r'E:\dsh\bot\workspace\_out\el-review'
html=open(os.path.join(d,'委托贷款审单台.html'),'rb').read().decode('utf-8')
# test1: open drawer on S7 (index 6)
t1=html.replace('all();\n</script>','all();setTimeout(function(){openDraw(6);},150);\n</script>')
if t1==html: t1=html.replace('all();','all();setTimeout(function(){openDraw(6);},150);',1)
open(os.path.join(d,'_shot','t1.html'),'wb').write(t1.encode('utf-8'))
# test2: case B
t2=html.replace('all();\n</script>','all();cur=1;setTimeout(function(){all();},150);\n</script>')
if t2==html: t2=html.replace('all();','all();setTimeout(function(){cur=1;all();},150);',1)
open(os.path.join(d,'_shot','t2.html'),'wb').write(t2.encode('utf-8'))
print('ok', len(t1), len(t2))
