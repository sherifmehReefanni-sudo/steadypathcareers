"""Sculpts the 3D Sam (Dec 22, 2026) as solid shapes and packs them into assets/sam3d.bin. Measurements and colors come from the
approved flat drawings (viewBox 0 0 320 470): x = svgX - 160, y = 454 - svgY, z toward the viewer.
Run: python3 _tools/sam/3d/sculpt.py   (needs numpy, scipy, scikit-image, fast-simplification, numba)
DETAIL is the share of triangles kept: .36 looks the same as the full model at any size the site shows him."""
import gzip, json, os, time
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification as fs
from scipy.interpolate import PchipInterpolator
from numba import njit, prange
F=np.float32
DETAIL=.18
OUT_BIN=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','assets','sam3d.bin')
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def ell(x,y,z,c,r):
    X,Y,Z=(x-c[0]),(y-c[1]),(z-c[2]); k0=np.sqrt((X/r[0])**2+(Y/r[1])**2+(Z/r[2])**2)+1e-6
    k1=np.sqrt((X/r[0]**2)**2+(Y/r[1]**2)**2+(Z/r[2]**2)**2)+1e-6; return k0*(k0-1)/k1
def cap(x,y,z,a,b,ra,rb=None):
    rb=ra if rb is None else rb; a=np.array(a,float); b=np.array(b,float); d=b-a
    t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1]+(z-a[2])*d[2])/max(d@d,1e-9),0,1)
    return np.sqrt((x-a[0]-t*d[0])**2+(y-a[1]-t*d[1])**2+(z-a[2]-t*d[2])**2)-(ra+(rb-ra)*t)
def rbox(x,y,z,c,h,r):
    q=[abs(x-c[0])-h[0]+r,abs(y-c[1])-h[1]+r,abs(z-c[2])-h[2]+r]
    return np.sqrt(sum(np.maximum(v,0)**2 for v in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r
def poly(x,y,P):  # signed distance to polygon
    P=np.array(P,float); d=np.full(x.shape,1e9); s=np.ones(x.shape); n=len(P)
    for i in range(n):
        a=P[i]; b=P[i-1]; e=b-a; wx,wy=x-a[0],y-a[1]
        t=np.clip((wx*e[0]+wy*e[1])/(e@e),0,1); d=np.minimum(d,(wx-e[0]*t)**2+(wy-e[1]*t)**2)
        c1=y>=a[1]; c2=y<b[1]; c3=e[0]*wy>e[1]*wx
        s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)
def bez(p,n):
    t=np.linspace(0,1,n)[:,None]; p=np.array(p,float)
    return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
@njit(parallel=True,fastmath=True)
def strands(x,y,z,A,B,ra,rb,ids,k):  # smooth union of tapered strands
    out=np.empty(x.size,np.float32); n=len(A); m=ids.max()+1
    for i in prange(x.size):
        best=np.full(m,1e3)
        for j in range(n):
            dx,dy,dz=B[j,0]-A[j,0],B[j,1]-A[j,1],B[j,2]-A[j,2]; px,py,pz=x[i]-A[j,0],y[i]-A[j,1],z[i]-A[j,2]
            t=min(1.,max(0.,(px*dx+py*dy+pz*dz)/(dx*dx+dy*dy+dz*dz+1e-9)))
            d=np.sqrt((px-t*dx)**2+(py-t*dy)**2+(pz-t*dz)**2)-(ra[j]+(rb[j]-ra[j])*t)
            if d<best[ids[j]]: best[ids[j]]=d
        r=best[0]
        for q in range(1,m):
            h=min(1.,max(0.,.5+.5*(best[q]-r)/k)); r=best[q]*(1-h)+r*h-k*h*(1-h)
        out[i]=r
    return out
OUT={}; REG=[]
def mesh(name,f,lo,hi,step,tris,keep=None):
    if name[:3]=='sh_': tris*=.6  # his shoes are always small on the page
    t0=time.time(); ax=[np.arange(l,h+step,step,dtype=F) for l,h in zip(lo,hi)]
    g=np.meshgrid(*ax,indexing='ij'); v=f(*g).astype(F)
    V,T,_,_=marching_cubes(v,0,spacing=(step,)*3); V=V+np.array(lo); T=T[:,::-1]
    tris=int(tris*DETAIL)
    if len(T)>tris: V,T=fs.simplify(V.astype(F),T.astype(np.int32),target_reduction=1-tris/len(T),agg=7)
    u=np.full(len(V),-1); f1=T.reshape(-1); _,first=np.unique(f1,return_index=True); o=f1[np.sort(first)]; u[o]=np.arange(len(o)); V=V[o]; T=u[T]  # neighbours sit together in the file
    e=step*.6; p=V.astype(np.float64); N=np.stack([f(*(p+np.eye(3)[i]*e).T)-f(*(p-np.eye(3)[i]*e).T) for i in range(3)],1)
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); s=(fn*N[T].mean(1)).sum()
    if s<0: T=T[:,::-1]
    lo2,hi2=V.min(0),V.max(0); q=np.round((V-lo2)/(hi2-lo2+1e-9)*65535).astype('<u2'); n8=np.round(N*127).astype('i1')
    b=lambda a: a
    assert len(V)<65536
    REG.append((name,f,V.astype(np.float64),N))
    OUT[name]=dict(lo=[round(float(a),3) for a in lo2],hi=[round(float(a),3) for a in hi2],p=b(q),n=b(n8),i=b(T.astype('<u2')))
    print(f'{name:12s} v{len(V)} t{len(T)} {time.time()-t0:.1f}s  {lo2.round(1)} {hi2.round(1)}',flush=True)

