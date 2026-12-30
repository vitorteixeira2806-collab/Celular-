# Trilha final: música reeditada na grade de 2 s + narração + efeitos sintetizados. Gera pre.wav e ../web/a/aud.json, ../web/a/tl.json
import sys,json;sys.path.insert(0,'.')
from synth import *
M=int(N);dry=np.zeros((N+SR*4,2));wet=np.zeros((N+SR*4,2))
def put(x,t,g=.5,pan=0,w=.25):
    i=int(t*SR);L=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.414*g if x.ndim==1 else x*g
    if i<0:L=L[-i:];i=0
    L=L[:len(dry)-i];dry[i:i+len(L)]+=L;wet[i:i+len(L)]+=L*w
# ---- música: (filme0, filme1, origem0)
m,_=librosa.load('m1.mp3',sr=SR,mono=False);m=m.T;OF=lambda s:.05 if s==-1 else .035 if s<16 else .030 if s<32 else .022 # atraso do ataque em cada trecho da origem
ED=[(0,10.62,0),(12,20,48),(20,36,32),(36,44,72),(44,68,48),(68,76,0),(76,84,24),(84,92,40),(92,112.5,72)]
mus=np.zeros((N+SR*4,2));XF=int(.012*SR)
for a,b,s in ED:
    i,j=int(a*SR),int(b*SR);k=int((s+OF(-1 if a==0 else s))*SR);seg=m[max(0,k-XF):k+(j-i)+XF].copy()
    if k-XF<0:seg=np.vstack([np.zeros((XF-k,2)),seg])
    e=np.ones(len(seg));e[:XF*2]=np.linspace(0,1,XF*2);fo=XF*2 if b!=10.62 else int(.05*SR);e[-fo:]*=np.linspace(1,0,fo);q=mus[max(0,i-XF):max(0,i-XF)+len(seg)];seg=seg[-len(q):] if i==0 else seg;e=e[-len(q):] if i==0 else e;mus[max(0,i-XF):max(0,i-XF)+len(seg)]+=seg*e[:,None]
mus/=np.abs(mus).max()
# ---- narração
v,_=librosa.load('n1.mp3',sr=SR,mono=True);v=sosfiltfilt(butter(2,75/(SR/2),'high',output='sos'),v)
VO=[(0,6.2,.55),(6.2,10.25,.66),(10.35,15.5,2.02),(15.5,21.88,4.74),(21.88,28.18,4.96),(28.2,30.0,5.0),(30.0,34.15,14.32),(34.15,40.95,14.52),(40.95,46.65,14.86),(46.65,50.22,15.42),(50.22,56.42,18.5),(56.42,58.1,19.7),(58.1,63.7,19.9),(63.7,70.9,20.4),(70.9,75.55,37.3)]
vo=np.zeros(N+SR*4)
for a,b,o in VO:
    x=v[int(a*SR):int(b*SR)].copy();f=int(.02*SR);x[:f]*=np.linspace(0,1,f);x[-f:]*=np.linspace(1,0,f);i=int((a+o)*SR);vo[i:i+len(x)]+=x
