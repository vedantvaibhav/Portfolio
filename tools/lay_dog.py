# Works on the session scratch folder; kept for the method. Step 2 of 2: lay the real art on the tracked badge.
import dogfix as d,cv2,numpy as np,os,sys
from multiprocessing import Pool
UW=np.load('UW.npy'); os.makedirs('g',exist_ok=True)
START=int(sys.argv[1]) if len(sys.argv)>1 else 11
def col():                                                                         # white and green of the badge, one value for the whole clip
    R=[]
    for i in range(30,d.n,3):
        q=d.F[i][d.Y0:d.Y1,d.X0:d.X1].astype(np.float32); a=cv2.remap(d.S,d.O+UW[i][...,0]*d.Z,d.O+UW[i][...,1]*d.Z,cv2.INTER_LINEAR); m=np.hypot(UW[i][...,0],UW[i][...,1])<.9; g=d.green(a); G=d.green(q); W=m&(g<.05)&(G<.05)&(q.min(2)>150); N=m&(g>.95)&(G>.8)
        R.append([np.median(q[W],0),np.median(q[N],0),np.median(a[W][:,:3],0),np.median(a[N][:,:3],0)])
    return np.median(np.array(R),0)
COL=col()
def one(i):
    f=d.F[i].copy(); k=float(np.clip((i-START)/4,0,1))
    if k==0: cv2.imwrite(f'g/{i:03d}.png',f); return
    q=f[d.Y0:d.Y1,d.X0:d.X1].astype(np.float32); o=0; al=0
    for dx in (-.4,-.13,.13,.4):                                                          # a few samples a pixel, for clean edges
        for dy in (-.25,.25):
            m=cv2.warpAffine(UW[i],np.float32([[1,0,-dx],[0,1,-dy]]),(d.X1-d.X0,d.Y1-d.Y0),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); u,w=m[...,0],m[...,1]
            x=cv2.remap(d.S,d.O+u*d.Z,d.O+w*d.Z,cv2.INTER_LINEAR); o=o+x/8; al=al+((.93-np.hypot(u,w))*18).clip(0,1)/8
    a3=o[...,3:]/255; art=o[...,:3]/np.maximum(a3,1e-3); al=al*(a3[...,0]>.5)*k
    g=d.green(art); G=d.green(q); m=al>.9*k; W=m&(g<.05)&(G<.05)&(q.min(2)>150); N=m&(g>.95)&(G>.8)
    wt,gr,wa,ga=COL; k=(wt-gr)/(wa-ga); c=(art-ga)*k+gr          # same white and green as the frame
    r=((W|N)*1.).astype(np.float32); B=lambda x:cv2.GaussianBlur(x,(0,0),7); sh=B((q-c).clip(-45,45)*r[...,None])/(B(r)[...,None]+.05); c=c+sh      # same light falling across it
    c=cv2.GaussianBlur(c.astype(np.float32),(0,0),.45); q=q*(1-al[...,None])+c*al[...,None]; f[d.Y0:d.Y1,d.X0:d.X1]=q.clip(0,255).round(); cv2.imwrite(f'g/{i:03d}.png',f)
if __name__=='__main__':
    with Pool(4) as p: p.map(one,range(d.n))
    r=[]
    for i in (0,5,8,10,11,12,13,15,18,21,25,30,36,46,59):
        x=slice(660,805); y=slice(400,600) if i<40 else slice(490,690); r.append(np.vstack([cv2.resize(cv2.imread(f'{k}/{i:03d}.png')[x,y],(480,348),interpolation=cv2.INTER_CUBIC) for k in ('f','g')]))
    cv2.imwrite('t.jpg',np.vstack([np.hstack(r[j:j+5]) for j in (0,5,10)]),[1,92])
