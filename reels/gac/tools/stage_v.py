# Palco de estúdio vertical com a FOTO REAL do carro (recorte da foto; fundo, luz, sombra e reflexo são edição; placas cobertas).
import cv2,numpy as np,sys
S='/tmp/claude-0/s/180113839707/scratchpad/gac/';K=1.5;W,H=int(1080*K),int(1920*K)
yy,xx=np.mgrid[0:H,0:W].astype('f');rg=np.random.default_rng(7)
def bl(a,s):
    if s<14:return cv2.GaussianBlur(a,(0,0),s)
    f=max(1,int(s/6));q=cv2.resize(a,(a.shape[1]//f,a.shape[0]//f),interpolation=cv2.INTER_AREA);return cv2.resize(cv2.GaussianBlur(q,(0,0),s/f),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR)
RD=np.array([44,30,232],'f')/255;CY=np.array([255,225,70],'f')/255
C={
'ssr':dict(p='ssr_a',dst=(-22,1108),by=1262,ct=[(1200,1037),(1738,586),(384,1037),(845,1152)],ex=.92,gamma=1.12,sat=1.0,th=(.16,.10,.55),lo=.5,
  li=[[(278,775),(330,797),(400,820),(500,838),(620,842),(740,835),(860,818),(945,800)],[(945,800),(985,760),(1020,715),(1055,652)],[(120,632),(140,690),(178,728)]],lw=7),
'aionv':dict(p='aionv_e',dst=(36,1044),by=1230,ct=[(1026,1266),(1746,1104),(276,1176)],ban=[(188,897),(436,917),(431,1010),(187,989)],ex=.86,gamma=1.1,sat=1.0,th=(.10,.38,.62),lo=.5),
'aiony':dict(p='aiony_a',dst=(36,1044),by=1210,ct=[(1014,984),(210,756),(1740,850)],ban=[(1631,648),(1761,620),(1759,716),(1628,747)],ex=.80,gamma=1.25,sat=.8,th=(.75,.62,.20),lo=.5),
'aiones':dict(p='aiones_a',dst=(30,1050),by=1200,ct=[(726,960),(1665,774),(180,885)],ban=[(80,686),(178,706),(176,790),(84,762)],ex=.98,gamma=1.08,sat=.9,th=(.35,.22,.62),lo=.5),
'ht':dict(p='ht_b',dst=(30,1050),by=1225,ct=[(855,1014),(1680,675),(360,945)],ex=.95,gamma=1.12,sat=1.0,th=(.95,.45,.12),lo=.55),
'gs4':dict(p='emkoo_a',dst=(30,1050),by=1205,ct=[(967,956),(1690,803),(267,845)],ban=[(188,600),(369,619),(368,718),(187,694)],ex=.92,gamma=1.12,sat=.85,th=(.30,.16,.62),lo=.5),
'ga5':dict(p='ga5_a',dst=(96,984),by=1250,ct=[(564,1029),(1452,984),(352,995)],ban=[(941,754),(1208,745),(1211,839),(945,850)],ex=1.0,gamma=1.05,sat=.9,th=(.20,.16,.60),lo=.5),
}
def poly(sh,p,f=0):
    m=np.zeros(sh,'f');cv2.fillPoly(m,[np.round(np.array(p,'f')).astype(np.int32)],1.);return cv2.GaussianBlur(m,(0,0),f) if f else m
def mk(k):
    c=C[k];im=cv2.imread(S+f'refs/cand/{c["p"]}.jpg').astype('f')/255;m=cv2.imread(S+f'refs/seg/{c["p"]}_m.png',0).astype('f')/255;h,w=m.shape
    n,lb,st,_=cv2.connectedComponentsWithStats((m>.4).astype('u1'));big=1+np.argmax(st[1:,4]);m*=cv2.dilate((lb==big).astype('f'),np.ones((9,9)))
    if 'ban' in c:
        a=poly((h,w),c['ban'],1.)[...,None];im=im*(1-a)+np.array([.085,.080,.080],'f')*a
    core=cv2.erode((m>.97).astype('f'),np.ones((3,3)));num=im*core[...,None];d=cv2.GaussianBlur(core,(0,0),1.5);q=cv2.GaussianBlur(num,(0,0),1.5)/np.maximum(d,1e-4)[...,None]
    im=np.where((d>.02)[...,None]&(core<.5)[...,None],q,im);m=np.clip((m-.12)/.80,0,1)
    xs=np.where((m>.5).any(0))[0];x0,x1=xs.min(),xs.max();X0,X1=[v*K for v in c['dst']];f=(X1-X0)/(x1-x0);base=max(p[1] for p in c['ct']);A=np.float32([[f,0,X0-x0*f],[0,f,c['by']*K-base*f]])
    P=cv2.warpAffine(im,A,(W,H),flags=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,1);M=cv2.warpAffine(m,A,(W,H),flags=cv2.INTER_LINEAR);T=lambda p:(p[0]*A[0,0]+A[0,2],p[1]*A[1,1]+A[1,2])
    ys,xs=np.where(M>.5);top,bot,lf,rt=ys.min(),ys.max(),xs.min(),xs.max();ch=bot-top;cw=rt-lf;cx=(lf+rt)/2
    g=P@np.array([.11,.59,.30],'f');P=g[...,None]+(P-g[...,None])*c['sat'];P=np.power(P.clip(0,1),c['gamma'])*c['ex'];v=np.clip((yy-top)/ch,0,1);P*=(1-(1-c['lo'])*np.clip((v-.45)/.55,0,1)**1.4)[...,None]
    th=np.array(c['th'],'f');seam=top+ch*.46
    bg=np.array([.026,.018,.016],'f')*np.ones((H,W,1),'f');hal=np.exp(-(((xx-cx)/(cw*.62))**2+((yy-(top+ch*.10))/(ch*1.15))**2));bg=bg+hal[...,None]*th*.34
    fl=np.clip((yy-seam)/(ch*.05),0,1);fl=fl*fl*(3-2*fl);floor=np.array([.022,.018,.016],'f')+th*.26*(np.exp(-((xx-cx)/(cw*.75))**2)*np.exp(-np.abs(yy-seam)/(ch*.55)))[...,None];bg=bg*(1-fl[...,None])+floor*fl[...,None]
    t=np.clip(xx/W,0,1)[...,None];col=RD*(1-t)+CY*t;d=np.abs(yy-seam)[...,None];bg+=col*(1.1*np.exp(-(d/2.6)**2)+.40*np.exp(-d/16)+.10*np.exp(-d/80));bg+=col*np.where(yy>seam,np.exp(-(yy-seam)/(ch*.2)),0)[...,None]*.10
    bm=np.where(M>.5,yy,0).max(0);ok=bm>0;bx=np.interp(np.arange(W),np.where(ok)[0],bm[ok]).astype('f');bx=cv2.GaussianBlur(cv2.dilate(bx[None],np.ones((1,61))),(0,0),24)[0]
    my=2*bx[None,:]-yy;R=cv2.remap(P*M[...,None],xx,my.astype('f'),cv2.INTER_LINEAR,borderValue=0);R=cv2.GaussianBlur(R,(0,0),sigmaX=4,sigmaY=10);rf=np.where(yy>bx-6,np.exp(-(yy-bx[None])/(ch*.24)),0)[...,None];bg=bg+R*rf*.48
    q=[T(p) for p in c['ct']];hull=cv2.convexHull(np.array(q,'f')).astype(np.int32);s=np.zeros((H,W),'f');cv2.fillPoly(s,[hull],1.);s=cv2.dilate(s,np.ones((9,41)));sh=np.clip(bl(s,20)*1.15,0,1)*.90
    for X,Y in q:sh=np.maximum(sh,.95*np.exp(-(((xx-X)/(cw*.075))**2+((yy-Y)/(ch*.028))**2)))
    bg*=(1-sh)[...,None]
    ed=np.clip(M-cv2.GaussianBlur(cv2.erode(M,np.ones((5,5))),(0,0),2.2),0,1)*np.clip(1-(yy-top)/(ch*.55),0,1);side=(RD*(1-t)+CY*t);P=P+ed[...,None]*side*.75
    o=bg*(1-M[...,None])+P*M[...,None];L=np.zeros((H,W),'f')
    if 'li' in c:
        L4=np.zeros((H*2,W*2),np.uint8)
        for l in c['li']:cv2.polylines(L4,[np.round(np.array([T(p) for p in l],'f')*2*16).astype(np.int32)],False,255,max(2,round(c['lw']*f*2)),cv2.LINE_AA,4)
        L=np.clip(cv2.GaussianBlur(cv2.resize(L4,(W,H),interpolation=cv2.INTER_AREA).astype('f')/255,(0,0),1.),0,1)
    o=o+(rg.random((H,W,1),'f')-.5)*.012;cv2.imwrite(S+f'web/i/{k}_w.jpg',(o.clip(0,1)*255+.5).astype('u1'),[1,94])
    dm=bl(cv2.dilate(M,np.ones((25,25))),9);dp=.22*(1-fl)+(.30+.32*np.clip((yy-seam)/(H-seam),0,1))*fl;D=dp*(1-dm)+.62*dm
    e=cv2.resize(np.dstack([L,M,D]),(1080,1920),interpolation=cv2.INTER_AREA);cv2.imwrite(S+f'web/i/{k}_d.png',(e.clip(0,1)*255+.5).astype('u1'))
    a=cv2.resize(M,(1080,1920),interpolation=cv2.INTER_AREA);cv2.imwrite(S+f'web/i/{k}_a.png',np.dstack([np.zeros((1920,1080,3),'u1'),(a*255).astype('u1')]))
    v=o+L[...,None]*np.array([1.,.95,.88]);cv2.imwrite(S+f'refs/st_{k}.jpg',(cv2.resize(v,(405,720),interpolation=cv2.INTER_AREA).clip(0,1)*255).astype('u1'));print(k,'escala',round(f/K,2),'caixa',[int(z/K) for z in(lf,top,rt,bot)],'seam',round(seam/K),flush=True)
for k in(sys.argv[1:] or C):mk(k)
