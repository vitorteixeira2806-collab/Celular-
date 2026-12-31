import cv2,numpy as np,sys
G='/tmp/claude-0/s/180113839707/scratchpad/gac/';W,H=2304,1296
def sv(n,im):cv2.imwrite(G+f'h/web/i/{n}_w.jpg',im,[1,93])
for n in sys.argv[1:]:
    if n=='gz':
        im=cv2.imread(G+'refs/cand/gz_c4.jpg');im=cv2.fastNlMeansDenoisingColored(im[230:2390],None,2,4,3,9);im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA).astype('f');yy,xx=np.mgrid[0:H,0:W].astype('f');m=np.exp(-(((xx/W-.392)/.062)**2+((yy/H-.628)/.080)**2)**2.5)[...,None];im=im*(1-m*np.array([.66,.50,.38],'f'));sv('gz',im.clip(0,255).astype('u1')) # telão da arena Haixinsha: tira o estouro, fica quente e legível
    elif n=='p505': # foto real à direita, o escuro cresce para a esquerda
        im=cv2.imread(G+'refs/cand/p505_c.jpg').astype('f')/255;f=1.50;im=cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_LANCZOS4);im=im[0:H];h,w=im.shape[:2]
        g=im@np.array([.11,.59,.30],'f');im=g[...,None]*.62+im*.38;im=im*np.array([1.06,.97,.92],'f');im=np.power(im.clip(0,1),1.45)*.92
        o=np.zeros((H,W,3),'f');x0=W-w+66;o[:,x0:]=im[:,:W-x0];o[:,:x0]=im[:,:1];xx=np.arange(W,dtype='f')[None,:,None];yy=np.linspace(-1,1,H,dtype='f')[:,None,None]
        k=np.clip((xx-x0-20)/560,0,1);k=k*k*(3-2*k);o=o*k*(1-.55*np.abs(yy)**3)+np.array([.030,.024,.022],'f')*(1-k);sv('p505',(o.clip(0,1)*255).astype('u1'))
    else:
        im=cv2.imread(G+f'h/refs/{"robo_ok" if n=="robo" else n}.png');h,w=im.shape[:2];f=max(W/w,H/h);im=cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA);h,w=im.shape[:2];y=(h-H)//2;x=(w-W)//2;sv(n,im[y:y+H,x:x+W])
    print(n)
