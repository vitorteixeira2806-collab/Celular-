# Palco de estúdio com a FOTO REAL do carro. O carro é o da foto; são edição: fundo, luz, sombra, reflexo, LEDs acesos, placas cobertas,
# vidros escurecidos e a roda dianteira do CS55 (coberta por um totem na foto; refeita com a roda traseira da mesma foto).
import cv2,numpy as np,sys,os
S=os.path.dirname(os.path.abspath(__file__))+'/';W,H=2304,1296;K=W/1920
yy,xx=np.mgrid[0:H,0:W].astype('f');rg=np.random.default_rng(7)
bl=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
AM=np.array([33,170,255],'f')/255;BL=np.array([255,125,60],'f')/255 # BGR
C={ # foto, bbox x0,x1 (px foto 1920), destino x0,x1 e base y na tela 1920x1080, contato das rodas, luzes, exposição, tema
'r1':dict(p='av3',src=(360,1628),dst=(770,1810),by=905,ct=[(972,1159),(1531,1103),(471,1131)],
  li=[[(782,831),(840,825),(901,817)],[(690,865),(757,852),(850,844),(860,851),(845,906),(829,940)],[(388,834),(418,855)],[(405,810),(413,821)]],lw=5,ex=.70,lo=.44,th=(1.0,.50,.22),ban=[[(446,905),(600,909),(600,964),(452,958)]],gamma=1.30,sat=.85),
'r5':dict(p='ut7',src=(62,1875),ct=[(1135,1055),(1765,830),(305,940)],
  li=[[(652,527),(760,519),(870,511),(966,502),(980,493)],[(114,455),(142,476),(176,493)]],lw=5,ex=.86,lo=.60,th=(.16,.55,1.0),gamma=1.0,sat=.9,
  vidro=[[(515,287),(765,112),(1282,124),(1205,326),(650,316)],[(1290,300),(1330,170),(1440,130),(1500,285),(1440,300)],[(1490,130),(1605,135),(1645,240),(1545,280)]],vk=(3,.45),dst=(735,1820),by=930),
'r2':dict(p='ut7',src=(62,1875),ct=[(1135,1055),(1765,830),(305,940)],
  li=[[(652,527),(760,519),(870,511),(966,502),(980,493)],[(114,455),(142,476),(176,493)]],lw=5,ex=.86,lo=.60,th=(.16,.55,1.0),gamma=1.0,sat=.9,
  vidro=[[(515,287),(765,112),(1282,124),(1205,326),(650,316)],[(1290,300),(1330,170),(1440,130),(1500,285),(1440,300)],[(1490,130),(1605,135),(1645,240),(1545,280)]],vk=(3,.45),dst=(775,2334),by=962), # aproximação da mesma foto
'r3':dict(p='c75a',curva=7,addp=[[(1209,494),(1216,489),(1232,489),(1250,493),(1268,501),(1279,510),(1281,517),(1278,533),(1279,544),(1270,546),(1258,540),(1243,526),(1228,512)],
   [(1040,398),(1060,397.7),(1079,406),(1098,417.7),(1121.4,435.4),(1145,453),(1164,465.5),(1187.4,481.8),(1211,500.2),(1234.6,517.9),(1253.5,532),(1272.3,549),(1250,552),(1180,505),(1100,440)]],
  vidro=[[(975,408),(1042,408),(1172,518),(1200,547),(985,547),(975,500)],[(1010,478),(1030,440),(1048,440),(1083,466),(1109,492),(1115,515),(1111,547),(1080,547),(1060,533),(1040,519),(1012,521)]],src=(242,1690),dst=(790,1815),by=945,ct=[(749,1260),(330,980),(1560,1100)],
  li=[[(798,668),(872,695),(1025,714),(1148,717),(1271,711),(1455,698),(1639,674)],[(838,722),(927,738)],[(866,774),(964,787)],[(878,854),(1050,870)]],lw=4,ex=.93,lo=.45,th=(.75,.62,.42),cutp=[[(342,893),(370,901),(398,915),(402,922),(402,992),(343,994),(314,972),(331,949),(340,922)]],gamma=1.1,sat=.95),
'r4':dict(p='c55x',curva=7,src=(99,1794),dst=(745,1800),by=942,ct=[(1050,1224),(1688,762),(225,1035)],
  li=[[(110, 567), (168, 603), (267, 645), (382, 672), (537, 670), (660, 660), (726, 652), (730, 750), (621, 836)]],lw=9,ex=.84,lo=.5,th=(1.0,.60,.28),gamma=1.0,sat=1.0,dk=[[(204, 916), (274, 958), (274, 980), (204, 940)],[(132, 860), (188, 894), (188, 910), (132, 878)]],
  totem=[(1006, 766), (1222, 789), (1220, 828), (1160, 1035), (1174, 1280), (982, 1280), (948, 1148), (912, 1002)]),
}
def poly(sh,p,f=0):
    m=np.zeros(sh,'f');cv2.fillPoly(m,[np.round(np.array(p,'f')).astype(np.int32)],1.);return bl(m,f) if f else m
