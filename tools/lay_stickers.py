# Works on the session scratch folder; kept for the positions and method, not runnable as is.
"""Sticker layout, round 8. Positions are on a 1000 px wide view. Needs: views/ (plain), V7 (last approved views), art/."""
import cv2,numpy as np
from PIL import Image
import lay
from lay7 import K,N,keep
V7='/home/user/Portfolio/character-sheet/v7/views'
# shopOS: the owner's file as it is, white paper cut close around it
l=cv2.imread('/tmp/claude-0/-home-user-Portfolio/7900256c-ef07-5c95-8bfd-cbee4157696d/images/22.png',-1).astype(np.float32); l=cv2.copyMakeBorder(l,16,16,16,16,cv2.BORDER_CONSTANT); l[...,:3]*=l[...,3:]/255
l=cv2.resize(l,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC).clip(0,255); E=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); o=(l[...,3]>127).astype(np.uint8); d=cv2.dilate(o,E(34)); d=cv2.erode(cv2.dilate(d,E(14)),E(14))
d=cv2.GaussianBlur(d*255.,(0,0),3); d=((d-100)/56).clip(0,1)*255; cv2.imwrite('art/shopos_icon.png',np.dstack([l[...,:3]+255*(1-l[...,3:]/255),d]).round().astype(np.uint8))
# Sloosh wrapped over a nose: s = distance along the paper from the ridge. far/near = how much each side wall faces us, top = the flat bridge
S0=cv2.imread('art/sloosh.png',-1).astype(np.float32); H,W=S0.shape[:2]; S0[...,:3]*=S0[...,3:]/255
def wrap(im,plain,cx,cy,w,L,top,R,dropL,dropR,rot=0,lo=-1,hi=1):
    """w: width in px the flat sticker would have; L,top,R: horizontal squeeze left wall, bridge, right wall; drop: px each side falls"""
    s=np.linspace(-1,1,2001); t=lambda a:1/(1+np.exp(-a/.045)); g=L*t(-.34-s)+R*t(s-.34)+top*(1-t(-.34-s)-t(s-.34)); X=np.cumsum(g)*(w/2)*(s[1]-s[0]); X-=np.interp(0,s,X)
    q=lambda a:np.maximum(np.abs(a)-.12,0)**1.55/.88**1.55; Y=np.where(s<0,dropL,dropR)*q(s)
    r=np.radians(rot); yy,xx=np.mgrid[:im.shape[0],:im.shape[1]].astype(np.float32); dx=(xx-cx)*np.cos(r)+(yy-cy)*np.sin(r); dy=-(xx-cx)*np.sin(r)+(yy-cy)*np.cos(r)
    ss=np.interp(dx,X,s,left=-9,right=9); yo=np.interp(ss,s,Y); u=(ss+1)/2*W; v=(dy-yo)/(w/W)+H/2; a=np.where((ss<lo)|(ss>hi),-1e4,u).astype(np.float32)
    k=w/W; src=cv2.GaussianBlur(S0,(0,0),max(.3,.4/k)); o=cv2.remap(src,a,v.astype(np.float32),cv2.INTER_LINEAR,borderValue=(0,0,0,0)); al=o[...,3:]/255
    if lo>-1 or hi<1:  # side view: the outline of the nose cuts it
        bg=np.abs(plain-plain[40:80,40:80].mean((0,1))).max(2)<26; bg=cv2.morphologyEx(bg.astype(np.uint8),cv2.MORPH_OPEN,np.ones((15,15))); al=al*cv2.GaussianBlur(1-cv2.dilate(bg,np.ones((3,3))).astype(np.float32),(0,0),1)[...,None]; o=np.dstack([o[...,:3]*(al/np.maximum(o[...,3:]/255,1e-3)),al*255])
    # light of the nose itself, taken from the skin under the sticker
    G=cv2.GaussianBlur(plain.mean(2),(0,0),7); m=al[...,0]>.5; f=(G/np.percentile(G[m],80)).clip(.55,1.12)[...,None]**.75
    return im*(1-al)+(o[...,:3]*f).clip(0,255)*al
SL={'0':(502,498,166,.74,.98,.74,17,17),'1':(364,500,166,.42,.84,.92,12,20),'7':(636,500,166,.92,.84,.42,20,12),'2':(270,492,166,.35,.60,.92,8,12,13,-.5,1),'6':(730,492,166,.92,.60,.35,12,8,-13,-1,.5)}
KEEP={'0':[(1035,1215),(985,541)],'1':[(834,1235),(969,1100),(860,555),(1370,1965)],'2':[(640,1221),(775,1104),(641,554),(992,1959)],'6':[(946,1100)],'7':[(785,1104),(1209,555)]}
L={'0':[('pug',388,582,95,-8,1),('shopos_icon',626,556,68,8,1),('spotify',441,700,56,10,1)],'1':[('shopos_icon',502,535,71,6,1)],'7':[('pug',516,562,96,-6,1),('spotify',556,709,56,8,1)],
'2':[('shopos_icon',392,535,73,4,1)],'6':[('pug',612,560,97,-4,1),('spotify',632,695,56,-2,1)]}
if __name__=='__main__':
    g=[]
    for k in L:
        plain=cv2.imread(f'views/{N[k]}.jpg').astype(np.float32); f=cv2.imread(f'{V7}/{N[k]}.jpg').astype(np.float32); im=plain.copy()
        for x,y in KEEP[k]: im=keep(im,plain,f,x,y,0)
        cv2.imwrite(f'v8/base{k}.png',im.round().astype(np.uint8))
        c=SL[k]; im=wrap(im,plain,c[0]*K,c[1]*K,c[2]*K,*c[3:6],c[6]*K,c[7]*K,*c[8:])
        for a,x,y,wd,r,sq in L[k]: im=lay.put(im,a,x*K,y*K,wd*K,r,sq)
        cv2.imwrite(f'v8/g{k}.jpg',im.round().astype(np.uint8),[1,94]); x=int(c[0]*K); x0=max(0,min(1752-1000,x-500)); g.append(Image.open(f'v8/g{k}.jpg').crop((x0,420,x0+1000,1400)).resize((800,784)))
    S=Image.new('RGB',(2400,1568)); [S.paste(x,(i%3*800,i//3*784)) for i,x in enumerate(g)]
    A=['sloosh','shopos_icon','pug','spotify']; C=Image.new('RGB',(1600,1200),(140,140,140))
    for i,n in enumerate(A): x=Image.open(f'art/{n}.png').convert('RGBA'); x.thumbnail((700,540)); C.paste(x,(i%2*800+50,i//2*600+30),x)
    C.save('v8/art8.jpg',quality=94); S.paste(C.resize((800,600)),(1600,784)); S.save('g.jpg',quality=92)
