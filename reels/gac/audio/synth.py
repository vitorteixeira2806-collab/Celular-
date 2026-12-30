# sons sintetizados + edição da trilha + mixagem  -> audio/mix.wav
import numpy as np,json,soundfile as sf,librosa,os,sys
from scipy.signal import fftconvolve,butter,sosfilt,sosfiltfilt
SR=48000;T=117.0;N=int(T*SR);rg=np.random.default_rng(7)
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
