import io,os
d=r'E:\dsh\bot\workspace\_out\el-review'
def rd(n):
    with open(os.path.join(d,n),'rb') as f: return f.read().decode('utf-8')
p1=rd('p1.txt'); p2=rd('p2.txt')
b2=p2.replace('<style>','',1)
b2=b2.rstrip()
if b2.endswith('</style>'): b2=b2[:-len('</style>')]
p1=p1.replace('</style></head><body>', b2+'</style></head><body>',1)
rest=''.join(rd('p%d.txt'%i) for i in range(3,13))
html=p1+rest
out=os.path.join(d,'委托贷款审单台.html')
with open(out,'wb') as f: f.write(html.encode('utf-8'))
idx=os.path.join(d,'index.html')
with open(idx,'wb') as f: f.write(html.encode('utf-8'))
print('OUT',out)
print('SIZE',len(html.encode('utf-8')))
print('SCRIPT_OPEN',html.count('<script>'),'SCRIPT_CLOSE',html.count('</script>'))
print('STYLE_OPEN',html.count('<style>'),'STYLE_CLOSE',html.count('</style>'))
print('BODY_END',html.count('</body>'),'HTML_END',html.count('</html>'))
