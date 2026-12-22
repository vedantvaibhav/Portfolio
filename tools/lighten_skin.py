# v5 to v6: skin half a step lighter and cooler. Run from the project folder.
import cv2,numpy as np,sys,glob,os
for f in sorted(glob.glob('character-sheet/v5/blank_shirt/*.jpg')):
    im=cv2.imread(f).astype(np.float32)/255; lab=cv2.cvtColor(im,cv2.COLOR_BGR2Lab); h=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    m=((h[...,0]<34)|(h[...,0]>345))&(h[...,1]>.25)&(h[...,2]>.26); H=m.shape[0]; m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))
    # keep brows/hair/eyes out: only sizeable skin areas
    n,l,s,_=cv2.connectedComponentsWithStats(m); k=np.isin(l,[i for i in range(1,n) if s[i,4]>3000]).astype(np.float32); w=cv2.GaussianBlur(k,(0,0),5)
    L=lab[...,0]; L2=100*np.power((L/100).clip(0,1),.89)           # lifts mid tones most, keeps highlights from blowing
    lab2=lab.copy(); lab2[...,0]=L2; lab2[...,1]=lab[...,1]*.95; lab2[...,2]=lab[...,2]*.86
    o=lab+(lab2-lab)*w[...,None]; a=cv2.cvtColor(o.astype(np.float32),cv2.COLOR_Lab2BGR); cv2.imwrite('character-sheet/v6/blank_shirt/'+os.path.basename(f),(a.clip(0,1)*255).round().astype(np.uint8),[1,96])
    print(os.path.basename(f),np.median(lab[k>0],0).round(1),np.median(o[k>0],0).round(1))
