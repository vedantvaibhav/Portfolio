# Works on the session scratch folder; kept for the positions and method, not runnable as is.
"""Dog moved back round the cheek (front view shows half of it); turntable taken off."""
import cv2,numpy as np,sys
from concurrent.futures import ThreadPoolExecutor
from lay7 import K,N
from stick import stick
N=dict(N,**{'5':'05_back34_right'}); V8='/home/user/Portfolio/character-sheet/v8/views/'; OUT=sys.argv[1]
OFF={'0':[(388,582)],'6':[(612,560),(540,628)],'7':[(516,562),(448,630)],'5':[]}
# centre x,y, half width, horizontal bend a*s+b*s^2, tilt
P={'0':(None,590,48,.46,.27,-6),'7':(463,590,48,.80,.10,-5),'6':(562,590,48.5,1,0,-4),'5':(669,590,48,.50,-.12,-4)}
A=cv2.imread('art/pug.png',-1).astype(np.float32); A[...,:3]*=A[...,3:]/255; H=A.shape[0]; ys,xs=np.where(A[...,3]>128); C=((xs.min()+xs.max())/2,(ys.min()+ys.max())/2); R=(xs.max()-xs.min())/2
def view(k):
    plain=cv2.imread(f'views/{N[k]}.jpg').astype(np.float32); im=cv2.imread(V8+N[k]+'.jpg').astype(np.float32); d=(np.abs(im-plain).max(2)>5).astype(np.uint8); d=cv2.morphologyEx(cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((3,3))),cv2.MORPH_CLOSE,np.ones((9,9)))
    n,l,_,_=cv2.connectedComponentsWithStats(d)
    for x,y in OFF[k]:
        i=l[int(y*K),int(x*K)]; assert i>0; m=cv2.GaussianBlur(cv2.dilate((l==i).astype(np.uint8),np.ones((19,19))).astype(np.float32),(0,0),3)[...,None]; im=im*(1-m)+plain*m
    cx,cy,r,a,b,t=P[k]; yy,xx=np.mgrid[:im.shape[0],:im.shape[1]].astype(np.float32); X,Y=xx/K,yy/K
    if cx is None: cx=np.interp(Y,[520,540,560,580,595,620,640,660],[336,338,341,343.5,345,349,355,362]).astype(np.float32)   # the edge of the face
    q=(X-cx)/r; s=q/a if b==0 else (-a+np.sqrt(np.maximum(a*a+4*b*q,0)))/(2*b); s=np.where(a*a+4*b*q<=0,9,s); v=(Y-cy)/r; th=np.radians(t); u=s*np.cos(th)+v*np.sin(th); w=-s*np.sin(th)+v*np.cos(th)
    src=cv2.GaussianBlur(A,(0,0),max(.3,.4*R/(r*K))); o=cv2.remap(src,(C[0]+u*R).astype(np.float32),(C[1]+w*R).astype(np.float32),cv2.INTER_LINEAR,borderValue=(0,0,0,0)); al=o[...,3:]/255
    if k=='0': al=al*((X-cx)*K+.5).clip(0,1)[...,None]
    bg=np.abs(plain-plain[40:80,40:80].mean((0,1))).max(2)<26; hide=(plain.mean(2)<62)|bg; hide=cv2.morphologyEx(hide.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7))); al=al*cv2.GaussianBlur(1-cv2.dilate(hide,np.ones((3,3))).astype(np.float32),(0,0),.9)[...,None]
    c=o[...,:3]/np.maximum(o[...,3:]/255,1e-3); e={'0':s,'7':(s+1)*1.2,'5':(1-s)*1.1}.get(k); c=c if e is None else c*(.74+.26*np.sin(np.clip(e,0,1)*np.pi/2))[...,None].astype(np.float32); im=stick(im,plain,cv2.GaussianBlur(c,(0,0),.4),al,False); cv2.imwrite(f'{OUT}/{N[k]}.jpg',im.clip(0,255).round().astype(np.uint8),[1,96])
with ThreadPoolExecutor(4) as p: list(p.map(view,P))
