import cv2,numpy as np
S='/tmp/claude-0/s/180113839707/scratchpad/gac/';W,H=1296,2304
def sv(n,im):cv2.imwrite(S+f'web/i/{n}_w.jpg',im,[1,93])
for n in('w54','vazia','viva','robo','linha'):
    im=cv2.imread(S+f'refs/{n}.png');h,w=im.shape[:2];f=max(W/w,H/h);im=cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA);h,w=im.shape[:2];y=(h-H)//2;x=(w-W)//2;sv(n,im[y:y+H,x:x+W])
im=cv2.imread(S+'refs/cand/gz_c4.jpg');im=cv2.fastNlMeansDenoisingColored(im[:, 1200:2640],None,2,4,3,9);sv('gz',cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA))
# 505: foto real em faixa, com o escuro crescendo acima e abaixo
im=cv2.imread(S+'refs/cand/p505_c.jpg').astype('f')/255;f=1.30;im=cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_LANCZOS4);h,w=im.shape[:2];x=int(640*f-W/2)-6;im=im[:,x:x+W];y0=560
g=im@np.array([.11,.59,.30],'f');im=g[...,None]*.62+im*.38;im=im*np.array([1.06,.97,.92],'f');im=np.power(im.clip(0,1),1.45)*.92
o=np.zeros((H,W,3),'f');o[y0:y0+h]=im;top=cv2.GaussianBlur(cv2.resize(im[:60][::-1],(W,y0)),(0,0),40);bot=cv2.GaussianBlur(cv2.resize(im[-60:],(W,H-y0-h)),(0,0),40);o[:y0]=top;o[y0+h:]=bot
yy=np.arange(H,dtype='f')[:,None,None];k=np.clip((yy-y0+120)/330,0,1)*np.clip((y0+h+60-yy)/330,0,1);k=k*k*(3-2*k);xx=np.linspace(-1,1,W,dtype='f')[None,:,None];o=o*k*(1-.55*np.abs(xx)**2.4)+np.array([.030,.024,.022],'f')*(1-k)
sv('p505',(o.clip(0,1)*255).astype('u1'));print('ok')
# GOVY: figura com transparência
im=cv2.imread(S+'refs/cand/govy_a.jpg');m=cv2.imread(S+'refs/seg/govy_a_m.png',0).astype('f')/255;m=np.clip((m-.1)/.8,0,1);n,lb,st,_=cv2.connectedComponentsWithStats((m>.3).astype('u1'));big=1+np.argmax(st[1:,4]);m*=cv2.dilate((lb==big).astype('f'),np.ones((9,9)));ys,xs=np.where(m>.3);b=[max(0,ys.min()-6),ys.max()+6,max(0,xs.min()-6),xs.max()+6];print('govy',b)
cv2.imwrite(S+'web/i/govy.png',np.dstack([im,(m*255).astype('u1')])[b[0]:b[1],b[2]:b[3]])