# ---------- HEAD (local units, drawn at 1.3x) ----------
def skull(x,y,z):
    a=ell(x,y,z,(0,52,-1),(44.5,45,44)); j=ell(x,y,z,(0,32,2),(40,34,37)); return smin(a,j,16)
def head(x,y,z):
    ax=abs(x); d=skull(x,y,z)
    d=smin(d,ell(ax,y,z,(22,27,27),(13,11,11)),9)          # cheeks
    d=smax(d,-ell(ax,y,z,(14,43,49),(11,9,7)),7)           # eye sockets
    d=smin(d,ell(x,y,z,(0,6,23.5),(15,9,8.5)),9)               # chin
    d=smin(d,ell(x,y,z,(0,31.5,45.5),(5.6,5.2,6.4)),4)     # nose ball
    d=smin(d,cap(x,y,z,(0,46,41),(0,34,46),2.6,3.6),4)     # nose bridge
    d=smin(d,ell(ax,y,z,(4.6,29.6,43.6),(3,2.8,3.2)),2)
    ear=ell(ax,y,z,(45.5,42,-3),(5,10.5,8)); ear=smax(ear,-ell(ax,y,z,(50.5,43,-1),(3.4,6.5,4.6)),2)
    return smin(d,ear,3)
mesh('head',head,(-54,-8,-54),(54,102,58),.9,16000)
def beardline(x): return np.interp(abs(x),[0,8,16,24,30,36,41,48],[4.2,5,7,11.5,17.5,26,37,44])
def beard(x,y,z):
    m=(y-beardline(x))*.72
    m=smax(m,(np.clip((24-y)*.5,-6,14)-4-z)*.7,4)
    s=smax(skull2(x,y,z)-1.9,-(skull2(x,y,z)+3),1)
    side=smax(smax(y-56,abs(z-6)-6.0,2),34-abs(x),2)       # sideburn into the hair
    return smax(s,smin(m,side,4),2.2)
def skull2(x,y,z):                                        # face without nose, for things that lie on it
    ax=abs(x); d=skull(x,y,z); d=smin(d,ell(ax,y,z,(22,27,27),(13,11,11)),9); return smin(d,ell(x,y,z,(0,6,23.5),(15,9,8.5)),9)
mesh('beard',beard,(-52,-9,-10),(52,60,50),.7,9000)
from scipy.interpolate import CubicSpline
_m=CubicSpline(range(6),[(0,24),(7,23.6),(13,21.8),(18.5,18.5),(21.8,13),(22.8,6.5)])
PchipXY=lambda q:(_m(q)[:,0],_m(q)[:,1])
def stache(x,y,z):
    ax=abs(x); p=[(0,24),(7,23.6),(13,21.8),(18.5,18.5),(21.8,13),(22.8,6.5)]; r=[2.0,2.7,2.9,2.7,2.5,2.6]; q=np.linspace(0,5,26); p=np.stack(PchipXY(q),1); r=np.interp(q,range(6),r)
    d=np.full(x.shape,1e3)
    for i in range(25): d=np.minimum(d,cap(ax,y,0*z,(*p[i],0),(*p[i+1],0),r[i],r[i+1]))
    s=smax(skull2(x,y,z)-2.3,-(skull2(x,y,z)+3),1); return smax(smax(s,d,2),20-z,1)
