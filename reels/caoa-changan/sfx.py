# sons sintetizados + edição da trilha + mixagem  -> audio/mix.wav
import numpy as np,json,soundfile as sf,librosa,os,sys
from scipy.signal import fftconvolve,butter,sosfilt,sosfiltfilt
SR=48000;T=232.04;N=int(T*SR);rg=np.random.default_rng(7)
def bp(x,lo,hi,o=2):return sosfilt(butter(o,[max(lo,20)/(SR/2),min(hi,SR*.49)/(SR/2)],'band',output='sos'),x)
def lp(x,f,o=2):return sosfilt(butter(o,f/(SR/2),'low',output='sos'),x)
def hp(x,f,o=2):return sosfilt(butter(o,f/(SR/2),'high',output='sos'),x)
def t_(d):return np.arange(int(d*SR))/SR
def noise(d):return rg.standard_normal(int(d*SR))
def norm(x):return x/(np.abs(x).max()+1e-9)
def sweepn(d,f,w=.5):# ruído com banda móvel; f = lista de (pos 0..1, Hz)
    x=noise(d);S=librosa.stft(x,n_fft=1024,hop_length=256);fr=np.maximum(librosa.fft_frequencies(sr=SR,n_fft=1024),20);n=S.shape[1];c=np.interp(np.linspace(0,1,n),[a for a,_ in f],[np.log2(b) for _,b in f]);g=np.exp(-((np.log2(fr)[:,None]-c[None])/w)**2);return norm(librosa.istft(S*g,hop_length=256,length=len(x)))
def env(d,a,r,p=1.5):t=t_(d);return np.minimum(1,t/max(a,1e-4))*np.clip((d-t)/r,0,1)**p
def whoosh(d=.9,lo=250,hi=2600,pk=.5):t=t_(d)/d;e=np.where(t<pk,(t/pk)**2.2,((1-t)/(1-pk))**1.8);return sweepn(d,[(0,lo),(pk,hi),(1,lo*1.3)],.75)*e
def boom(d=3,f0=92,f1=34):t=t_(d);ph=2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-t*9))/SR;return norm(np.tanh(np.sin(ph)*np.exp(-t*1.5)*1.8)+.35*lp(noise(d),190)*np.exp(-t*4))
def crash(d=2.6):t=t_(d);return norm(hp(noise(d),1800)*np.exp(-t*2.6)+.6*bp(noise(d),300,1800)*np.exp(-t*7))
def hit(d=3):return norm(boom(d)+.34*crash(d)[:int(d*SR)] if d<=2.6 else boom(d)+.34*np.pad(crash(2.6),(0,int(d*SR)-int(2.6*SR))))
def riser(d):t=t_(d)/d;s=sum(np.sin(2*np.pi*np.cumsum(f*2**(t*1.6))/SR) for f in(110,165.3,220.7));return norm(sweepn(d,[(0,300),(1,6500)],.6)*t**2.4+.22*s*t**2)
def tick(f=2600,d=.03):t=t_(d);return(np.sin(2*np.pi*f*t)*.6+noise(d)*.5)*np.exp(-t*220)
def ping(f=880,d=1.3):t=t_(d);return norm(sum(a*np.sin(2*np.pi*f*m*t)*np.exp(-t*k) for m,a,k in((1,1,3.2),(2.01,.4,5),(3.02,.18,8))))*np.minimum(1,t/.004)
def click(d=.12,f=1400):t=t_(d);return norm(bp(noise(d),f*.6,f*2.4)*np.exp(-t*70)+.7*np.sin(2*np.pi*150*t)*np.exp(-t*45))
def thud(d=.5):t=t_(d);return norm(np.sin(2*np.pi*(62+70*np.exp(-t*50))*t)*np.exp(-t*13)+.5*lp(noise(d),900)*np.exp(-t*38))
def clank(d=1.4,f=520):t=t_(d);return norm(sum(a*np.sin(2*np.pi*f*m*t+m)*np.exp(-t*k) for m,a,k in((1,.7,5),(2.76,.9,6),(5.4,.6,9),(8.93,.4,14))))
def shimmer(d):x=np.zeros(int(d*SR));t=t_(d)/d
def grains(d,n,lo,hi,sh=lambda u:np.sin(np.pi*u)):
    x=np.zeros(int(d*SR)+4000)
    for _ in range(n):
        u=rg.random();
        if rg.random()>sh(u):continue
        f=np.exp(rg.uniform(np.log(lo),np.log(hi)));L=int(SR*rg.uniform(.008,.05));tt=np.arange(L)/SR;i=int(u*d*SR);x[i:i+L]+=np.sin(2*np.pi*f*tt)*np.hanning(L)*rg.uniform(.2,1)
    return norm(x[:int(d*SR)])
