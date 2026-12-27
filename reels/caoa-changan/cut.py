import onnxruntime as ort,numpy as np,cv2,sys,time,os
S=os.path.dirname(os.path.abspath(__file__))+'/'# modelo em seg/m32.onnx (onnx-community/BiRefNet-ONNX, licença MIT), fotos em refs/p
o=ort.SessionOptions();o.intra_op_num_threads=4;o.log_severity_level=3;o.enable_cpu_mem_arena=False;o.enable_mem_pattern=False
s=ort.InferenceSession(S+'seg/m32.onnx',o,providers=['CPUExecutionProvider']);inp=s.get_inputs()[0];print(inp.name,inp.shape,inp.type,flush=True)
M=np.array([.485,.456,.406],'f');D=np.array([.229,.224,.225],'f')
for a in sys.argv[1:]:
    k,*c=a.split(':');t=time.time();im=cv2.imread(S+f'refs/p/{k}.jpg');H,W=im.shape[:2]
    x0,y0,x1,y1=[int(v) for v in c[0].split(',')] if c else(0,0,W,H)
    cr=im[y0:y1,x0:x1];x=cv2.resize(cr,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1].astype('f')/255;x=((x-M)/D).transpose(2,0,1)[None]
    y=s.run(None,{inp.name:x.astype(np.float16 if '16' in inp.type else np.float32)})[-1].astype('f')[0,0]
    if y.min()<0 or y.max()>1:y=1/(1+np.exp(-y))
    m=np.zeros((H,W),'f');m[y0:y1,x0:x1]=cv2.resize(y,(x1-x0,y1-y0),interpolation=cv2.INTER_CUBIC).clip(0,1)
    cv2.imwrite(S+f'refs/{k}_m.png',(m*255).astype('u1'));bg=np.full_like(im,(140,40,140));o2=(im*m[...,None]+bg*(1-m[...,None])).astype('u1')
    cv2.imwrite(S+f'refs/{k}_cut.jpg',cv2.resize(o2,None,fx=1000/W,fy=1000/W,interpolation=cv2.INTER_AREA));print(k,round(time.time()-t,1),flush=True)
