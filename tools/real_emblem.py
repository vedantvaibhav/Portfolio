"""Put the real emblem back on the bent round sticker: position, squash and light come from the picture, artwork from the file."""
import cv2,numpy as np,sys
# CX CY WIDTH HEIGHT ANGLE of the sticker as seen in the picture (degrees, clockwise)
src,art,out=sys.argv[1:4]; ex,ey,d1,d2,ang=[float(v) for v in sys.argv[4:9]]; x0=y0=0
im=cv2.imread(src).astype(np.float32); lab=cv2.cvtColor(im/255,cv2.COLOR_BGR2Lab)
A=cv2.imread(art,-1).astype(np.float32); h=A.shape[0]; R=lambda t:np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]); t=np.radians(ang)
r=(np.where(A[...,3].max(0)>128)[0][-1]-np.where(A[...,3].max(0)>128)[0][0])/2
S=R(t)@np.diag([d1/2/r,d2/2/r]); M=np.zeros((2,3)); M[:,:2]=S; M[:,2]=np.array([ex+x0,ey+y0])-S@np.array([h/2,h/2])
A[...,3]=cv2.erode(A[...,3],np.ones((9,9))); A=cv2.GaussianBlur(A,(0,0),2.6); A[...,:3]*=A[...,3:]/255; o=cv2.warpAffine(A,M.astype(np.float32),im.shape[1::-1],flags=cv2.INTER_LINEAR); a=o[...,3:]/255; rgb=o[...,:3]/np.maximum(a,1e-3)
# light on the sticker: smooth brightness of its white parts
W=(lab[...,0]>70).astype(np.float32)*(a[...,0]>.9); Lm=cv2.GaussianBlur(im*W[...,None],(0,0),14)/(cv2.GaussianBlur(W,(0,0),14)[...,None]+1e-3); 
cv2.imwrite(out,(im*(1-a)+rgb*(Lm/255).clip(0,1)*a).clip(0,255).round().astype(np.uint8),[1,96])
