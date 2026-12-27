# legendas .srt com o texto correto e os tempos medidos na narração
import json,difflib,re,unicodedata
P=["Esta história começa com um carro... que nunca foi entregue. Campina Grande, Paraíba. O ano é 1979. O médico Carlos Alberto de Oliveira Andrade compra um Ford Landau. Mas a concessionária quebra, antes de entregar o carro. Ele, então, faz uma proposta ousada: em vez do Landau... fica com a loja. Das iniciais do seu nome, nasce a CAOA.",
"Do outro lado do mundo, corre uma história bem mais antiga. China, 1862. Em Xangai, nasce uma oficina de canhões. Em 1937, com a invasão japonesa, a fábrica recebe a ordem de partir: mais de quatro mil toneladas de máquinas seguem para Chongqing, no interior do país. E ali, os canhões dão lugar às rodas. Em 1958, o primeiro jipe. Em 1984, os primeiros veículos com um novo nome: Changan. Em português... segurança duradoura.",
"No Brasil, a CAOA acelera. Cresce com a Ford, traz a Renault, a Subaru e a Hyundai. Em 2007, abre a própria fábrica, em Anápolis, Goiás. E em 2017, faz a sua primeira aposta chinesa: a Chery. Pouca gente lembra, mas a Changan já tinha passado por aqui. Em 2006, com outro nome, trouxe pequenos utilitários. Anos depois, saiu de cena.",
"Em 2019, os dois caminhos se cruzam. Executivos da CAOA viajam até Chongqing, e as conversas começam. Aí, vem a pandemia. E, em 2021, a perda do fundador. Tudo para. Mas a ideia sobrevive. E os filhos assumem o volante.",
"Vinte de novembro de 2025. No palco do Salão do Automóvel de São Paulo, o acordo é assinado. Nasce a CAOA Changan. O primeiro carro é o Avatr 11: elétrico, 585 cavalos. De zero a cem... em 3,9 segundos.",
"Quatro meses depois, 26 de março de 2026. Em Anápolis, a fábrica entra em uma nova era: um ciclo de cinco bilhões de reais em investimentos. Os robôs passam de 42 para 209. E da linha sai o UNI-T: o primeiro Changan feito no Brasil. Motor turbo flex, de 180 cavalos.",
"Em maio, a marca abre as portas em Campina Grande. A mesma cidade onde, 47 anos antes... um carro não foi entregue. E os lançamentos não param. Em junho, o CS75. Em setembro, o CS55, com o primeiro híbrido plug-in flex da Changan no mundo. Até novembro, já são mais de onze mil carros emplacados.",
"Para 2027, a promessa é de oito lançamentos, duas novas marcas, Deepal e Nevo, e até cem pontos de venda. De uma oficina de canhões, em Xangai... a um carro que nunca chegou, na Paraíba. Duas histórias. Uma só estrada. CAOA Changan."]
nm=lambda s:re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode())
W=json.load(open('audio/tl.json'))['words'];asr=[nm(w[2]) for w in W];tx=' '.join(P).split();can=[nm(w) for w in tx]
t=[None]*len(tx);sm=difflib.SequenceMatcher(None,can,asr,autojunk=False)
for tag,a,b,c,d in sm.get_opcodes():
    if tag=='delete':continue
    n=b-a;m=d-c
    if n==0:continue
    s,e=W[c][0],W[d-1][1]
    for i in range(n):
        if tag=='equal':t[a+i]=(W[c+i][0],W[c+i][1])
        else:t[a+i]=(s+(e-s)*i/n,s+(e-s)*(i+1)/n)
for i in range(len(t)):
    if t[i] is None:p=t[i-1][1];t[i]=(p,p+.2)
cues=[];cur=[];
def fl():
    global cur
    if cur:cues.append(cur);cur=[]
for i,w in enumerate(tx):
    cur.append(i);s=' '.join(tx[j] for j in cur);gap=(t[i+1][0]-t[i][1]) if i+1<len(tx) else 9
    if re.search(r'[.!?]$',w) and (gap>.18 or w.endswith('...')) or (len(s)>46 and re.search(r'[,:]$',w)) or len(s)>66:fl()
fl()
def wrap(s):
    if len(s)<=42:return s
    k=min((abs(len(s)/2-m.start()),m.start()) for m in re.finditer(' ',s))[1];return s[:k]+'\n'+s[k+1:]
f=lambda x:f"{int(x//3600):02}:{int(x//60%60):02}:{int(x%60):02},{int(round(x%1*1000))%1000:03}"
o=[];n=len(cues)
for k,cu in enumerate(cues):
    a=t[cu[0]][0]-.05;b=t[cu[-1]][1]+.45
    if k+1<n:b=min(b,t[cues[k+1][0]][0]-.09)
    b=max(b,a+.8);o.append(f"{k+1}\n{f(a)} --> {f(b)}\n{wrap(' '.join(tx[j] for j in cu))}\n")
open('caoa-changan.srt','w').write('\n'.join(o));print(n);print('\n'.join(o)[:1500]);print(max(max(len(l) for l in c.split('\n')[2:4]) for c in o))
