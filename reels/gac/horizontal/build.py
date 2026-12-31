# monta web/film.js (horizontal) a partir do filme vertical: troca blocos inteiros por função
import re
G='/tmp/claude-0/s/180113839707/scratchpad/gac/'
src=open(G+'v2/web/film.js').read().split('\n')
blocks=[];inS=False
for l in src:
    if inS:
        blocks[-1].append(l);inS=not l.startswith('];');continue
    if l.startswith('const S=['):blocks.append([l]);inS=True;continue
    if (l.startswith(' ') or l=='}') and blocks:blocks[-1].append(l)
    else:blocks.append([l])
blocks=['\n'.join(b) for b in blocks]
def find(p):
    r=[i for i,b in enumerate(blocks) if b.startswith(p)];assert len(r)==1,(p,r);return r[0]
def rep(p,new):blocks[find(p)]=new.strip('\n')
def sub(p,*prs):
    i=find(p)
    for a,b in prs:
        assert blocks[i].count(a)>=1,(p,a);blocks[i]=blocks[i].replace(a,b)
new=open(G+'h/cenas_h.js').read()
for part in re.split(r'\n?//@@ ',new)[1:]:
    head,body=part.split('\n',1)
    if head.startswith('DEL '):blocks[find(head[4:])]=''
    else:rep(head.strip(),body)
sub('function el(',("d.style.width='1080px'","d.style.width='1920px'"))
sub('function wave(',("-20+u*1120","-20+u*1960"))
sub('function dust(',("(rnd(i)*1200+Math.sin(t*.6+i)*30*z)%1080","(rnd(i)*2100+Math.sin(t*.6+i)*30*z)%1920"),("%2000+2000)%2000-40","%1160+1160)%1160-40"),("rnd(i*7.7)*2000","rnd(i*7.7)*1160"))
sub('function radial(',("1300*ph*ph","1500*ph*ph"))
sub('function ecg(',("o.v||560,xh=o.xh??860","o.v||800,xh=o.xh??1560"))
sub('function grade(',("cc*o.d-430,r*o.d-300","cc*o.d-850,r*o.d-200"))
sub('function cred(',("y=1268","y=1012"))
sub('function coin(',('x.globalAlpha=o.a??1;','{const A=o.a??1;x.globalAlpha=A<1?1-(1-A)**.1:1;}'),("'rgba(255,246,230,.34)'",'`rgba(255,246,230,${(.42*Math.sin(Math.PI*s)).toFixed(3)})`'),("'rgba(255,60,70,0)'","'rgba(255,60,70,0)'"))
out='\n'.join(b for b in blocks if b!='')
open(G+'h/web/film.js','w').write(out+'\n')
print('ok',len(out),'restos verticais:',sorted(set(re.findall(r'\b(1920|1080|1090|1930|1356|1238|1215)\b',out))))