mesh('stache',stache,(-28,2,18),(28,30,52),.45,6000)
# hair: skull cap with a hairline, plus combed-over locks ending in the two points
HZ=PchipInterpolator([-70,-50,-26,-13,-8,-3,3,8,14,19,26,36,50,70],[4,4,5,14,40,55,57,50,49,58,69,74,76,76])
def hairline(x,y,z):
    yl=HZ(np.clip(z,-70,70))
    return (yl-y)*.7
L=[]
def lock(p,r,tip): L.append((p,r,tip))
R=np.random.RandomState(4)
for i,z in enumerate(np.linspace(38,-34,9)):               # comb-over, front to back
    t=i/8; lift=9*np.sin(np.pi*min(1,t*1.25+.12)); zz=z*.62; q=np.sqrt(1-(min(z,0)/47)**2); Yq=lambda y:62+(y-62)*q
    lock([(-41,62+6*np.sin(np.pi*t)+8*t,zz-2),(-34,Yq(95+lift),z),(6,Yq(111+lift*.75),z*.98),(43-2*t,Yq(84+4*np.sin(3*t)),zz*.9)],10.5-1.2*t,4.5)
lock([(-37,58,20),(-34,84,37),(-6,90,46),(31,74,33)],8.5,4)  # low front sweep (the fringe)
lock([(-30,74,30),(-14,93,47),(16,97,45),(43,70,18)],8.5,3.5)
lock([(-10,104,20),(20,121,16),(40,113,10),(60,111,6)],10,.7)   # upper point
lock([(-2,98,30),(26,107,28),(44,98,16),(65,95,9)],10,.7)       # lower point
for s in (-1,1):
    lock([(s*36,86,-8),(s*48,76,-8),(s*48,62,-2),(s*44.5,45,7)],7,2.6)
    lock([(s*34,84,-22),(s*46,68,-22),(s*46,48,-20),(s*39,26,-22)],8,3.5)
    lock([(s*17,86,-32),(s*28,66,-38),(s*27,40,-37),(s*19,12,-28)],8.5,3.2)
lock([(0,88,-33),(0,68,-43),(0,40,-42),(0,8,-30)],8.5,3.2)
A=[];B=[];ra=[];rb=[];ids=[]
for n,(p,r,tp) in enumerate(L):
    P=bez(p,45); u=np.linspace(0,1,45); rr=tp+(r-tp)*np.where(u<.5,.72+.56*u,np.cos((u-.5)*np.pi)**.8)
    A+=list(P[:-1]);B+=list(P[1:]);ra+=list(rr[:-1]);rb+=list(rr[1:]);ids+=[n]*44
A,B,ra,rb,ids=np.array(A),np.array(B),np.array(ra),np.array(rb),np.array(ids)
HL=PchipInterpolator([-60,-46,-38,-29,-22,-13,-3,10,23,33,41,47,60],[48,50,58,69,73,69.5,70.5,73.5,75.5,73,65,55,50])
def hair(x,y,z):
    sh=np.broadcast(x,y,z).shape
    s=strands(np.ravel(x).astype(F),np.ravel(y).astype(F),np.ravel(z).astype(F),A,B,ra,rb,ids,2.8).reshape(sh)
    c=smax(smin(skull(x,y,z)-5,ell(x,y,z,(1,80,-3),(44,31.5,45)),10),hairline(x,y,z),4)
    d=smin(s,c,5)
    face=smax(smax(y-HL(np.clip(x,-60,60)),18-z,3),-50-y,1)  # keep the face clear
    return smax(d,-face,2.5)
mesh('hair',hair,(-60,0,-62),(72,130,62),.95,30000)

# ---------- TORSO (body units: y = 454 - svgY) ----------
def torso(x,y,z,g=0):
    t=np.clip((y-134)/125,0,1); w=50-8*t+1.5*np.sin(np.pi*t); dp=29-3.5*t+2.5*np.exp(-((y-232)/26)**2)
    n=2.35; k=((abs(x)/w)**n+(abs(z+1)/dp)**n)**(1/n); d=(k-1)*np.minimum(w,dp)*1.02
    top=271-(abs(x)/42)**2*9; d=smax(d,(y-top)*.9,15)
    return smin(d,np.sqrt((abs(x)-31.5)**2+((y-257)*.95)**2+(z+1)**2)-14,9)-g
