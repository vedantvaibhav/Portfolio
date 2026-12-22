# Works on the session scratch folder; kept for the method. Step 1 of 2: follow the badge through a clip.
"""Track the round dog sticker through the clip and lay the real art back on it, lit like the frame."""
import cv2,numpy as np,glob,time
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter1d
F=[cv2.imread(f) for f in sorted(glob.glob('f/*.png'))]; n=len(F)
A=cv2.imread('../s6/art/pug.png',-1).astype(np.float32); A[...,:3]*=A[...,3:]/255; ys,xs=np.where(A[...,3]>128); C=((xs.min()+xs.max())/2,(ys.min()+ys.max())/2); R0=(xs.max()-xs.min())/2
S=cv2.resize(A[int(C[1]-R0*1.1):int(C[1]+R0*1.1),int(C[0]-R0*1.1):int(C[0]+R0*1.1)],(176,176),interpolation=cv2.INTER_AREA); Z=80.; O=88.
def green(b): b=b.astype(np.float32); return ((b[...,1]-b[...,2]-15)/60).clip(0,1)
SG=np.dstack([green(S)]); 
X0,Y0,X1,Y1=380,640,680,815; yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32)
s_=1662/1800; al=.763*s_                                                       # sheet pixels -> clip pixels
ex=np.interp(yy,[500,900],[0,1])
SH=np.interp((yy-732)/1.237,[-70,-50,-30,-10,5,30,50,70],[-8.5,-6.5,-3.5,-1,.5,4.5,10.5,17.5])*1.237     # the edge of the cheek, as in the front view
U=58.3
def smap(p):                                                                      # smooth bend, exact for the later frames
    cx,a,b,cy,h=p; t=-.10; d=xx-(cx+SH*h); D=a*a+4*b*d; s=d/a if abs(b)<.02 else (-a+np.sqrt(np.maximum(D,0)))/(2*b); s=np.where(D<=0,-3,s); v=(yy-cy)/U
    return np.dstack([s*np.cos(t)+v*np.sin(t),-s*np.sin(t)+v*np.cos(t)]).astype(np.float32)
A0=34                                                                            # from here back, follow the pixels
if __name__=='__main__':
    P=np.load('P_smooth.npy'); UW=np.zeros((n,)+xx.shape+(2,),np.float32)
    for i in range(A0,n): UW[i]=smap(P[i])
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(0); dis.setPatchSize(8); dis.setPatchStride(2); dis.setVariationalRefinementIterations(12)
    up=lambda f:cv2.resize(cv2.cvtColor(f[Y0:Y1,X0:X1],cv2.COLOR_BGR2GRAY),None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); gx,gy=np.meshgrid(np.arange(X1-X0,dtype=np.float32),np.arange(Y1-Y0,dtype=np.float32))
    for i in range(A0-1,-1,-1):
        fl=cv2.resize(dis.calc(up(F[i]),up(F[i+1]),None),(X1-X0,Y1-Y0),interpolation=cv2.INTER_AREA)/2; fl=cv2.GaussianBlur(fl,(0,0),1.5)
        UW[i]=cv2.remap(UW[i+1],gx+fl[...,0],gy+fl[...,1],cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    np.save('UW.npy',UW)
    G=[green(f[Y0:Y1,X0:X1]) for f in F]
    for i in range(0,n,4):
        g=cv2.remap(SG,O+UW[i][...,0]*Z,O+UW[i][...,1]*Z,cv2.INTER_LINEAR); print(i,'miss',round(float((cv2.GaussianBlur(g-G[i],(0,0),1.2)**2).sum()/max(G[i].sum(),1)),3))
