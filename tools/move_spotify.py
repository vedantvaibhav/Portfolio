# Works on the session scratch folder; kept for the positions and method, not runnable as is.
"""Spotify: taken off the jaw, put small on the forehead beside the fringe, behind the hair where hair crosses it."""
import cv2,numpy as np,lay
from lay7 import K,N
from stick import layer,stick
D='/home/user/Portfolio/character-sheet/v8/views/'; OLD={'0':(441,700),'6':(632,695),'7':(556,709)}; NEW={'0':(433,306,38,-12,1),'1':(320,305,38,-12,.86),'7':(593,307,38,-12,.98),'6':(697,311,38,-6,.42)}
SRC={'0':'f02','1':'f11','6':'c6','7':'c7'}
for k,(x,y,w,r,q) in NEW.items():
    plain=cv2.imread(f'views/{N[k]}.jpg').astype(np.float32); im=cv2.imread(f'v8/{SRC[k]}.jpg').astype(np.float32)
    if k in OLD:
        m=np.zeros(im.shape[:2],np.float32); cv2.circle(m,tuple(int(v*K) for v in OLD[k]),70,1,-1); m=cv2.GaussianBlur(m,(0,0),4)[...,None]; im=im*(1-m)+plain*m
    c,a=layer(lambda z:lay.put(z,'spotify',x*K,y*K,w*K,r,q),plain.shape)
    hide=(plain.mean(2)<88)|(np.abs(plain-plain[40:80,40:80].mean((0,1))).max(2)<26); hide=cv2.dilate(cv2.morphologyEx(hide.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5))),np.ones((3,3))); a=a*cv2.GaussianBlur(1-hide.astype(np.float32),(0,0),.9)[...,None]
    im=stick(im,plain,cv2.GaussianBlur(c,(0,0),.4),a,False); cv2.imwrite(D+N[k]+'.jpg',im.clip(0,255).round().astype(np.uint8),[1,96])
