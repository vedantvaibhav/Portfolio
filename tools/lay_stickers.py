# Works on the session scratch folder (views/, final/, art/, svg/); kept for the sticker positions, not runnable as is.
import cv2,numpy as np,os
from PIL import Image
import lay
K=1.752; N={'0':'00_front','1':'01_front34_left','2':'02_profile_left','3':'03_back34_left','6':'06_profile_right','7':'07_front34_right'}
# Sloosh arched so the eyes sit on top of the bridge and the ends run down the sides; halves for the profiles
s=cv2.imread('art/sloosh.png',-1); h,w=s.shape[:2]; P=190; c=cv2.copyMakeBorder(s,20,P,0,0,cv2.BORDER_CONSTANT,value=(255,255,255,0)); yy,xx=np.mgrid[:h+P+20,:w].astype(np.float32); u=(xx-w/2)/(w/2)
b=cv2.remap(c,xx,yy-150*np.abs(u)**1.7,cv2.INTER_LINEAR,borderValue=(255,255,255,0)); cv2.imwrite('art/slooshA.png',b)
cv2.imwrite('art/slooshR.png',b[:,w//2-20:]); cv2.imwrite('art/slooshL.png',b[:,:w//2+20])
def keep(im,plain,fin,cx,cy,R):
    d=(np.abs(fin-plain).max(2)>8).astype(np.uint8); d=cv2.morphologyEx(cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((3,3))),cv2.MORPH_CLOSE,np.ones((9,9))); n,l,st,_=cv2.connectedComponentsWithStats(d); i=l[int(cy),int(cx)]; assert i>0
    m=cv2.dilate((l==i).astype(np.uint8),np.ones((9,9))).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),3)[...,None]; print('kept',st[i]); return im*(1-m)+fin*m
KEEP={'0':('F',[(1035,1215)]),'1':('L',[(834,1235),(969,1100)]),'7':('R',[(785,1104)])}
L={'0':[('slooshA',502,496,142,0,1),('pug',390,558,97,-8,1),('shopos_icon',626,554,66,8,1),('heart',562,309,66,24,1),('cassette',436,699,86,12,1)],
'1':[('slooshA',364,498,146,0,.85),('shopos_icon',502,533,69,6,1),('heart',491,317,62,22,1),('tag_gets',797,1118,104,-14,.42)],
'7':[('slooshA',636,498,146,0,.85),('pug',514,540,98,-6,1),('heart',690,317,58,22,.75),('cassette',547,709,86,8,1)],
'2':[('slooshR',318,505,76,0,.92),('shopos_icon',392,533,71,4,1),('heart',366,316,58,20,.95),('christ',442,630,80,4,.95),('mysa',366,697,62,6,1),('tag_gets',566,1118,112,0,.92)],
'6':[('slooshL',682,505,76,0,.92),('pug',608,535,100,-4,1),('turntable',540,628,80,4,.95),('cassette',632,695,82,-2,1)],
'3':[('tag_gets',283,1120,108,6,.8)]}
if __name__=='__main__':
    g=[]
    for k,n in N.items():
        plain=cv2.imread(f'views/{n}.jpg').astype(np.float32); im=plain.copy()
        if k in KEEP:
            f=cv2.imread(f'final/{KEEP[k][0]}.jpg').astype(np.float32)
            for x,y in KEEP[k][1]: im=keep(im,plain,f,x,y,0)
        cv2.imwrite(f'v7/base{k}.png',im.round().astype(np.uint8))
        for a,x,y,wd,r,sq in L[k]: im=lay.put(im,a,x*K,y*K,wd*K,r,sq)
        cv2.imwrite(f'v7/g{k}.jpg',im.round().astype(np.uint8),[1,94]); g.append(Image.open(f'v7/g{k}.jpg').resize((876,1168)))
    S=Image.new('RGB',(2628,2336)); [S.paste(x,(i%3*876,i//3*1168)) for i,x in enumerate(g)]; S.save('g.jpg')
    A=['sloosh','shopos_icon','pug','heart','cassette','mysa','christ','turntable']; S=Image.new('RGB',(2400,1500),(140,140,140))
    for i,n in enumerate(A): x=Image.open(f'art/{n}.png'); x.thumbnail((540,440)); S.paste(x,(i%4*600+30,i//4*480+20),x)
    S.paste(Image.open('svg/tag_gets.png').convert('RGB').resize((620,223)),(60,1100)); S.save('v7/art7.jpg',quality=93)