V=[(-13.5,276),(0,216),(13.5,276)]
def front(d,z): return smax(d,-z,1)
def jacket(x,y,z):
    d=torso(x,y,z,1.2)
    d=smax(d,(131.5+(x/50)**2*4.5-y),3)
    d=smax(d,-smax(poly(x,y,V)-.5,-z,1),1.2)
    d=smax(d,-cap(x,y,z*0,(0,214,0),(0,120,0),.55)*1.0+np.where(z>0,0,99)*-1,.8) if False else d
    zf=np.where(z>0,1.,0.)
    d=d+zf*1.0*np.exp(-(x/.9)**2)*(y<214)                   # front seam
    d=d+zf*.9*np.exp(-((y-168)/.8)**2)*((abs(x)>14)&(abs(x)<36))   # pocket lines
    d=d+(1-zf)*1.1*np.exp(-(x/1.0)**2)
    vent=smax(poly(x,y,[(-1.6,120),(-.7,176),(.7,176),(1.6,120)]),z,.5); d=smax(d,-vent,1.2)
    slit=smax(poly(x,y,[(-3.2,128),(0,143),(3.2,128)]),-z,.5); return smax(d,-slit,1.5)
mesh('jacket',jacket,(-56,126,-36),(56,276,38),.9,16000)
def shirt(x,y,z): return smax(smax(torso(x,y,z,-1.2),poly(x,y,[(-20,275),(0,206),(20,275)]),1),4-z,1)
mesh('shirt',shirt,(-24,204,0),(24,276,34),.7,3000)
def shell(f,t,dn=2,k=1.2): return lambda x,y,z:(lambda d:smax(d-t,-(d+dn),k))(f(x,y,z))
def lapel(x,y,z):
    ax=abs(x); s=shell(torso,3.7,1.5)(x,y,z)
    p=poly(ax,y,[(12.5,274),(.4,214),(9.5,191),(27,236),(21,241),(28.5,247),(24,272)])
    return smax(smax(s,p,1.5),3-z,1)
mesh('lapel',lapel,(-34,186,0),(34,278,38),.6,9000)
def collar(x,y,z):
    r=np.sqrt((x/1.12)**2+(z+2)**2); d=np.sqrt((r-17)**2+((y-271-np.clip(-z,-14,20)*.12)*.62)**2)-3.6; return smax(d,z-9,3)
mesh('collar',collar,(-28,260,-28),(28,284,14),.7,3000)
def scollar(x,y,z):
    r=np.sqrt(x**2+(z+1)**2); d=np.sqrt((r-13.2)**2*1.6+((y-273)*.45)**2)-2.7
    w=smax(poly(abs(x),y,[(0,268),(3,276),(14,276),(17,266),(9,254)]),abs(z-17-(270-y)*.18)-1.3,1.2); return smin(d,w,2)
mesh('scollar',scollar,(-22,250,-20),(22,284,26),.6,4000)
def neck(x,y,z): return smax(np.sqrt(x**2+(z+1)**2)-12,abs(y-275)-18,2)
mesh('neck',neck,(-15,255,-16),(15,295,14),1,1200)
def bow(x,y,z):
    ax=abs(x); h=2.6+np.clip((ax-3)/16,0,1)**.8*8.4; t=2.4+3.4*np.maximum(np.sin(np.clip(ax/21,0,1)*np.pi),0)**.7
    zz=z-1.2*np.sin(y*.62)*np.exp(-((ax-6)/6)**2)
    d=smax(smax(abs(y)-h,abs(zz)-t,2.6),ax-20-.9*np.cos(y*.32),1.6)*.8
    return d
mesh('bow',bow,(-24,-14,-9),(24,14,9),.45,7000)
mesh('knot',lambda x,y,z:rbox(x,y,z,(0,0,1),(5,5.6,5.4),2.6)+.5*np.exp(-(x/.8)**2)*(z>0),(-7,-8,-7),(7,8,9),.4,1800)
def square(x,y,z):
    p=poly(x,y,[(20,221),(23,232),(27,226),(30.5,233.5),(35.5,222)]); return smax(shell(torso,3.6)(x,y,z),smax(p-.8,4-z,1),1.6)
mesh('square',square,(16,217,5),(40,238,36),.4,2500)
def welt(x,y,z): return smax(shell(torso,3.2)(x,y,z),cap(x,y,0*z,(18.5,221.6,0),(37.5,223.4,0),1.7)+np.where(z<0,50,0),1)
mesh('welt',welt,(14,216,5),(42,228,36),.45,1800)
def flap(x,y,z):
    ax=abs(x); return smax(smax(shell(torso,3.2)(x,y,z),poly(ax,y,[(15,169.5),(35,169.5),(35.5,161),(33,159.5),(17,159.5),(14.5,161)])-.8,1.4),-z,1)
