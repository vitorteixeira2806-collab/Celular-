# mesma limpeza do recorte do GS4 da versão vertical, com as coordenadas levadas ao palco horizontal
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
I='/tmp/claude-0/s/180113839707/scratchpad/gac/h/web/i/'
P=[(168,1300),(182,1290),(212,1281),(245,1273),(280,1265),(312,1263),(340,1257),(356,1251),(360,1190),(290,1190),(168,1235)]
r=(1818-770)/(1050-30);M=lambda x,y:(770*1.5+(x-45)*r,900*1.5+(y-1205*1.5)*r)
for n,k in(('gs4_w.jpg',1),('gs4_d.png',2/3)):
    im=Image.open(I+n).convert('RGB');m=Image.new('L',im.size,0);ImageDraw.Draw(m).polygon([(a*k,b*k) for a,b in(M(*p) for p in P)],fill=255);m=m.filter(ImageFilter.GaussianBlur(1.4*k))
    a=np.asarray(im).astype(float);b=np.roll(a,int(110*r*k),axis=0);w=np.asarray(m)[...,None]/255.;Image.fromarray((a*(1-w)+b*w).round().astype('uint8')).save(I+n,**({'quality':95} if n.endswith('jpg') else {}))
print('gs4 limpo')
