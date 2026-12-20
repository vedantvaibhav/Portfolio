import json, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
D='/tmp/claude-0/s/024602863927/scratchpad/'
OUT='/home/user/Portfolio/assets/bust/'
import os; os.makedirs(OUT,exist_ok=True)
src=np.asarray(Image.open(D+'dl/front.jpg').convert('RGB')).astype(np.float32)
cut=np.asarray(Image.open(D+'dl/front_cut.png'))
alpha=cut[...,3].astype(np.float32)/255
H,W=alpha.shape
masks=np.load(D+'build/eyemasks.npy')  # L,R sorted
eyes=json.load(open(D+'build/eyes.json'))
mx=src.max(-1); mn=src.min(-1); sat=(mx-mn)/(mx+1e-6)
yy,xx=np.mgrid[:H,:W]
X0,Y0,X1,Y1=59,324,1264,2564
layout={'size':[X1-X0,Y1-Y0],'eyes':{}}
rgb=src.copy()
for i,k in enumerate(['L','R']):
    m=masks[i]; e=eyes[k]
    scl=m&(sat<0.18)&(mx>175)
    col=np.array([228,219,207],np.float32)
    mf=ndimage.gaussian_filter(m.astype(np.float32),1.2)
    mgrow=ndimage.binary_dilation(m,iterations=2)
    rgb[mgrow]=np.array([62,36,26],np.float32)  # lash line ring
    rgb[m]=col  # flat sclera under everything
    ys,xs=np.nonzero(m); bx0,by0,bx1,by1=xs.min()-3,ys.min()-3,xs.max()+4,ys.max()+4
    # soft mask png
    mm=(np.clip(mf*1.6-0.3,0,1)*255).astype(np.uint8)[by0:by1,bx0:bx1]
    Image.fromarray(np.dstack([np.full_like(mm,255)]*3+[mm])).save(OUT+f'eye-{k}-mask.png')
    # shading overlay: upper-lid shadow + corner falloff
    sub=m[by0:by1,bx0:bx1]
    top=np.full(sub.shape,1e9)
    for x in range(sub.shape[1]):
        col_=np.nonzero(sub[:,x])[0]
        if len(col_): top[:,x]=np.arange(sub.shape[0])-col_.min()
    h=sub.shape[0]; w=sub.shape[1]
    nx=(np.arange(w)-w/2)/(w/2); nx=np.abs(nx)[None,:]
    a=0.62*np.exp(-np.clip(top,0,None)/9.0)+0.35*nx**3
    bot=np.full(sub.shape,1e9)
    for x in range(w):
        col_=np.nonzero(sub[:,x])[0]
        if len(col_): bot[:,x]=col_.max()-np.arange(h)
    a+=0.22*np.exp(-np.clip(bot,0,None)/5.0)
    a=np.clip(a,0,0.85)
    sh=np.zeros((h,w,4),np.uint8); sh[...,0]=58; sh[...,1]=30; sh[...,2]=18; sh[...,3]=(a*255).astype(np.uint8)
    Image.fromarray(sh).save(OUT+f'eye-{k}-shade.png')
    # iris: real iris, fill hidden top/bottom by vertical mirror
    cx,cy=e['c']; r=e['r']
    R=r+2
    ir=np.zeros((2*R,2*R,4),np.uint8)
    vis=ndimage.binary_erosion(m,iterations=4)&(np.abs(yy-cy)<22)
    for j in range(2*R):
        for i2 in range(2*R):
            x=cx-R+i2; y=cy-R+j; d=np.hypot(x-cx,y-cy)
            if d>r+1: continue
            th=np.arctan2(y-cy,x-cx); px,py=x,y
            if not vis[y,x]:
                for k2 in range(1,180):
                    found=False
                    for sgn in (1,-1):
                        t2=th+sgn*k2*np.pi/180
                        qx=int(round(cx+d*np.cos(t2))); qy=int(round(cy+d*np.sin(t2)))
                        if vis[qy,qx]: px,py=qx,qy; found=True; break
                    if found: break
            ir[j,i2,:3]=src[py,px]; ir[j,i2,3]=int(255*np.clip(r+0.5-d,0,1))
    Image.fromarray(ir).save(OUT+f'iris-{k}.png')
    layout['eyes'][k]={'box':[bx0-X0,by0-Y0,bx1-bx0,by1-by0],'iris':[cx-R-X0,cy-R-Y0,2*R,2*R]}
# head / body split along jaw curve
def jaw_y(x):
    # quadratic through (440,1690),(662,1772),(885,1690)
    t=(x-440)/(885-440); return 1690+(1772-1690)*4*t*(1-t)
jy=np.where((xx>=440)&(xx<=885),jaw_y(xx),1690)
head_a=alpha*np.clip((jy-yy)/18+0.5,0,1)
body_keep=((yy>1690)|((xx>440)&(xx<885)&(yy>1560))).astype(np.float32)
body_keep=ndimage.gaussian_filter(body_keep,3)
body_a=alpha*body_keep
def save(a,name):
    im=np.dstack([rgb,a*255]).clip(0,255).astype(np.uint8)[Y0:Y1,X0:X1]
    Image.fromarray(im).save(OUT+name+'.webp',quality=88,method=6)
save(head_a,'head'); save(body_a,'body')
layout['jawTop']=1560-Y0
json.dump(layout,open(OUT+'layout.json','w'),indent=1,default=int)
print(layout)