mesh('flap',flap,(-42,154,3),(42,174,38),.55,4000)

# ---------- SHOE (toe to +x here, y up from the floor; the page turns it) ----------
S=1.12
prof=[(-15,-13),(-15,20),(-13.2,25),(-8,27),(3,27.4),(5.6,24.5),(8,16),(14,6),(22,1.5),(28.5,-3.5),(31,-9),(31,-13)]
def half(x,y): # half width along the foot, narrower up the ankle
    a=np.interp(x,[-16,-8,4,16,25,31.5],[8.6,11,11.2,13,11.5,5.5]); return a-np.clip((y+4)/40,0,1)*1.2
def upper(x,y,z):
    p=poly(x,y,prof); return smax(p,(abs(z)-half(x,y)),7)
def sole(x,y,z): o=np.sqrt(np.maximum(abs(x-8)-13.5,0)**2+z**2)-13.3+np.clip(2-(x+4)/8,0,1)*2; return smax(o,abs(y+15)-3.9,2.4)
def outs(x,y,z): o=np.sqrt(np.maximum(abs(x-8)-13.5,0)**2+z**2)-13.0+np.clip(2-(x+4)/8,0,1)*2; return smax(o,abs(y+19.7)-1.9,1.2)
def patch(P,t,k=1): return lambda x,y,z: smax(shell(upper,t,1.5,.8)(x,y,z),poly(x,y,P),k)
lo,hi=(-19,-24,-17),(35,30,17)
mesh('sh_upper',upper,lo,hi,.7,6000); mesh('sh_sole',sole,lo,hi,.7,2500); mesh('sh_out',outs,lo,hi,.6,2000)
mesh('sh_toe',patch([(17,1.5),(21,9),(36,9),(36,-16),(15,-16),(14.4,-6)],.9),lo,hi,.6,3000)
mesh('sh_heel',patch([(-20,8),(-5,8),(-.5,0),(-3,-16),(-20,-16)],.9),lo,hi,.6,3000)
mesh('sh_collar',patch([(-20,17),(7.2,22.5),(7,32),(-20,32)],1.3),lo,hi,.6,3000)
mesh('sh_strap',patch([(-1,-6),(13,8),(17.5,3.6),(3,-10.5)],1.7),lo,hi,.55,3000)
def laces(x,y,z):
    d=np.full(x.shape,1e3)
    for a,b in [((6.6,20.5),(9,18)),((9,14.4),(12.2,12.4)),((12.4,9.4),(16.6,7.6))]:
        c=((a[0]+b[0])/2-2.6,(a[1]+b[1])/2); d=np.minimum(d,cap(x,y,0*z,(c[0]-3,c[1]-1.8,0),(c[0]+4,c[1]+1.6,0),1.15))
    return smax(shell(upper,1.7,1,.8)(x,y,z),smax(d,abs(z)-8.6,1),1)
mesh('sh_lace',laces,lo,hi,.45,4000)

# ---------- HAND (wrist at 0, fingers up +y, palm to +z, thumb to +x) ----------
FG=[((-7.6,17.5,0),(-10.6,31,0),3.5),((-2.6,19.5,0),(-3.7,36,0),3.7),((2.7,19.3,0),(3.4,36,0),3.7),((7.6,17.3,0),(10,31.5,0),3.6)]
TH=((7.5,7.5,1.5),(18.6,19,4),4.2)
def hand(x,y,z):
    d=rbox(x,y,z,(0,12.5,0),(10.6,10,5.2),4.9); d=smin(d,cap(x,y,z,(0,-6,0),(0,5,0),6.3,7),5)
    f=np.full(x.shape,1e3)
    for a,b,r in FG: f=smin(f,cap(x,y,z,a,b,r,r*.93),.35)
    d=smin(d,f,2.4); d=smin(d,cap(x,y,z,TH[0],TH[1],TH[2],3.7),3.4); return smin(d,ell(x,y,z,(6,8,3.6),(5,6.5,3.6)),3)
mesh('hand',hand,(-17,-9,-8),(25,42,11),.55,9000)

