# One-off mock: headphones, clip-on player and wire over a jacket front view. Run in a folder holding a.jpg (the take), clip_-014.png (tools/clip_player.py) and ../tape/hp2 (tools/headphones.py).
from PIL import Image, ImageFilter, ImageDraw
import numpy as np, cv2
A=Image.open('a.jpg').convert('RGBA'); f=Image.open('/home/user/Portfolio/previews/video-turn/assets/seq/bust/039.webp').convert('RGBA')
g1=cv2.cvtColor(np.asarray(Image.alpha_composite(Image.new('RGBA',f.size,(222,217,211,255)),f).convert('RGB')),cv2.COLOR_RGB2GRAY); g2=cv2.cvtColor(np.asarray(A.convert('RGB')),cv2.COLOR_RGB2GRAY)
s=cv2.SIFT_create(4000); k1,d1=s.detectAndCompute(g1[:980],None); k2,d2=s.detectAndCompute(g2[:1330],None)
m=[a for a,b in cv2.BFMatcher().knnMatch(d1,d2,k=2) if a.distance<.7*b.distance]
M,inl=cv2.estimateAffinePartial2D(np.float32([k1[x.queryIdx].pt for x in m]),np.float32([k2[x.trainIdx].pt for x in m]),ransacReprojThreshold=3); print(M.round(3),int(inl.sum()))
warp=lambda n:Image.fromarray(cv2.warpAffine(np.asarray(Image.open(f'../tape/hp2/{n}_039.png').convert('RGBA')),M,A.size,flags=cv2.INTER_CUBIC))
# the band goes behind the head: cut him out of the plain backdrop first
rgb=np.asarray(A.convert('RGB')).astype(int); bg=rgb[:60].reshape(-1,3).mean(0); d=np.abs(rgb-bg).max(-1); mask=np.zeros((rgb.shape[0]+2,rgb.shape[1]+2),np.uint8); im=np.asarray(A.convert('RGB')).copy(); cv2.floodFill(im,mask,(5,5),(0,0,0),(3,)*3,(3,)*3,4|(255<<8)|cv2.FLOODFILL_MASK_ONLY); cut=np.where(mask[1:-1,1:-1]>0,0,255).astype(np.uint8); cut=cv2.morphologyEx(cut,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); him=A.copy(); him.putalpha(Image.fromarray(cut).filter(ImageFilter.GaussianBlur(1.2)))
# sleeves: cut off just above the stitched hem, along the sleeve's own direction
def trim(m,n=62):
    H,W=m.shape; o=m.copy()
    for side,(dx,dy) in (('l',(.31,-.95)),('r',(-.31,-.95))):
        s=cv2.warpAffine(m,np.float32([[1,0,dx*n],[0,1,dy*n]]),(W,H)); z=np.zeros_like(m); 
        if side=='l': z[1700:,:462]=1
        else: z[1700:,1292:]=1
        o=np.where(z>0,np.minimum(o,s),o)
    return o
him.putalpha(Image.fromarray(trim(np.asarray(him.getchannel('A')))))
def scene(color, player=True):
    c=Image.new('RGBA',A.size,color); c.alpha_composite(warp('back')); c.alpha_composite(him); c.alpha_composite(warp('front'))
    if player:
        X,Y,k=1118,1822,1.04; p=Image.open('clip_-014.png').convert('RGBA'); p=p.resize((int(600*k),)*2,Image.LANCZOS); sh=Image.new('RGBA',p.size,(12,12,8,0)); sh.putalpha(p.getchannel('A').point(lambda v:v*150//255).filter(ImageFilter.GaussianBlur(13)))
        L=Image.new('RGBA',A.size); at=(X-p.width//2,Y-p.height//2); L.paste(sh,(at[0]+10,at[1]+20)); c.alpha_composite(L)
        # the wire: down from the right ear cup, over the collar, a loop past the player's lower edge and up into the plug
        def curve(P,n=160): t=np.linspace(0,1,n)[:,None]; P=np.array(P,float); return (1-t)**3*P[0]+3*(1-t)**2*t*P[1]+3*(1-t)*t*t*P[2]+t**3*P[3]
        plug=(X+int(.55*100*k)-6,Y+int(1.52*100*k)); q=np.vstack([curve([PAD,(PAD[0]+18,PAD[1]+250),(1300,1520),(1312,1760)]),curve([(1312,1760),(1322,1990),(1225,2230),plug])])
        w=Image.new('RGBA',(A.width*2,A.height*2)); d=ImageDraw.Draw(w); Q=[tuple(v) for v in q*2]
        s0=Image.new('RGBA',w.size); ds=ImageDraw.Draw(s0); ds.line([(x+10,y+16) for x,y in Q],fill=(12,12,8,130),width=20,joint='curve'); s0=s0.filter(ImageFilter.GaussianBlur(8))
        d.line(Q,fill=(188,186,180,255),width=20,joint='curve'); d.line([(x-3,y-1) for x,y in Q],fill=(247,246,242,255),width=11,joint='curve')
        body=Image.new('RGBA',A.size); body.paste(s0.resize(A.size,Image.LANCZOS),(0,0),him.getchannel('A')); c.alpha_composite(body); c.alpha_composite(w.resize(A.size,Image.LANCZOS)); c.alpha_composite(p,at)
    return c.convert('RGB')
import json
P=json.load(open('/home/user/Portfolio/previews/walkman/assets/scene.json'))['bust']; print({k:(v[39] if isinstance(v,list) else v) for k,v in P.items() if k.startswith('pads')})
r=P['pads'][39] if isinstance(P.get('pads'),list) else None; r=r[:2] if r else (870,600); PAD=tuple(float(v) for v in (M@np.array([r[0],r[1],1]))); print('pad',PAD)
if __name__=='__main__':
    c=scene((169,198,255,255)); c.save('mock.png'); S=Image.new('RGB',(1560,1000)); S.paste(c.resize((750,1000)),(0,0)); S.paste(c.crop((720,1250,1520,2250)).resize((800,1000)),(760,0)); S.save('t.jpg',quality=94)
