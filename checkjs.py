import io,os,re,subprocess,sys
d=r'E:\dsh\bot\workspace\_out\el-review'
html=open(os.path.join(d,'委托贷款审单台.html'),'rb').read().decode('utf-8')
m=re.search(r'<script>(.*)</script>',html,re.S)
js=m.group(1)
jsf=os.path.join(d,'_shot','check.js')
open(jsf,'wb').write(js.encode('utf-8'))
print('JS_BYTES',len(js.encode('utf-8')))
r=subprocess.run(['C:\\Program Files\\nodejs\\node.exe','--check',jsf],capture_output=True,text=True,encoding='utf-8',errors='replace')
print('RC',r.returncode)
print('OUT',(r.stdout or '')[:2000])
print('ERR',(r.stderr or '')[:2000])
