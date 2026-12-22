"""Keep the approved picture everywhere and take only the sticker areas from a moulded take.

usage: python3 tools/blend_stickers.py CLEAN.jpg GUIDE_WITH_FLAT_STICKERS.jpg TAKE.jpg OUT.jpg
"""
import cv2,numpy as np,sys
clean,guide,take,out=sys.argv[1:5]; c,g,t=[cv2.imread(f).astype(np.float32) for f in (clean,guide,take)]
if t.shape!=c.shape: t=cv2.resize(t,c.shape[1::-1],interpolation=cv2.INTER_AREA)
d=(np.abs(g-c).max(2)>26).astype(np.uint8); d=cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((5,5))); d=cv2.morphologyEx(d,cv2.MORPH_CLOSE,np.ones((25,25)))
E=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
# grow the area to where the take really differs (stickers moved a little while bending)
L=lambda x:cv2.cvtColor(x/255,cv2.COLOR_BGR2Lab); cl,tl=L(c),L(t); near=cv2.dilate(d,E(70)); diff=((np.abs(cl-tl).max(2)>12).astype(np.uint8))&near; d=cv2.dilate(d|cv2.morphologyEx(diff,cv2.MORPH_OPEN,np.ones((5,5))),E(16))
w=cv2.GaussianBlur(d.astype(np.float32),(0,0),7)[...,None]
ring=((cv2.dilate(d,E(40))>0)&(d==0)&(cl[...,1]>12)).astype(np.float32); num=cv2.GaussianBlur((cl-tl)*ring[...,None],(0,0),60); den=cv2.GaussianBlur(ring,(0,0),60)[...,None]+1e-4
off=num/den*np.minimum(1,den*50); tl2=tl+off.clip(-5,5)*(ring.sum()>0)
r=cv2.cvtColor((cl*(1-w)+tl2*w).astype(np.float32),cv2.COLOR_Lab2BGR); cv2.imwrite(out,(r.clip(0,1)*255).round().astype(np.uint8),[1,96]); print(out,'sticker area %.1f%%'%(100*w.mean()))
