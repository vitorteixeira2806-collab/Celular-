import json,re,difflib,unicodedata
S='/tmp/claude-0/s/180113839707/scratchpad/gac/'
W=sum((json.load(open(S+f'audio/w{f}.json')) for f in 'abc'),[]);VO=json.load(open(S+'audio/vo.json'))['vo']
L=["Um franco francês.|Por esse preço,|a Peugeot largou a parte dela|numa fábrica quebrada, na China.","Quase três bilhões de yuans|em dívida.|O coração falhou.","1997.|No meio da crise,|nasce o grupo GAC!","A raiz vinha de longe:|em 1954,|uma oficina de Guangzhou|montou um ônibus na mão.","Aí chegou a Honda.|Mesma fábrica, vida nova:|no primeiro ano de produção,|dez mil Accord.","Depois, veio a Toyota.","Em 2010,|sai o primeiro carro|de marca própria:|o Trumpchi.","Sete anos depois,|nasce a divisão elétrica.|Em menos de cinco anos de produção,|um milhão de carros da Aion.","E um supercarro elétrico que,|segundo a marca,|faz de zero a cem|em 1,9 segundo.","Tem robô trabalhando.|E nasceu ali dentro|um carro que voa.","Só que o pulso caiu:|2025 teve o primeiro prejuízo anual|desde a estreia na bolsa.","E é aqui que o Brasil entra.","Em maio do mesmo ano,|cinco modelos de uma vez.|Já são mais de|dezoito mil emplacados.","Em dezembro de 2026,|ficou pronto em Goiás|o primeiro GAC|montado no Brasil.|Um carro de pré-série.","De um franco|a trinta milhões de veículos.|E o coração continua batendo."]
N={'tres':'3','dez':'10','cem':'100','zero':'0','trinta':'30','dezoito':'18','trumpchi':'trumpt','honda':'ronda','accord':'acordes'}
def n(w):w=unicodedata.normalize('NFD',w.lower());w=re.sub(r'[^a-z0-9]','',''.join(c for c in w if not unicodedata.combining(c)));return N.get(w,w)
out=[]
for i,(a,b,o) in enumerate(VO):
    aw=[w for w in W if a-.35<=w[1]<b-.2 and w[2]>a+.1];ch=L[i].split('|');tk=[(j,w) for j,c in enumerate(ch) for w in c.split()]
    sm=difflib.SequenceMatcher(None,[n(w) for _,w in tk],[n(w[0]) for w in aw],False);t=[None]*len(tk);e=[None]*len(tk)
    for A,B,k in sm.get_matching_blocks():
        for q in range(k):t[A+q],e[A+q]=aw[B+q][1],aw[B+q][2]
    miss=[tk[q][1] for q in range(len(tk)) if t[q] is None]
    if t[0] is None:t[0]=max(a,aw[0][1])
    if t[-1] is None:t[-1]=aw[-1][1]
    q=0
    while q<len(tk):
        if t[q] is None:
            r=q
            while t[r] is None:r+=1
            for z in range(q,r):t[z]=t[q-1]+(t[r]-t[q-1])*(z-q+1)/(r-q+1)
            q=r
        q+=1
    end=aw[-1][2];C=[]
    for j in range(len(ch)):
        ws=[[w,round(max(t[q],a)+o,2)] for q,(jj,w) in enumerate(tk) if jj==j];C.append(dict(w=ws,a=round(ws[0][1]-.06,2)))
    for j,c in enumerate(C):c['b']=round(C[j+1]['a'] if j+1<len(C) else end+o+.45,2)
    out+=C;print(i+1,'faltou:',miss,'|',' / '.join(f"{c['a']}-{c['b']} {' '.join(w for w,_ in c['w'])}" for c in C))
json.dump(out,open(S+'web/a/leg.json','w'),ensure_ascii=False)
# fontes chinesas: só os arquivos com os caracteres usados
import glob,shutil
css=open(S+'npm/node_modules/@fontsource/noto-sans-sc/900.css').read();o=''
for blk in re.findall(r'@font-face\s*{[^}]*}',css):
    ur=re.search(r'unicode-range:([^;}]*)',blk)
    if not ur:continue
    R=[tuple(int(z,16) for z in (r.strip()[2:].split('-')*2)[:2]) for r in ur.group(1).split(',')]
    if any(x<=ord(c)<=y for c in '广汽集团州' for x,y in R):
        f=re.search(r'files/([^)]*?\.woff2)',blk).group(1);shutil.copy(S+'npm/node_modules/@fontsource/noto-sans-sc/files/'+f,S+'web/f/'+f);o+=blk.replace('./files/','')+'\n'
o=re.sub(r',\s*url\([^)]*\.woff\)\s*format\([^)]*\)','',o);open(S+'web/f/sc.css','w').write(o);print(len(o),re.findall(r'url\(([^)]*)',o))
