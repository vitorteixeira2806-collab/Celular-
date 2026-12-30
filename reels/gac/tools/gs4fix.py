import numpy as np
from PIL import Image,ImageDraw,ImageFilter
I='/tmp/claude-0/s/180113839707/scratchpad/gac/v2/web/i/'
# contorno do capô (coordenadas em 1620x2880); acima dele, só fundo
P=[(168,1300),(182,1290),(212,1281),(245,1273),(280,1265),(312,1263),(340,1257),(356,1251),(360,1190),(290,1190),(168,1235)]
for n,k in(('gs4_w.jpg',1),('gs4_d.png',2/3)):
    im=Image.open(I+n).convert('RGB');m=Image.new('L',im.size,0);ImageDraw.Draw(m).polygon([(x*k,y*k) for x,y in P],fill=255);m=m.filter(ImageFilter.GaussianBlur(1.4*k))
    a=np.asarray(im).astype(float);b=np.roll(a,int(110*k),axis=0);w=np.asarray(m)[...,None]/255.;o=Image.fromarray((a*(1-w)+b*w).round().astype('uint8'))
    o.save(I+n,**({'quality':95} if n.endswith('jpg') else {}))
