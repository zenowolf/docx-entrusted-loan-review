import os,sys
d=r'E:\dsh\bot\workspace\_out\el-review'
def rd(n):
    with open(os.path.join(d,n),'rb') as f: return f.read().decode('utf-8')
parts=['a%d.txt'%i for i in range(1,13)]
html=''.join(rd(p) for p in parts)
out=os.path.join(d,'审单后台.html')
with open(out,'wb') as f: f.write(html.encode('utf-8'))
b=len(html.encode('utf-8'))
print('OUT',out)
print('SIZE',b)
print('SCRIPT_OPEN',html.count('<script>'),'SCRIPT_CLOSE',html.count('</script>'))
print('STYLE_OPEN',html.count('<style>'),'STYLE_CLOSE',html.count('</style>'))
print('BODY_END',html.count('</body>'),'HTML_END',html.count('</html>'))
i=html.find('<script>'); j=html.rfind('</script>')
js=html[i+8:j]
with open(os.path.join(d,'_admin.js'),'wb') as f: f.write(js.encode('utf-8'))
print('JS_SIZE',len(js.encode('utf-8')))