def spl(p,n=24): # Catmull-Rom: segue a curva contínua do LED
    q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);o=[]
    for i in range(1,len(q)-2):
        for u in np.linspace(0,1,n,endpoint=i==len(q)-3):o.append(.5*((2*q[i])+(-q[i-1]+q[i+1])*u+(2*q[i-1]-5*q[i]+4*q[i+1]-q[i+2])*u*u+(-q[i-1]+3*q[i]-3*q[i+1]+q[i+2])*u**3))
    return np.array(o,'f')
def roda(im,m,tot):
    # CS55: um totem da feira cobria a roda dianteira. Ela é refeita com a roda traseira da MESMA foto, alinhada à parte do pneu que aparece acima do totem.
    h,w=m.shape;Y,X=np.mgrid[0:h,0:w].astype('f');I=lambda y,p:np.interp(y,[q[0] for q in p],[q[1] for q in p]).astype('f')
    a=poly((h,w),tot,1.2);sx,sy,sk=1.55,1.855,.035;ys=502+(Y-752)/sy;xs=1745+(X-1145+sk*(Y-752))/sx
    xf=I(ys,[(502,1735),(510,1717),(540,1700),(560,1692),(600,1685),(640,1681),(680,1679),(720,1681),(750,1687),(758,1700)]) # borda flanco/banda na foto
    xv=I(ys,[(502,1735),(560,1692),(600,1679),(640,1663),(680,1653),(698,1645),(706,1606),(720,1612),(740,1627),(757,1662)])+2 # onde a banda começa a aparecer
    XF=1145+(xf-1745)*sx-sk*(Y-752);XL=I(Y,[(740,1040),(800,985),(900,925),(1000,911),(1080,912),(1120,916),(1160,930),(1195,952),(1212,975),(1226,1010)])
    u=np.clip((X-XL)/np.maximum(XF-XL,1),0,1);y2=np.where(ys<628,628+(628-ys)*.45,ys).astype('f')
    xf2=I(y2,[(600,1685),(640,1681),(680,1679),(720,1681),(750,1687),(758,1700)]);xv2=I(y2,[(600,1679),(640,1663),(680,1653),(698,1645),(706,1606),(720,1612),(740,1627),(757,1662)])+3
    tr=X<XF;mx=np.where(tr,xv2+(xf2-xv2)*u,xs).astype('f');my=np.where(tr,y2,ys).astype('f');R=cv2.remap(im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    R=np.where(tr[...,None],R*(.78+.22*u[...,None])*np.clip(.30+(Y-775)/120,.30,1)[...,None],R)*1.5+.010
    D=lambda x,y:(1145+(x-1745)*sx-sk*sy*(y-502),752+(y-502)*sy)
    fl=[D(*p) for p in[(1728,505),(1737,503),(1745,504.5),(1752.5,517),(1759.5,540),(1763,570),(1763,600),(1759,640),(1751.5,680),(1740.5,710),(1728,733),(1713,749),(1699,755.5)]]
    W1=poly((h,w),fl+[(1010,1226),(975,1212),(952,1195),(930,1160),(916,1120),(912,1080),(905,1000),(905,930),(940,860),(990,800),(1040,765),(1090,752)],.8)
    vao=[(1162,706),(1116,716),(1080,737),(1054,755),(1034,772),(1016,793),(996,820),(975,854),(952,892),(926,936),(911,987),(898,1059),(892,1105),(880,1270),(1250,1270),(1250,933),(1268,890),(1277,850),(1275,810),(1262,770),(1235,735),(1200,712)];O=poly((h,w),vao,1.)
    arco=im[822:832,966:974].reshape(-1,3).mean(0);B=np.array([.016,.016,.018],'f')*np.ones((h,w,1),'f');B=B*(1-W1[...,None])+R*W1[...,None];B=B*O[...,None]+arco*(1-O[...,None])
    alt=np.clip((934-Y)/4,0,1);k=np.maximum(np.maximum(a,bl(cv2.dilate(a,np.ones((5,21))),2.5)*O*np.clip((Y-840)/40,0,1)),W1*np.clip((X-1120)/8,0,1)*np.clip((Y-960)/20,0,1));im=im*(1-k[...,None])+B*k[...,None]
    return im,m*(1-k)+k*np.maximum(W1,alt)
def mk(k):
    c=C[k];im=cv2.imread(S+f'refs/p/{c["p"]}.jpg').astype('f')/255;m=cv2.imread(S+f'refs/{c["p"]}_m.png',0).astype('f')/255;h,w=m.shape
    for p in c.get('addp',[]):m=np.maximum(m,poly((h,w),p,.9))
    for p in c.get('cutp',[]):m*=1-poly((h,w),p,1.2)
    for p in c.get('ban',[]):
        a=poly((h,w),p,1.0)[...,None];im=im*(1-a)+np.array([.10,.10,.11],'f')*a
    if 'vk' in c: # vidro mais escuro: esconde o pátio atrás do carro
        for p in c['vidro']:im=im*(1-c['vk'][1]*poly((h,w),p,c['vk'][0])[...,None])
    elif 'vidro' in c:
        a=poly((h,w),c['vidro'][0],12)[...,None];im=im*(1-.5*a);a=poly((h,w),c['vidro'][1],3.5)[...,None];im=im*(1-.93*a)+np.array([.050,.050,.046],'f')*.93*a
    for p in c.get('dk',[]):
        a=poly((h,w),p,1.5)[...,None];im=im*(1-a)+.035*a
    if 'totem' in c:im,m=roda(im,m,c['totem'])
    # tira a franja do fundo na borda: cor de dentro para fora
    core=(m>.97).astype('f');core=cv2.erode(core,np.ones((3,3)));num=im*core[...,None];fill=im.copy()
    for s in(1.5,4,10):
        d=bl(core,s);q=bl(num,s)/np.maximum(d,1e-4)[...,None];fill=np.where((d>.02)[...,None]&(core<.5)[...,None],q,fill) if s==1.5 else fill
    im=np.where((core<.5)[...,None],fill,im);m=np.clip((m-.12)/.80,0,1)
    x0,x1=c['src'];X0,X1=[v*K for v in c['dst']];f=(X1-X0)/(x1-x0);base=max(p[1] for p in c['ct']);A=np.float32([[f,0,X0-x0*f],[0,f,c['by']*K-base*f]])
    ip=cv2.INTER_AREA if f<1 else cv2.INTER_CUBIC
    if f<1: im=bl(im,.35/f) if f<.7 else im
    P=cv2.warpAffine(im,A,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,1);M=cv2.warpAffine(m,A,(W,H),flags=cv2.INTER_LINEAR);T=lambda p:(p[0]*A[0,0]+A[0,2],p[1]*A[1,1]+A[1,2])
    ys,xs=np.where(M>.5);top,bot,lf,rt=ys.min(),ys.max(),xs.min(),xs.max();ch=bot-top;cw=rt-lf;cx=(lf+rt)/2
    # correção: curva + luz de estúdio (mais clara em cima, cai para baixo)
    g=P@np.array([.11,.59,.30],'f');P=g[...,None]+(P-g[...,None])*c['sat'];P=np.power(P.clip(0,1),c['gamma'])*c['ex'];P=P+.030*np.clip(1-P/.25,0,1);v=np.clip((yy-top)/ch,0,1);P*=(1-(1-c['lo']-.16)*np.clip((v-.40)/.60,0,1)**1.4)[...,None]
    th=np.array(c['th'],'f')
    # fundo: parede com halo de luz atrás do carro, piso escuro
    seam=top+ch*.50;hal=np.exp(-(((xx-cx)/(cw*.62))**2+((yy-(top+ch*.22))/(ch*.85))**2));bg=np.array([.030,.020,.015],'f')*np.ones((H,W,1),'f')*(.7+.5*yy[...,None]/H)+hal[...,None]*th*.30
    fl=np.clip((yy-seam)/(ch*.05),0,1);fl=fl*fl*(3-2*fl);floor=np.array([.030,.024,.021],'f')+th*.24*(np.exp(-((xx-cx)/(cw*.75))**2)*np.exp(-np.abs(yy-seam)/(ch*.42)))[...,None];bg=bg*(1-fl[...,None])+floor*fl[...,None]
    # tubo de luz: âmbar da CAOA que vira azul da Changan
    t=np.clip((xx-lf-.05*cw)/(cw*.95),0,1)[...,None];col=AM*(1-t)+BL*t;fade=np.clip((xx-W*.29)/(W*.13),0,1);fade=(fade*fade*(3-2*fade))[...,None];d=np.abs(yy-seam)[...,None]
    bg+=col*fade*(1.15*np.exp(-(d/2.6)**2)+.42*np.exp(-d/16)+.10*np.exp(-d/75));ref=np.where(yy>seam,np.exp(-(yy-seam)/(ch*.16)),0)[...,None];bg+=col*fade*ref*.10
    # reflexo no piso: coluna espelhada a partir da base do carro
    bm=np.where(M>.5,yy,0).max(0);ok=bm>0;bx=np.interp(np.arange(W),np.where(ok)[0],bm[ok]).astype('f');bx=cv2.GaussianBlur(cv2.dilate(bx[None],np.ones((1,61))),(0,0),24)[0]
    my=2*bx[None,:]-yy;R=cv2.remap(P*M[...,None],xx,my.astype('f'),cv2.INTER_LINEAR,borderValue=0);R=cv2.GaussianBlur(R,(0,0),sigmaX=5,sigmaY=11);rf=np.where(yy>bx-6,np.exp(-(yy-bx[None])/(ch*.17)),0)[...,None];bg=bg+R*rf*.42
    # sombra de contato
    q=[T(p) for p in c['ct']];hull=cv2.convexHull(np.array(q,'f')).astype(np.int32);s=np.zeros((H,W),'f');cv2.fillPoly(s,[hull],1.);s=np.maximum(cv2.dilate(s,np.ones((9,41))),0);sh=np.clip(bl(s,20)*1.15,0,1)*.90;
    for X,Y in q:sh=np.maximum(sh,.95*np.exp(-(((xx-X)/(cw*.075))**2+((yy-Y)/(ch*.028))**2)))
    bg*=(1-sh)[...,None]
    # contraluz fino na borda de cima
    ed=np.clip(M-bl(cv2.erode(M,np.ones((5,5))),2.2),0,1)*np.clip(1-(yy-top)/(ch*.55),0,1);P=P+ed[...,None]*th*.55
    o=bg*(1-M[...,None])+P*M[...,None]
    # luzes: máscara que segue o LED da foto
    L4=np.zeros((H*4,W*4),np.uint8)
    for l in c['li']:
        n=c.get('curva',0);n=n if len(l)>=n>2 else 0;pt=np.array([T(p) for p in l],'f')
        if n:pt=np.vstack([spl(pt[:n]),pt[n:]])
        cv2.polylines(L4,[np.round(pt*4*16).astype(np.int32)],False,255,max(2,round(c['lw']*f*4)),cv2.LINE_AA,4)
    L=np.clip(bl(cv2.resize(L4,(W,H),interpolation=cv2.INTER_AREA).astype('f')/255,.9),0,1);del L4
    o=o+(rg.random((H,W,1),'f')-.5)*.012;cv2.imwrite(S+f'web/i/{k}_w.jpg',(o.clip(0,1)*255+.5).astype('u1'),[1,95])
    dm=bl(cv2.dilate(M,np.ones((31,31))),9);dp=.22*(1-fl)+(.30+.32*np.clip((yy-seam)/(H-seam),0,1))*fl;D=dp*(1-dm)+.62*dm
    e=np.dstack([L,M,D]);e=cv2.resize(e,(1920,1080),interpolation=cv2.INTER_AREA);cv2.imwrite(S+f'web/i/{k}_d.png',(e.clip(0,1)*255+.5).astype('u1')) # R=profundidade G=carro B=luzes
    v=o+L[...,None]*np.array([1.,.95,.88]);cv2.imwrite(S+f'refs/st_{k}.jpg',(cv2.resize(v,(1150,647),interpolation=cv2.INTER_AREA).clip(0,1)*255).astype('u1'));print(k,'escala',round(f/K,2),'caixa',[int(z/K) for z in(lf,top,rt,bot)],'seam',round(seam/K))
for k in(sys.argv[1:] or C):mk(k)
