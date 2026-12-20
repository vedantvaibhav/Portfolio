import sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
SRC='/tmp/claude-0/s/024602863927/scratchpad/dl/front.jpg'
im=Image.open(SRC).convert('RGB'); A=np.asarray(im).astype(float)
mx=A.max(-1); mn=A.min(-1); sat=(mx-mn)/(mx+1e-6)
def quad(p0,c,p1,n=40):
    t=np.linspace(0,1,n)[:,None]; p0,c,p1=map(np.array,(p0,c,p1))
    return (1-t)**2*p0+2*(1-t)*t*c+t**2*p1
# eye: outer corner, inner corner, upper control, lower control (full-res px)
EYES=json.load(open(sys.argv[1]))
masks={}
for k,e in EYES.items():
    up=quad(e['o'],e['u'],e['i']); lo=quad(e['i'],e['l'],e['o'])
    poly=[tuple(p) for p in np.vstack([up,lo])]
    m=Image.new('L',im.size,0); ImageDraw.Draw(m).polygon(poly,fill=255)
    P=np.asarray(m)>0
    cx,cy=e['c']; yy,xx=np.mgrid[:A.shape[0],:A.shape[1]]
    iris=(xx-cx)**2+(yy-cy)**2<=e['r']**2
    D=ndimage.binary_dilation(P,iterations=8)
    eye=P|(D&(sat<0.28)&(mx>105))
    eye=ndimage.binary_closing(eye,iterations=3); eye=ndimage.binary_fill_holes(eye)
    lab,n=ndimage.label(eye); s=ndimage.sum(eye,lab,range(1,n+1)); eye=lab==(np.argmax(s)+1)
    masks[k]=(eye,poly)
np.save('/tmp/claude-0/s/024602863927/scratchpad/build/eyemasks.npy',np.stack([masks[k][0] for k in sorted(masks)]))
# overlay preview
ov=im.copy(); d=ImageDraw.Draw(ov)
for k,(eye,poly) in masks.items():
    red=Image.new('RGB',im.size,(255,0,255)); ov=Image.composite(red,ov,Image.fromarray((eye*110).astype(np.uint8)))
    ImageDraw.Draw(ov).line(poly+[poly[0]],fill=(0,255,0),width=1)
ov.crop((330,1020,1000,1180)).resize((1340,320)).save('/tmp/claude-0/s/024602863927/scratchpad/build/eyecheck.png')
