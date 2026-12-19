# Reproject Natural Earth GRAY_50M_SR (equirectangular) into Equal Earth, covering the sphere's bounding box.
import sys, math, json
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS=None
src,out=sys.argv[1],sys.argv[2]
R=np.asarray(Image.open(src).convert('L'),np.float32); RH,RW=R.shape
A1,A2,A3,A4=1.340264,-0.081106,0.000893,0.003796; M=math.sqrt(3)/2
def fwd(lam,phi):
    t=np.arcsin(M*np.sin(phi)); t2=t*t; t6=t2**3
    return lam*np.cos(t)/(M*(A1+3*A2*t2+t6*(7*A3+9*A4*t2))), t*(A1+A2*t2+t6*(A3+A4*t2))
XM=float(fwd(np.array(math.pi),np.array(0.0))[0]); YM=float(fwd(np.array(0.0),np.array(math.pi/2))[1])
OW=int(sys.argv[3]) if len(sys.argv)>3 else 2000; OH=int(round(OW*YM/XM))
x=(np.arange(OW)+.5)/OW*2*XM-XM; y=YM-(np.arange(OH)+.5)/OH*2*YM
X,Y=np.meshgrid(x,y)
t=Y.copy()
for _ in range(12):
    t2=t*t;t6=t2**3; f=t*(A1+A2*t2+t6*(A3+A4*t2))-Y; fp=A1+3*A2*t2+t6*(7*A3+9*A4*t2); t=t-f/fp
t2=t*t;t6=t2**3
lam=M*X*(A1+3*A2*t2+t6*(7*A3+9*A4*t2))/np.cos(t); phi=np.arcsin(np.clip(np.sin(t)/M,-1,1))
ok=np.abs(lam)<=math.pi
fx=(np.degrees(lam)+180)/360*RW-.5; fy=(90-np.degrees(phi))/180*RH-.5
ix=np.clip(np.floor(fx).astype(int),0,RW-2); iy=np.clip(np.floor(fy).astype(int),0,RH-2); tx=np.clip(fx-ix,0,1); ty=np.clip(fy-iy,0,1)
v=(R[iy,ix]*(1-tx)+R[iy,ix+1]*tx)*(1-ty)+(R[iy+1,ix]*(1-tx)+R[iy+1,ix+1]*tx)*ty
im=Image.fromarray(np.clip(v,0,255).astype(np.uint8))
# keep the light and shadow, damp the broad lowland/highland tint, centre on mid grey (as the portal's country relief)
b=np.asarray(im.filter(ImageFilter.GaussianBlur(OW/120)),np.float32); v=np.asarray(im,np.float32)
o=128+(v-b)*2.2+(v-v[ok].mean())*0.35
o=np.where(ok,o,128)
Image.fromarray(np.clip(o,0,255).astype(np.uint8)).save(out,quality=82)
print(OW,OH,XM,YM)