# strand coordinates: every hair vertex knows how far along its lock it is and where around it
Vh=[r[2] for r in REG if r[0]=='hair'][0]; best=np.full(len(Vh),1e9); ST=np.zeros((len(Vh),3)); cum={}
for j in range(len(A)):
    d=B[j]-A[j]; Ln=np.linalg.norm(d); u=d/Ln; c0=cum.get(ids[j],0); cum[ids[j]]=c0+Ln
    w=Vh-A[j]; t=np.clip(w@u,0,Ln); r=w-t[:,None]*u; dd=np.linalg.norm(r,axis=1)-(ra[j]+(rb[j]-ra[j])*t/Ln)
    if ids[j] not in cum or c0==0: ref=np.array([0,1.,0]) if abs(u[1])<.8 else np.array([1.,0,0])
    ref=ref-(ref@u)*u; ref/=np.linalg.norm(ref); bi=np.cross(u,ref); ang=np.arctan2(r@bi,r@ref)
    m=dd<best; best[m]=dd[m]; ST[m]=np.stack([c0+t,np.cos(ang)*9+ids[j]*31,np.sin(ang)*9],1)[m]
OUT['hair']['s']=np.round(ST*32).astype('<i2')
# baked soft contact shading: how close is the rest of Sam along each normal
HEADP={'head','beard','stache','hair'}; TORP={'jacket','shirt','lapel','collar','scollar','neck','square','welt','flap'}
SHOE={n for n,*_ in REG if n.startswith('sh_')}
fn={n:f for n,f,*_ in REG}
def un(ns): return lambda x,y,z: np.minimum.reduce([fn[n](x,y,z) for n in ns])
uh,ut,us=un(HEADP),un(TORP),un(SHOE)
bodyplus=lambda x,y,z: np.minimum(ut(x,y,z),head(x/1.3,(y-288)/1.3,z/1.3)*1.3)
for n,f,Vx,N in REG:
    g,k=(uh,1) if n in HEADP else (bodyplus,1.3) if n in TORP else (us,.8) if n in SHOE else (f,.6)
    o=0
    for h,w in ((1.5,.30),(4,.28),(9,.24),(18,.18)):
        h*=k; p=Vx+N*h; o=o+w*np.clip((h-g(p[:,0],p[:,1],p[:,2]))/h,0,1)
    OUT[n]['a']=np.round((1-np.clip(o,0,1))*255).astype('u1')
# front depth of the face, for the mouth, brows and eyes
gx=np.arange(-40,41,2.); gy=np.arange(-4,81,2.); fz=[]
for yy in gy:
    row=[]
    for xx in gx:
        zz=np.linspace(60,0,241); v=skull2(np.full(241,xx),np.full(241,yy),zz); i=np.argmax(v<0); row.append(round(float(zz[i]) if v[i]<0 else 0,2))
    fz.append(row)
sz=[ (lambda zz,v: float(zz[np.argmax(v<0)]))(np.linspace(50,0,501),torso(np.zeros(501),np.full(501,yy),np.linspace(50,0,501),1.2)) for yy in (178,154,264)]
OUT['_face']=dict(x0=-40,y0=-4,s=2,z=fz); OUT['_btn']=[round(v,2) for v in sz]; OUT['_fingers']=dict(f=FG,t=TH)
# pack: a JSON header, then the arrays, each written as differences from the vertex before (it compresses better), then gzip
head={}; body=b''
def put(a,wrap):
    global body
    a=np.asarray(a); w=a.reshape(len(a),-1).astype(np.int64); d=np.diff(w,axis=0,prepend=np.zeros((1,w.shape[1]),np.int64)); r=d.astype(wrap).T.tobytes()
    if wrap in ('<u2','<i2'): z=np.frombuffer(r,'u1').reshape(-1,2).T.tobytes()
    else: z=r
    o=len(body); body+=z; return [o,len(a),w.shape[1]]
for k,v in OUT.items():
    if k[0]=='_': head[k]=v; continue
    h={'lo':v['lo'],'hi':v['hi'],'p':put(v['p'],'<u2'),'n':put(v['n'],'i1'),'a':put(v['a'],'u1'),'i':put(v['i'].reshape(-1),'<u2')}
    if 's' in v: h['s']=put(v['s'],'<i2')
    head[k]=h
hj=json.dumps(head,separators=(',',':')).encode(); raw=len(hj).to_bytes(4,'little')+hj+body
z=gzip.compress(raw,9,mtime=0); open(OUT_BIN,'wb').write(z); print('assets/sam3d.bin',len(z)//1024,'KB')
