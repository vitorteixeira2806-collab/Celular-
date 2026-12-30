import json,re,glob
S='/tmp/claude-0/s/180113839707/scratchpad/gac/';d=json.load(open(S+'refs/meta/db.json'));m={}
for f in glob.glob(S+'tools/*.txt')+glob.glob(S+'tools/dl*.py'):
    for a,b in re.findall(r'\b([a-z0-9]+_[a-z])[|"\': ,]+([^|"\n]+?\.(?:jpg|JPG|jpeg|png))',open(f).read()):m.setdefault(a,b.strip("' "))
m['aiony_a']='2023 GAC AION Y Plus front.jpg'
o={};full={}
for k,n in dict(ssr='ssr_a',aionv='aionv_e',aiony='aiony_a',aiones='aiones_a',ht='ht_b',gs4='emkoo_a',ga5='ga5_a',p505='p505_c',govy='govy_a',gz='gz_c').items():
    q=d.get('File:'+m.get(n,''));full[k]=q and dict(autor=q['author'],lic=q['lic'],pag=q['page']);print(k,m.get(n),full[k])
    if q:o[k]=f"{q['author']} / Wikimedia Commons, {q['lic']}, editada"
json.dump(o,open(S+'web/a/cred.json','w'),ensure_ascii=False);json.dump(full,open(S+'refs/cred_full.json','w'),ensure_ascii=False,indent=1)
