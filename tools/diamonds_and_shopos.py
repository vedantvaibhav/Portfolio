# Works on the session scratch folder; kept for the positions and method, not runnable as is.
"""shopOS moved back round the cheek and relit, Christ carried on to the back view, studs changed to diamonds."""
import cv2,numpy as np,sys
from concurrent.futures import ThreadPoolExecutor
from lay7 import K,N
from stick import stick
N=dict(N,**{'3':'03_back34_left','5':'05_back34_right'}); V9='/home/user/Portfolio/character-sheet/v9/views/'; OUT=sys.argv[1]
def art(n):
    A=cv2.imread(f'art/{n}.png',-1).astype(np.float32); A[...,:3]*=A[...,3:]/255; ys,xs=np.where(A[...,3]>128); return A,((xs.min()+xs.max())/2,(ys.min()+ys.max())/2),(xs.max()-xs.min())/2
OFF={'0':(626,540),'1':(502,528),'2':(392,520)}
# sticker: centre x,y, half width, bend a*s+b*s^2 towards the face side, tilt. Same spot on the head in every view.
C=dict(zip('0123',[None]*4)); F={'0':(.46,.27),'1':(.80,.10),'2':(1,0),'3':(.50,-.12)}; X0={'0':None,'1':537,'2':438,'3':331}; U=48.
ST={'0':[('shopos_icon',22,545,33,8)],'1':[('shopos_icon',22,543,33,6)],'2':[('shopos_icon',22,541,33,4)],'3':[('shopos_icon',22,541,33,4),('christ',-4,628,37.5,4)]}
GEM={'0':[('0L',321.6,579.6),('0R',681.6,579.6)],'1':[('1',614.9,577.2)],'2':[('2',513.5,574.2)],'3':[('3',362.6,574.6)],'5':[('5',636.8,573.6)],'6':[('6',490,573)],'7':[('7',396.5,577)]}; GR=9.6
def view(k):
    plain=cv2.imread(f'views/{N[k]}.jpg').astype(np.float32); im=cv2.imread(V9+N[k]+'.jpg').astype(np.float32); hh,ww=im.shape[:2]; yy,xx=np.mgrid[:hh,:ww].astype(np.float32); X,Y=xx/K,yy/K
    if k in OFF:
        d=(np.abs(im-plain).max(2)>5).astype(np.uint8); d=cv2.morphologyEx(cv2.morphologyEx(d,cv2.MORPH_OPEN,np.ones((3,3))),cv2.MORPH_CLOSE,np.ones((9,9))); l=cv2.connectedComponents(d)[1]; i=l[int(OFF[k][1]*K),int(OFF[k][0]*K)]; assert i>0
        m=cv2.GaussianBlur(cv2.dilate((l==i).astype(np.uint8),np.ones((19,19))).astype(np.float32),(0,0),3)[...,None]; im=im*(1-m)+plain*m
    bg=np.abs(plain-plain[40:80,40:80].mean((0,1))).max(2)<26; hide=(plain.mean(2)<62)|bg; hide=cv2.dilate(cv2.morphologyEx(hide.astype(np.uint8),cv2.MORPH_OPEN,np.ones((7,7))),np.ones((3,3))); vis=cv2.GaussianBlur(1-hide.astype(np.float32),(0,0),.9)[...,None]
    for n,off,cy,r,t in ST.get(k,[]):
        a,b=F[k]; x0=np.interp(Y,[500,520,540,560,583,597],[671,670.3,667.4,664.6,661.7,659.4]).astype(np.float32) if k=='0' else X0[k]
        A,c0,R=art(n); A=cv2.GaussianBlur(A,(0,0),max(.3,.4*R/(r*K))); th=np.radians(t); o=0
        def at(dx,dy):
            q=(x0-X-dx)/U; s=q/a if b==0 else (-a+np.sqrt(np.maximum(a*a+4*b*q,0)))/(2*b); s=np.where(a*a+4*b*q<=0,9,s)   # s grows towards the nose
            u0=(off-s*U)/r; v=(Y+dy-cy)/r; u=u0*np.cos(th)+v*np.sin(th); w=-u0*np.sin(th)+v*np.cos(th)
            return s,cv2.remap(A,(c0[0]+u*R).astype(np.float32),(c0[1]+w*R).astype(np.float32),cv2.INTER_LINEAR,borderValue=(0,0,0,0))
        for dx in ((-.4,-.2,0,.2,.4) if k in '03' else (-.25,.25)):                       # several samples a pixel, so squeezed art has clean edges
            for dy in (-.25,.25): o=o+at(dx/K,dy/K)[1]
        o=o/(10 if k in '03' else 4); s=at(0,0)[0]; al=o[...,3:]/255*vis
        if k=='0': al=al*((x0-X)*K+.5).clip(0,1)[...,None]
        e={'0':s,'1':(s+1)*1.2,'3':(1.6-s)*1.1}.get(k); c=o[...,:3]/np.maximum(o[...,3:]/255,1e-3)
        if e is not None: c=c*(.74+.26*np.sin(np.clip(e,0,1)*np.pi/2))[...,None].astype(np.float32)
        im=stick(im,plain,cv2.GaussianBlur(c,(0,0),.4),al,False)
    for g,cx,cy in GEM.get(k,[]):
        x,y=int(cx*K),int(cy*K); m=np.zeros((hh,ww),np.uint8); cv2.ellipse(m,(x,y),(17,18),0,0,360,1,-1)
        if k=='3': m[X>366.5]=0
        if k=='5': m[(X<633)|(X>642.5)]=0
        y0,x1=y-60,x-60; sub=cv2.inpaint(im[y0:y+60,x1:x+60].clip(0,255).astype(np.uint8),m[y0:y+60,x1:x+60],5,cv2.INPAINT_TELEA).astype(np.float32); mm=cv2.GaussianBlur(m[y0:y+60,x1:x+60].astype(np.float32),(0,0),.8)[...,None]; im[y0:y+60,x1:x+60]=im[y0:y+60,x1:x+60]*(1-mm)+sub*mm
        G=cv2.imread(f'{DG}/{g}.png',-1).astype(np.float32); G[...,:3]*=G[...,3:]/255; W=G.shape[0]; z=W/(3*GR*K); G=cv2.GaussianBlur(G,(0,0),.42*z)
        o=cv2.remap(G,((X-cx)*K*z+W/2).astype(np.float32),((Y-cy)*K*z+W/2).astype(np.float32),cv2.INTER_LINEAR,borderValue=(0,0,0,0)); al=o[...,3]/255
        if k=='3': al=al*((366.2-X)*K+.5).clip(0,1)
        if k=='5': al=al*((X-633.2)*K+.5).clip(0,1)
        f=al/np.maximum(o[...,3]/255,1e-3); skin=1-bg.astype(np.float32); sh=np.roll(cv2.GaussianBlur(al,(0,0),3),3,0)*.5*skin
        im=im*(1-sh[...,None]*np.array([1,.95,.85],np.float32)); im=im*(1-al[...,None])+o[...,:3]*f[...,None]
    cv2.imwrite(f'{OUT}/{N[k]}.jpg',im.clip(0,255).round().astype(np.uint8),[1,96])
DG='gem'
if __name__=='__main__':
    with ThreadPoolExecutor(4) as p: list(p.map(view,'0123567'))
