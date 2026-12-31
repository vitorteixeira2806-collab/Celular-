# apaga carros reconhecíveis do fundo da ilustração do robô: desfoque forte + escurecimento, robô e piso preservados
import cv2,numpy as np
I='/tmp/claude-0/s/180113839707/scratchpad/gac/h/';im=cv2.imread(I+'refs/robo.png').astype('f');h,w=im.shape[:2];k=w/1920
yy,xx=np.mgrid[0:h,0:w].astype('f');xx/=k;yy/=k;ss=lambda a,b,v:(lambda q:q*q*(3-2*q))(np.clip((v-a)/(b-a),0,1))
q=cv2.resize(im,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA);big=cv2.resize(cv2.GaussianBlur(q,(0,0),46*k/4),(w,h));mid=cv2.resize(cv2.GaussianBlur(q,(0,0),15*k/4),(w,h))
L=(1-ss(1085,1165,xx))*ss(400,520,yy)*(1-ss(860,930,yy)*.55);R=ss(1540,1640,xx)*ss(470,560,yy)*(1-ss(880,950,yy)*.6)
o=im*(1-L[...,None])+big*.80*L[...,None];o=o*(1-R[...,None])+mid*.92*R[...,None]
cv2.imwrite(I+'refs/robo_ok.png',np.clip(o,0,255).astype('u1'))
