"""stage B: AI upscale 1080x1920 -> 2160x3840 (Real-ESRGAN general x4v3, denoise-blended weights, bf16 on AMX)"""
import torch,cv2,numpy as np,sys,os,time
from concurrent.futures import ThreadPoolExecutor
from spandrel import ModelLoader
torch.set_num_threads(4);a=ModelLoader().load_from_file('../models/realesr-general-x4v3.pth').model.eval();b=ModelLoader().load_from_file('../models/realesr-general-wdn-x4v3.pth').model
sb=b.state_dict();sa=a.state_dict();a.load_state_dict({k:sa[k]*.45+sb[k]*.55 for k in sa});a=a.to(memory_format=torch.channels_last);os.makedirs('uhd',exist_ok=True)
F=range(*map(int,sys.argv[1].split(':')));ex=ThreadPoolExecutor(2);t0=time.time();n=0
def go(x):
    with torch.inference_mode(),torch.autocast('cpu',dtype=torch.bfloat16):y=a(x)
    return torch.nn.functional.avg_pool2d(y.float(),2)
for i in F:
    o=f'uhd/{i:04d}.jpg'
    if os.path.exists(o):continue
    I=cv2.imread(f'comp/{i:04d}.png');x=torch.from_numpy(I[...,::-1].copy()).permute(2,0,1)[None].float().div(255).contiguous(memory_format=torch.channels_last);P=16;H=x.shape[2];S=[]
    for k in range(4):   # strips with overlap
        y0,y1=k*H//4,(k+1)*H//4;u,v=max(y0-P,0),min(y1+P,H);S.append(go(x[:,:,u:v])[:,:,(y0-u)*2:(y0-u)*2+(y1-y0)*2])
    y=(torch.cat(S,2)[0].permute(1,2,0).numpy()[...,::-1]*255+.5).clip(0,255).astype(np.uint8);ex.submit(lambda o=o,y=y:(cv2.imwrite(o+'.t.jpg',y,[1,98,6,0x111111] if False else [1,98]),os.replace(o+'.t.jpg',o)));n+=1
    if n%20==0:print('UP',i,'%.2fs/frame'%((time.time()-t0)/n),flush=True)
ex.shutdown();print('upscaled',n)