def pdown(d=.7,f=420):t=t_(d);return norm(np.sin(2*np.pi*np.cumsum(f*np.exp(-t*4.5)+30)/SR)*np.exp(-t*4)+.5*click(.12)[0]*0+np.pad(click(.12),(0,int(d*SR)-int(.12*SR)))*.9)
def pup(d=.8):t=t_(d);b=np.sign(np.sin(2*np.pi*60*t))*.3+np.sin(2*np.pi*120*t)*.5;g=(rg.random(int(d*22)+1)>.45).astype(float);e=np.repeat(g,int(SR/22))[:len(t)];e=np.pad(e,(0,len(t)-len(e)),constant_values=1);return norm(lp(b*e,2400)*(1-t/d)+np.pad(click(.12),(0,len(t)-int(.12*SR))))
def drone(d,f=55):t=t_(d);return norm(sum(np.sin(2*np.pi*f*m*t+3*np.sin(2*np.pi*.11*m*t))*a for m,a in((1,1),(1.5,.4),(2.005,.35),(3.01,.12)))+.25*lp(noise(d),300))*np.minimum(1,t/1.5)*np.clip((d-t)/1.5,0,1)
def wind(d,lo=200,hi=900):k=8;f=[(i/k,np.exp(rg.uniform(np.log(lo),np.log(hi)))) for i in range(k+1)];return sweepn(d,f,.9)*env(d,.8,1.,1)
def crackle(d,n):x=np.zeros(int(d*SR)+2000);[x.__setitem__(slice(i,i+300),x[i:i+300]+noise(300/SR)[:300]*np.exp(-np.arange(300)/60)*rg.uniform(.1,1)) for i in (rg.random(n)*d*SR).astype(int)];return norm(hp(x[:int(d*SR)],700))
def ev(d,f0,f1):t=t_(d);u=np.clip(t/3.9,0,1);f=f0+(f1-f0)*(1-(1-u)**1.35);ph=2*np.pi*np.cumsum(f)/SR;return norm(np.sin(ph)+.45*np.sin(ph*2.01)+.3*np.sin(ph*.5)+.16*np.sin(ph*5.03)+.35*sweepn(d,[(0,300),(.85,3200),(1,2500)],.9)*u**1.5)*np.minimum(1,t/.12)*np.clip((d-t)/.35,0,1)
def engine(d,r0,r1):t=t_(d);f=np.interp(t/d,[0,.35,1],[r0,r1*.8,r1]);ph=2*np.pi*np.cumsum(f)/SR;return norm(np.tanh(2.2*sum(np.sin(ph*m)/m for m in(1,2,3,4,6)))+.3*bp(noise(d),200,1500)*(1+np.sin(ph)))*env(d,.1,.5,1)
def zap(d=.5):t=t_(d);return norm(bp(noise(d),2500,11000)*(rg.random(len(t)//400+1)>.4).repeat(400)[:len(t)]*np.exp(-t*4)+.3*np.sign(np.sin(2*np.pi*120*t))*np.exp(-t*6))
def servo(d,f0,f1):t=t_(d);ph=2*np.pi*np.cumsum(f0+(f1-f0)*np.sin(np.pi*t/d))/SR;return lp(np.sign(np.sin(ph)),3000)*.6*env(d,.03,.08,1)
dry=np.zeros((N+SR*4,2));wet=np.zeros((N+SR*4,2));amb=np.zeros((N+SR*4,2))
def put(x,t,g=.5,pan=0,w=.25,bus=None):
    i=int(t*SR);L=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.414*g if x.ndim==1 else x*g
    if i<0:L=L[-i:];i=0
    L=L[:len(dry)-i];(bus if bus is not None else dry)[i:i+len(L)]+=L;wet[i:i+len(L)]+=L*w
def odo(t,d=1.0,n=16,g=.10):
    for k in range(n):u=1-(1-k/n)**.42;put(tick(1900+rg.uniform(-200,200)),t+u*d*1.0,g*(1-.4*k/n),rg.uniform(-.4,.1),.12)
    put(click(.1,900),t+d,g*1.6,-.2,.2)
def ext(name,t,g,pan=0,w=.15,a=None,b=None,fi=.05,fo=.4):
    p=f'audio/sfx/{name}.wav'
    if not os.path.exists(p):print('sem',name);return
    y,_=librosa.load(p,sr=SR,mono=True);y=y[int((a or 0)*SR):int(b*SR) if b else None];y=norm(y);m=len(y);e=np.minimum(1,np.arange(m)/(fi*SR))*np.clip((m-np.arange(m))/(fo*SR),0,1);put(y*e,t,g,pan,w)
def build():
    put(drone(8.2,55),0,.20);put(wind(6),0,.05)
    put(whoosh(2.4,500,5200,.45),4.85,.30,.3);put(grains(3.0,1500,2500,9000),4.95,.13,.2,.5);put(riser(1.55),6.42,.30);put(hit(3.4),7.98,.62,0,.45);put(ping(1318,2.4),7.98,.10,0,.6)
    put(whoosh(.6,300,3000,.7),10.95,.22,.2);put(ping(660,1.8),11.45,.16,.3,.6);put(whoosh(.9,200,2400),14.45,.32);put(whoosh(.55,900,3800),15.45,.16,.4)
    for a,d,n in((16.75,1.7,19),(19.45,.7,9),(20.0,.4,4)):
        for k in range(n):put(click(.09,2100+rg.uniform(-300,300)),a+d*(k+rg.uniform(0,.4))/n,.12,.35,.1)
    for a in(21.75,21.91,22.09,22.2):put(pdown(.5,300),a,.26,-.2)
    put(thud(),22.0,.8,.35,.3);put(clank(.5,240),22.0,.05,.3);put(sweepn(.32,[(0,2500),(1,5200)],.5)*env(.32,.05,.1),27.55,.10,.3)
    put(pup(1.0),28.05,.20,-.3);put(thud(),28.49,.8,.35,.3);put(whoosh(.7,500,3400),29.3,.22,.3)
    put(whoosh(1.1,200,3200,.85),31.15,.30);put(hit(2.8),32.24,.52,0,.4);put(whoosh(1.0,400,2600),33.3,.18,.6)
    put(sweepn(3.6,[(0,180),(.5,700),(1,300)],.8)*np.hanning(int(3.6*SR)),34.7,.24);put(ping(988,2),38.2,.18,.2,.7)
    odo(13.2);odo(37.1,2.5,30);put(whoosh(1.4,160,1500,.5),41.2,.34);put(crackle(5,260),41.5,.07,.2,.1);ext('forja',41.5,.24,.2)
    put(whoosh(1.5,150,2200,.4),44.9,.36);put(crackle(1.6,240),45.0,.13);odo(45.3);put(wind(6.5,180,600),44.9,.10);put(sweepn(6,[(0,500),(.5,420),(1,520)],.7)*(.55+.45*np.sin(2*np.pi*.37*t_(6)))*env(6,1,1),45.2,.06)
    put(whoosh(.55,400,4200,.5),50.72,.36);[put(ping(f,1.2),a,.13,p,.6) for a,f,p in((51.1,784,.7),(51.5,880,.6),(51.8,988,.4))];put(sweepn(2.6,[(0,400),(1,900)],.4)*np.hanning(int(2.6*SR)),51.5,.10);put(boom(2),54.12,.34);put(ping(1175,2),54.12,.14,-.3,.7)
    put(clank(1.6,310),57.5,.10,0,.5)
    for k in range(9):put(clank(.18,900),59.0+k*.09*(1-k*.03),.06)
    put(hit(1.8),59.5,.34);put(whoosh(.95,250,3400,.7),60.05,.36);odo(61.0,.9);ext('jipe',60.5,.30,-.1,.1)
    if not os.path.exists('audio/sfx/jipe.wav'):put(engine(4.2,34,62),60.4,.12)
    put(whoosh(.55,400,4000),64.22,.32);odo(64.8,.9);put(whoosh(1.2,140,1300,.4),68.95,.24)
    for a in(69.35,69.7):put(sweepn(.9,[(0,1200),(.5,3400),(1,1500)],.6)*env(.9,.15,.3),a,.12,-.1 if a<69.5 else .2)
    put(drone(4.6,55),70.0,.07);put(whoosh(1.0,200,3600,.7),73.25,.36);put(engine(5.2,38,96),76.4,.10);put(riser(1.0),75.55,.14)
    for a in(78.37,79.29,79.91,80.69):put(whoosh(.7,220,2600,.62),a-.05,.24,rg.uniform(-.3,.3));put(thud(.3),a,.10)
    odo(81.85);put(whoosh(1.6,150,900),81.6,.2);[put(servo(.28,180+30*k,260+30*k),83.0+k*.2,.05,-.3+.1*k) for k in range(8)];[put(tick(1500),84.0+i*.05,.09,-.5+i*.08) for i in range(13)]
    odo(86.35);put(whoosh(1.3,200,1600,.9),87.1,.2);put(clank(1.8,390),88.36,.20,0,.5);put(thud(),88.36,.42)
    put(zap(.6),91.45,.26);n=bp(noise(10.4),900,7000);put(norm(n)*env(10.4,.2,.2),91.6,.020);put(norm(np.sin(2*np.pi*60*t_(10.4))+.4*np.sin(2*np.pi*180*t_(10.4)))*env(10.4,.3,.2),91.6,.022);odo(92.3,1.4,22);put(zap(.25),97.15,.10);put(pdown(1.0,900),101.4,.34)
    put(sweepn(3.6,[(0,160),(1,1500)],.45)*(t_(3.6)/3.6)**1.6,102.95,.08);put(riser(1.6),104.95,.08);odo(103.8,1.3);put(hit(2.6),106.56,.24,0,.4)
    put(wind(11,250,600),107.2,.045);[put(np.sin(2*np.pi*f*t_(.05))*np.hanning(int(.05*SR)),107.8+k*.23+rg.uniform(0,.05),.012,.5) for k in range(22) for f in(4300,)]
    for a in(112.6,113.5,114.5,116.4):put(pdown(.9,330),a,.20,rg.uniform(-.5,.5),.4)
    put(boom(2.2,60,28),118.0,.5,0,.4);put(zap(.35),120.22,.20);put(crackle(1.2,90),120.3,.08);put(sweepn(1.9,[(0,300),(1,1900)],.4)*np.hanning(int(1.9*SR)),120.9,.16);put(ping(523,1.8),122.65,.12,0,.6);put(whoosh(.8,180,900),123.3,.16)
    put(bp(noise(8.8),250,1400)*env(8.8,1.5,.6,1)*(.7+.3*np.sin(2*np.pi*.6*t_(8.8))),125.2,.018,0,.6);odo(126.7)
    for a in(131.85,132.35):put(sweepn(1.0,[(0,2200),(.3,3600),(.6,2400),(1,3900)],.4)*env(1.,.1,.3),a,.10,-.2 if a<132 else .2)
    put(riser(2.0),131.84,.34);put(hit(3.6),133.84,.52,0,.5);put(crash(2.6),133.84,.09,0,.5);ext('aplauso',133.95,.26,0,.3,fi=.25,fo=1.2)
    put(whoosh(.95,220,3200),136.95,.34);put(drone(5.5,82),137.6,.10);put(whoosh(.7,300,2000),140.3,.16);put(whoosh(.55,500,4500),143.0,.38);put(ev(4.15,140,1250)*np.interp(t_(4.15),[0,2.9,3.4,4.15],[.55,.55,1,1]),143.31,.20,0,.2);put(riser(3.9),143.31,.07);put(hit(2.6),147.21,.60,0,.4)
    put(whoosh(.9,250,3200),148.15,.34);ext('robo',148.6,.26,.1,.2)
    [put(zap(rg.uniform(.25,.6)),a,.08,rg.uniform(-.6,.6)) for a in(149.4,150.9,152.2,153.3,154.6)];odo(150.0)
    for i in range(5):put(thud(.6),157.0+i*.13,.40+.06*i,-.6+.3*i,.3)
    put(whoosh(.7,300,2200),156.55,.18);[put(servo(.2,240,330),160.05+i*.1,.05,-.3) for i in range(5)];[put(tick(1300+u*1700,.025),161.35+1.4*u,.09,-.3+u*.9) for u in np.linspace(0,1,46)];put(thud(),162.76,.34);put(ping(784,1.4),162.76,.12,0,.5)
    put(whoosh(1.0,220,3600,.6),163.4,.38);put(hit(2.4),165.32,.40,0,.35);put(whoosh(.6,300,2400),170.1,.18)
    put(whoosh(1.4,160,1100),173.2,.20);put(wind(10,220,700),173.8,.035);put(grains(3.4,1500,2300,8500,lambda u:u**.8),178.7,.04,.1,.6);put(ping(659,2.6),182.75,.16,.1,.8);put(ping(988,2.6),182.87,.10,.1,.8)
    for a in(184.3,188.9):put(whoosh(.55,400,4200),a,.40)
    # carros reais: relé + zumbido dos faróis, faixa de luz, corte lateral e linhas de energia do híbrido
    for a,p in((137.37,.1),(163.92,.1),(184.67,.3),(189.27,.1)):put(pup(.5),a,.085,p,.2);put(ping(1760,1.1),a+.42,.05,p,.7)
    for a,d in((138.2,1.1),(164.3,1.0),(184.95,.9),(189.55,.9)):put(whoosh(d,500,5200,.55),a,.12,.2,.35)
    put(whoosh(.5,400,4200),168.45,.32)
    for a,f0,f1,p in((191.45,300,900,-.3),(192.45,700,2600,-.2)):put(sweepn(.95,[(0,f0),(1,f1)],.5)*(t_(.95)/.95)**1.2,a,.13,p,.3);put(ping(587 if a<192 else 880,1.5),a+.93,.09,0,.7)
    for a in(187.44,190.12):put(hit(2.0),a,.36,0,.3)
    [put(tick(1700+rg.uniform(-500,900),.02),195.3+2.9*(1-(1-u)**.55),.055,-.8+1.6*rg.random(),.1) for u in np.linspace(0,1,150)];put(ping(880,1.8),198.2,.14,0,.6)
    odo(200.5);[put(ping(587*2**(k/12),.7),202.85+i*.11,.08,-.1+i*.09,.4) for i,k in enumerate((0,2,4,7,9,12,14,16))];[put(hit(1.6),a,.24,.4,.3) for a in(205.68,206.23)];[put(tick(1900+i*9,.02),207.15+i*.011,.05,.2+i*.006,.1) for i in range(100)]
    put(whoosh(1.4,160,1500),210.0,.30);ext('forja',210.4,.12,.1,fo=1.2);put(whoosh(1.0,200,900),213.3,.14);put(whoosh(1.5,180,2800,.45),216.65,.32);put(sweepn(3.2,[(0,250),(1,1500)],.5)*(t_(3.2)/3.2)**1.4,217.3,.18);put(riser(1.9),219.36,.28);put(hit(4),221.26,.48,0,.55);put(ping(1318,3),221.26,.10,0,.8);put(ping(1976,3),221.4,.05,0,.8)
def reverb(x,d=2.6):
    n=int(d*SR);t=np.arange(n)/SR;out=np.zeros_like(x)
    for ch in(0,1):ir=lp(hp(rg.standard_normal(n),180),6500)*np.exp(-t*2.9);ir[:int(.018*SR)]=0;ir/=np.sqrt((ir**2).sum());out[:,ch]=fftconvolve(x[:,ch],ir)[:len(x)]
    return out
def musica():
    y,_=librosa.load('audio/music.mp3',sr=SR,mono=False);y=y.T;m=np.zeros((N+SR*4,2))
    def seg(t0,t1,m0,fi,fo,g=1.):# toca de t0-fi/2 a t1+fo/2, com música m0 em t0
        a=t0-fi/2;b=t1+fo/2;n=int((b-a)*SR);s=int((m0-fi/2)*SR);x=np.zeros((n,2));q=y[max(s,0):s+n];o=max(-s,0);x[o:o+len(q)]=q[:n-o];k=np.arange(n)/SR;e=np.sin(np.pi/2*np.minimum(1,k/fi))*np.sin(np.pi/2*np.clip((b-a-k)/fo,0,1));i=int(a*SR);L=min(n,len(m)-max(i,0));j=max(-i,0);m[max(i,0):max(i,0)+L-j]+=(x*e[:,None]*g)[j:L]
    off=11.90-7.98;beat=60/99.4*8
    # refina o ponto de repetição por correlação
    best=None;mn=lp(y.mean(1),6000)[::4];s4=SR//4
    for ta in np.arange(40,58,.25):
        A=mn[int((ta+off-.6)*s4):int((ta+off+.6)*s4)]
        for dl in np.arange(-.05,.0501,.0025):
            p=ta+off-beat+dl;B=mn[int((p-.6)*s4):int((p-.6)*s4)+len(A)];c=float((A*B).sum()/np.sqrt((A*A).sum()*(B*B).sum()))
            if best is None or c>best[0]:best=(c,ta,p)
    print('emenda',best);c,ta,p=best;off2=p-ta
    seg(0.05,ta,off+.05,.1,.12);seg(ta,73.75,p,.12,.5);seg(73.75,118.5,73.75,.5,.4);seg(118.6,209.6,118.6-.74,.4,.35);seg(209.6,221.1,174.06,.35,.25,1.15);seg(221.26-.12,231.8,133.10-.12,.06,.4,1.05)
    k=np.arange(len(m))/SR;m*=np.interp(k,[0,226.7,231.7,240],[1,1,0,0])[:,None];return m
def follow(x,a=.02,r=.35):# envelope p/ ducking
    h=480;e=np.abs(x)[:len(x)//h*h].reshape(-1,h).max(1);o=np.zeros_like(e);s=0;ka=np.exp(-h/SR/a);kr=np.exp(-h/SR/r)
    for i,v in enumerate(e):s=max(v,0)+(s-v)*(ka if v>s else kr);o[i]=s
    return np.interp(np.arange(len(x)),np.arange(len(o))*h,o)
def main():
    build();fx=dry+reverb(wet)*.9;mu=musica();vo,_=sf.read('audio/vo_raw.wav');vo=np.pad(vo,(0,max(0,N+SR*4-len(vo))))[:N+SR*4];A,B,D=int(221.2*SR),int(222.75*SR),int(.3*SR);sg=vo[A:B].copy();vo[A:B]=0;vo[A+D:B+D]=sg
    vo=hp(vo,75);pres=bp(vo,2500,6000,1);vo=vo+.18*pres;rv=np.sqrt((vo[np.abs(vo)>.02]**2).mean());vo=vo/rv*10**(-18.5/20)
    W=json.load(open('audio/tl.json'))['words'];ph=[]
    for w in W:
        if ph and w[0]-ph[-1][1]<=.25:ph[-1][1]=w[1]
        else:ph.append([w[0],w[1]])
    lv=[]
    for a,b in ph:q=vo[int(a*SR):int(b*SR)];q=q[np.abs(q)>.01];lv.append(20*np.log10(np.sqrt((q**2).mean())+1e-9) if len(q) else np.nan)
    md=np.nanmedian(lv);k=np.arange(len(vo))/SR
    for (a,b),l in zip(ph,lv):
        g=float(np.clip(md-l,-2,6)) if l==l else 0
        vo=vo*10**(np.interp(k,[a-.08,a,b,b+.08],[0,g,g,0])/20)
    for a,b,g in((106.38,107.05,4),(112.45,113.9,1),(143.3,146.4,2.5),(181.2,182.65,3),(222.3,222.85,3)):vo=vo*10**(np.interp(k,[a-.08,a,b,b+.08],[0,g,g,0])/20)
    print('frases',len(ph),'ganho',[round(float(np.clip(md-l,-2,6)),1) for l in lv])
    lev=follow(vo);thr=10**(-18.5/20);du=1-.66*np.clip(lev/(thr*1.1),0,1)**.55;print('ducking min dB',20*np.log10(du.min()))
    rm=np.sqrt((mu[int(20*SR):int(60*SR)]**2).mean());mu=mu/rm*10**(-21.5/20)
    vs=np.stack([vo,vo],1);vr=reverb(vs*.5,1.2)*.035
    parts={'vo':vs+vr,'mu':mu*du[:,None],'fx':fx*(.6+.4*du)[:,None]*.95}
    mix=sum(parts.values())[:N];
    def soft(x):a=np.abs(x);return np.where(a<.6,x,np.sign(x)*(.6+.38*np.tanh((a-.6)/.38)))
    sf.write('audio/pre.wav',soft(mix*1.15).astype(np.float32),SR)
    np.save('audio/dbg.npy',np.stack([np.sqrt((p[:N//4800*4800].reshape(-1,4800,2)**2).mean((1,2))) for p in parts.values()]))
if __name__=='__main__':main()
