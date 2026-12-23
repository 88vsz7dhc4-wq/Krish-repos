import torch,cv2,numpy as np,sys
from spandrel import ModelLoader
torch.set_num_threads(4)
m=ModelLoader().load_from_file('../models/x4plus.pth').eval()
im=cv2.imread(sys.argv[1])[:,:,::-1].copy(); H,W=im.shape[:2]
t=torch.from_numpy(im).permute(2,0,1)[None].float()/255; T=200;P=12
t=torch.nn.functional.pad(t,(P,P,P,P),mode='reflect');o=np.zeros((H*4,W*4,3),np.float32)
with torch.inference_mode():
  for y in range(0,H,T):
    for x in range(0,W,T):
      h=min(T,H-y);w=min(T,W-x)
      r=m(t[:,:,y:y+h+2*P,x:x+w+2*P])[0].permute(1,2,0).numpy()
      o[y*4:(y+h)*4,x*4:(x+w)*4]=r[P*4:(P+h)*4,P*4:(P+w)*4]
cv2.imwrite(sys.argv[2],(o.clip(0,1)*255).astype(np.uint8)[:,:,::-1])
