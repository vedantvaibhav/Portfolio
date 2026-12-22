# Works on the session scratch folder; kept for the positions and method, not runnable as is.
"""Stick the flat art onto a view in code: light, sheen and skin texture come from the skin under it. No image model."""
import cv2,numpy as np,sys
import lay,lay8
from lay7 import K,N
def layer(fn,shape):
    b=fn(np.zeros(shape,np.float32)); w=fn(np.full(shape,255,np.float32)); a=(1-(w-b).mean(2,keepdims=True)/255).clip(0,1); return b/np.maximum(a,1e-3),a
def stick(im,plain,c,a,lit):
    g=plain.mean(2); m=a[...,0]>.5
    if not lit:
        G=cv2.GaussianBlur(g,(0,0),9); c=c*(G/np.percentile(G[m],75)).clip(.4,1.1)[...,None]**.95
    c=c*.90+np.array([10,11,13],np.float32)                                              # matte vinyl: no pure black or white
    c=c+(g-cv2.GaussianBlur(g,(0,0),3))[...,None]*.55                                     # pores of the skin press through
    s=cv2.GaussianBlur((cv2.GaussianBlur(g,(0,0),4)-cv2.GaussianBlur(g,(0,0),26)).clip(0),(0,0),2); s2=cv2.GaussianBlur((cv2.GaussianBlur(g,(0,0),8)-cv2.GaussianBlur(g,(0,0),45)).clip(0),(0,0),4); c=c+(s*1.0+s2*.75)[...,None]   # sheen
    al=a[...,0]; e=(al-cv2.erode(al,np.ones((5,5)))).clip(0,1); hi=(np.roll(al,2,0)<al-.2)*0+cv2.GaussianBlur((al-np.roll(np.roll(al,2,0),1,1)).clip(0),(0,0),.7); lo=cv2.GaussianBlur((al-np.roll(np.roll(al,-2,0),-1,1)).clip(0),(0,0),.7)
    c=c+(hi*10-lo*26)[...,None]                                                           # paper thickness at the cut edge
    sh=np.roll(cv2.GaussianBlur(al,(0,0),3.2),2,0)*(1-al)*.34; out=im*(1-sh[...,None]*np.array([1,.95,.85],np.float32)); return out*(1-a)+c.clip(0,255)*a
def view(k):
    plain=cv2.imread(f'views/{N[k]}.jpg').astype(np.float32); im=cv2.imread(f'v8/base{k}.png').astype(np.float32); q=lay8.SL[k]
    if k=='7': from lay7 import keep; im=keep(im,plain,cv2.imread(f'{lay8.V7}/{N[k]}.jpg').astype(np.float32),1057,877,0)   # its nose sticker already folds the right way
    L=[(lambda z,q=q:lay8.wrap(z,plain,q[0]*K,q[1]*K,q[2]*K,*q[3:6],q[6]*K,q[7]*K,*q[8:]),True)]*(k!='7')+[(lambda z,p=p:lay.put(z,p[0],p[1]*K,p[2]*K,p[3]*K,p[4],p[5]),False) for p in lay8.L[k]]
    bg=np.abs(plain-plain[40:80,40:80].mean((0,1))).max(2)<26
    for f,lit in L: c,a=layer(f,plain.shape); im=stick(im,plain,cv2.GaussianBlur(c,(0,0),.5),a,lit)
    cv2.imwrite(f'v8/c{k}.jpg',im.clip(0,255).round().astype(np.uint8),[1,96])
if __name__=='__main__': [view(k) for k in sys.argv[1:]]