vo/=np.abs(vo).max()
def rmsenv(x,win=.02):k=int(win*SR);return np.sqrt(np.convolve(x**2,np.ones(k)/k,'same')+1e-9)
e=rmsenv(vo);th=.16;g=np.where(e>th,(th/e)**(1-1/2.6),1);g=lp(g,18,1);vo=vo*g;vo=vo+.22*bp(vo,2600,6500)+.10*bp(vo,140,260);vo=norm(vo)*.92
act=(rmsenv(vo,.05)>.02).astype(float);k=int(.12*SR);act=np.convolve(act,np.ones(k),'same')>0;du=lp(act.astype(float),2.6,1).clip(0,1)
# música abre espaço para a voz: -7 dB geral, e mais 5 dB nos médios
sm=np.stack([bp(mus[:,c],500,4200,1) for c in(0,1)],1);mg=np.ones(len(mus))
for a,b,q in((0,10.7,.95),(12,20,1.0),(20,36,.92),(44,68,.95),(68,76,1.15),(76,84,1.0),(84,92,.95),(108,113,1.25)):mg[int(a*SR):int(b*SR)]=q
mg=lp(mg,8,1);mb=(mus-sm*(du*.46)[:,None])*(mg*(1-.54*du))[:,None]
# ---- efeitos
def pele(d):x=thud(d);return norm(x+1.0*norm(bp(np.tanh(4*x),320,1100))) # harmônicos médios: a batida aparece no celular
def lub(t,g=.5):put(pele(.42),t,g,0,.18);put(pele(.36),t+.20,g*.62,0,.18)
for a in(.0,):put(boom(2.2,70,36),a,.32,0,.3)
def coin(t,g=.16,f=2350,d=1.6):q=t_(d);put(norm(sum(a*np.sin(2*np.pi*f*m*q)*np.exp(-q*k) for m,a,k in((1,1,3.4),(1.51,.5,4.6),(2.63,.45,6),(3.9,.3,9)))),t,g,.1,.5)
coin(.05,.20);[coin(.25+i*.23*(1-i*.03),.06*(1-i*.08),2300+40*i,.4) for i in range(8)];coin(2.42,.22,2100);put(whoosh(1.0,240,3200,.6),1.75,.24,.2)
put(wind(6.5,160,700),2.4,.07);put(whoosh(.9,180,2000),4.2,.26);put(clank(2.2,190),4.72,.12,-.3,.7)
for i in range(26):put(tick(1500-30*i,.03),7.1+i*.075,.07,rg.uniform(-.5,.5),.1)
put(pdown(1.6,360),8.1,.20);put(riser(1.0)*.8,9.6,.10);lub(9.78,.55);put(zap(.4),10.32,.14)
bp_=t_(1.33);put(np.sin(2*np.pi*988*bp_)*np.minimum(1,bp_/.004)*np.clip((1.33-bp_)/.01,0,1)*.9,10.64,.13,0,.12)
put(riser(.55),11.45,.20);put(hit(4),12.0,.85,0,.45);put(crash(2.6),12.0,.24,.3,.4);put(whoosh(1.4,3000,300,.1),12.02,.3)
for a in(13.0,14.0,15.0):put(boom(1.2),a,.18)
put(whoosh(.6,300,4200,.85),15.95,.34);put(hit(3.2),16.5,.72,0,.45)
for i,a in enumerate((16.5,16.66,16.82)):put(clank(.9,150+40*i),a,.20,(-.4,0,.4)[i],.3)
put(whoosh(1.9,160,2600,.7),17.7,.40);put(shimmer(1) if 0 else ping(1318,2.6),18.9,.10,.3,.7)
# 1954
for k in range(24):u=(k/24)**.8;put(tick(1700+rg.uniform(-200,200)),20.35+u*1.65,.10,rg.uniform(-.4,.4),.12)
put(sweepn(1.7,[(0,2800),(1,260)],.6)*np.hanning(int(1.7*SR)),20.3,.20);put(thud(),22.06,.5,0,.3);put(whoosh(1.3,140,1500,.5),21.9,.32);put(crackle(4.6,200),22.2,.05,.2,.1)
for a in(22.5,23.0,23.5,24.0,24.5,25.0,25.5,26.0):put(clank(.9,rg.uniform(420,640)),a,.10,rg.uniform(-.5,.5),.45);put(crackle(.35,40),a,.05,0,.1)
# Honda / Toyota
put(whoosh(.7,250,3000),26.5,.32);put(wind(2.6,200,600),26.8,.05);put(pup(.9),29.35,.20,-.2);put(hit(2.6),29.5,.42,0,.4);put(whoosh(1.2,200,3600,.4),29.45,.30)
for i in range(34):put(tick(2200+i*22,.025),30.9+i*.045,.06,rg.uniform(-.6,.6),.08)
put(thud(),32.45,.4);put(whoosh(.5,300,3600),33.0,.32);put(boom(1.8),33.35,.36);put(clank(1.,260),34.3,.12);put(riser(1.6),34.4,.20)
# refrão 1
put(hit(3),36.0,.55,0,.4);put(whoosh(.8,2600,300,.12),36.0,.2)
for a in(37,38,39):put(boom(1.1),a,.12)
put(clank(1.6,210),38.95,.55,0,.5);put(hit(1.6),38.95,.25);put(whoosh(.75,3000,180,.35),39.75,.34);put(hit(1.6),40.28,.38);put(whoosh(.8,180,3600,.75),40.7,.30)
for a in(41.7,42.2,42.7,43.2):put(whoosh(.42,500,5200,.6),a,.26,rg.uniform(-.7,.7))
put(riser(.9),43.1,.16)
# Trumpchi / elétrica
put(hit(3),44.0,.48,0,.4)
for k in range(16):put(tick(1900),44.35+k*.045,.08,-.2,.1)
put(click(.1,900),45.15,.16);put(whoosh(1.1,240,2800,.6),45.2,.26);put(engine(1.6,40,82),45.9,.09);put(whoosh(.55,300,4400),48.2,.34)
put(zap(.7),48.75,.26,-.3);put(zap(.5),49.5,.16,.4);put(whoosh(1.1,240,3400,.6),49.9,.30);put(ev(3.2,120,430),50.1,.10,.1)
for i in range(44):put(tick(1800+i*26,.022),52.1+i*.038,.055,rg.uniform(-.7,.7),.08)
put(hit(1.8),53.78,.34);put(ping(1568,2),53.8,.12,.2,.6)
# supercarro
put(whoosh(.7,240,5000,.7),55.25,.38);put(hit(2.6),55.9,.40,0,.4);put(ev(2.4,150,980),58.03,.26,0,.2);put(riser(1.9),58.08,.18);put(hit(2.6),60.0,.55,0,.4);put(whoosh(.8,5000,300,.15),60.03,.30,.4)
# robô, carro voador
put(whoosh(.45,400,4400),61.65,.30)
for i in range(4):put(thud(.35),62.0+i*.5,.42,(-.25,.25)[i%2],.2);put(servo(.26,240+20*i,330),62.12+i*.5,.05,(.3,-.3)[i%2])
rt=t_(5);put(norm(bp(noise(5),110,1500)*(1+.9*np.sign(np.sin(2*np.pi*31*rt))))*np.minimum(1,rt/1.4)*np.clip((5-rt)/1.4,0,1),63.4,.13,0,.15);put(whoosh(1.6,160,3400,.55),64.3,.44);put(boom(2),65.1,.42);put(whoosh(1.,300,4200,.8),66.9,.26)
# o pulso cai
put(pdown(2.4,520),68.0,.40);put(boom(3,70,26),68.0,.5);lub(69.0,.42);lub(70.9,.34);[put(clank(.5,f),70.3+i*.09,.07,(-.5,.5)[i%2],.5) for i,f in enumerate((900,1240,760,1500,1050,1720))];put(crackle(.9,60),70.35,.10,0,.3);lub(72.9,.26);put(sweepn(2.6,[(0,1500),(1,130)],.5)*np.hanning(int(2.6*SR)),71.4,.24);put(boom(2.6,60,28),73.6,.42);lub(74.95,.24)
# Brasil
put(sweepn(2.4,[(0,200),(.8,2200),(1,1500)],.6)*np.hanning(int(2.4*SR)),75.4,.28);put(ping(1175,2),77.3,.16,-.2,.7);put(boom(1.6),77.3,.30)
for i in range(5):put(whoosh(.36,500,5000,.6),79.0+i*.5-.2,.30,(-.6,.6)[i%2]);put(boom(.9),79.0+i*.5,.26)
for i in range(30):put(tick(2000+i*25,.025),81.6+i*.045,.055,rg.uniform(-.6,.6),.08)
put(thud(),83.0,.35);put(whoosh(1.,200,2600),83.6,.30)
put(ping(784,2),86.95,.16,.1,.6);put(boom(1.4),86.95,.28);put(thud(),88.5,.4);put(thud(),90.0,.4);put(whoosh(.7,240,3600,.7),87.0,.28);put(servo(.6,160,240),88.2,.05,-.4);put(servo(.6,180,280),89.4,.05,.4);put(crackle(3,160),87.4,.05,.3,.1);put(riser(1.9),90.1,.24)
# refrão final
put(hit(3.4),92.0,.70,0,.45);put(crash(2.6),92.0,.18,-.3,.4)
for a in(93,94,95):put(boom(1.1),a,.14)
put(clank(1.6,210),94.95,.55,0,.5);put(hit(1.6),94.95,.25);put(whoosh(.75,3000,180,.35),95.75,.34);put(hit(1.6),96.28,.38);put(whoosh(.8,180,3600,.75),96.7,.30)
for a in(97.75,98.25,98.75,99.25):put(whoosh(.42,500,5200,.6),a,.26,rg.uniform(-.7,.7))
put(ev(2.0,240,900),98.0,.10);put(hit(2),100.0,.40)
for i in range(8):put(boom(.7),100+i*.5,.12);put(whoosh(.32,600,5200,.6),100+i*.5-.16,.18,(-.7,.7)[i%2])
put(hit(2.4),104.0,.44);[put(clank(.8,rg.uniform(420,640)),a,.10,rg.uniform(-.4,.4),.4) for a in(104.0,104.5,105.0)]
put(whoosh(2.2,150,4600,.8),105.3,.44);put(riser(1.8),106.2,.26);put(hit(4),108.0,.62,0,.5)
coin(108.35,.18)
for i in range(40):put(tick(1500+i*40,.024),109.0+1.35*(i/40)**.8,.055,rg.uniform(-.6,.6),.08)
put(boom(2),110.4,.36);coin(110.42,.16,2600);lub(112.0,.6);lub(113.0,.95);lub(114.0,.95);lub(115.0,.9);lub(116.0,.7);put(drone(5.4,110),111.5,.12,0,.4)
put(crackle(1.0,46)*np.linspace(.2,1,int(1.0*SR))[:int(1.0*SR)],111.05,.10,0,.3);put(clank(1.2,330),112.0,.10,0,.5)
r=norm(noise(2.4))*np.exp(-t_(2.4)*2.3);r2=norm(noise(2.4))*np.exp(-t_(2.4)*2.3)
rv=np.stack([fftconvolve(hp(wet[:,0],180),r)[:len(wet)],fftconvolve(hp(wet[:,1],180),r2)[:len(wet)]],1)*.030
vr=np.stack([fftconvolve(vo,r*np.exp(-t_(2.4)*3))[:len(vo)],fftconvolve(vo,r2*np.exp(-t_(2.4)*3))[:len(vo)]],1)*.0045
fx=(dry+rv);fx*=(1-.30*du)[:,None]
fade=np.ones(N+SR*4);k=int(116.2*SR);fade[k:N]=np.linspace(1,0,N-k);fade[N:]=0
out=(mb*.62+fx*.60+(vo[:,None]*.86+vr))*fade[:,None];out=np.stack([hp(out[:,c],28) for c in(0,1)],1)[:N]
pk=np.abs(out).max();print('pico',round(pk,2));sf.write('pre2.wav',out/pk*.95,SR,subtype='PCM_24')
for n,x in(('voz',vo),('mus',mb.mean(1)),('fx',fx.mean(1))):print(n,' '.join(f'{20*np.log10(np.sqrt((x[int(a*SR):int((a+4)*SR)]**2).mean())+1e-6):.0f}' for a in range(0,116,4)))
# ---- dados para a imagem (30 qps): energia, grave e forma de onda da música
F=int(T*30);mm=mb.mean(1)+.5*fx.mean(1);low=np.abs(lp(mm,130));R=[];K=[];Wv=[]
for f in range(F):
    i=int(f/30*SR);R.append(np.sqrt((mm[max(0,i-800):i+800]**2).mean()));K.append(np.sqrt((lp(mm[max(0,i-2400):i+800],130)[-1600:]**2).mean()) if i>2400 else 0)
    w=mm[i:i+4096];w=np.pad(w,(0,4096-len(w)));Wv.append(w[::64])
R=np.array(R)/np.percentile(R,99);K=np.array(K)/np.percentile(K,99);Wv=np.array(Wv);Wv/=np.percentile(np.abs(Wv),99.5)
json.dump(dict(rms=[round(float(min(x,1.2)),3) for x in R],kick=[round(float(min(x,1.2)),3) for x in K],wave=''.join(chr(48+int(np.clip(x*35+36,0,72))) for x in Wv.ravel())),open('../v2/web/a/aud.json','w'))
json.dump(dict(vo=VO),open('vo2.json','w'))
