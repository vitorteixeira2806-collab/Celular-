import sys,torch,numpy as np,cv2
from transformers import AutoImageProcessor,AutoModelForDepthEstimation
from PIL import Image
torch.set_num_threads(4)
M="depth-anything/Depth-Anything-V2-Small-hf"
p=AutoImageProcessor.from_pretrained(M);m=AutoModelForDepthEstimation.from_pretrained(M).eval()
for f in sys.argv[1:]:
    im=Image.open(f).convert("RGB");w,h=1920,1080
    x=p(im,return_tensors="pt",size={"height":518,"width":924})
    with torch.no_grad(): d=m(**x).predicted_depth[0].numpy()
    d=(d-d.min())/(d.max()-d.min());d=cv2.resize(d,(960,540),interpolation=cv2.INTER_CUBIC)
    d=cv2.dilate(d,np.ones((5,5)));d=cv2.GaussianBlur(d,(0,0),2.2)
    o=f.rsplit(".",1)[0]; cv2.imwrite(o+"_d.png",(np.clip(d,0,1)*255).astype(np.uint8))
    im2=cv2.imread(f);cv2.imwrite(o+"_w.jpg",cv2.resize(im2,(2304,1296),interpolation=cv2.INTER_AREA),[1,92]);print(o,"ok")
