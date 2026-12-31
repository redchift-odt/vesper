# colosse_parcours.py : the two-day round of the Berce-Colline (friches/plus/colosse/parcours.json)
#
#   1. godot --headless --path outputs/VesperGodot -s res://friches/plus/colosse/releve.gd -- <data>
#      reads the real valley: heights, tall trees, footprints of every place, house and pier, poles, cars
#   2. python colosse_parcours.py route <data> <ctrl.json> [seconds] [seed]
#      moves the control points below a little: clear of trees, walls, places, tight bends and steep banks
#   3. python colosse_parcours.py pas <data> <ctrl.json, or - for the points below> <parcours.json> <phases, e.g. 0.99,0.01>
#      lays one spot for each step of each foot, the height of the body, the stops and their hours
#   4. colosse_check.gd -- boucle
# To be done again whenever something is built on its way. Needs numpy, scipy, Pillow.
import json, sys, time, zlib, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
G=Path(__file__).resolve().parents[2]/"VesperGodot/friches"; D=Path(sys.argv[2])
W=2049; HALF=1024; WATER=-1.6
H=np.frombuffer(zlib.decompress((G/"atlas/height.bin").read_bytes()),"<f4").reshape(W,W).copy()
raw=(G/"models/plants/carve.bin").read_bytes(); d=zlib.decompress(raw[4:]); n=int.from_bytes(d[:4],"little")
runs=np.frombuffer(d,"<i4",n*2,4).reshape(-1,2); cm=np.frombuffer(d,"<i2",-1,4+n*8); o=0; F=H.reshape(-1)
for a,c in runs: F[a:a+c]+=cm[o:o+c]*0.01; o+=c
KINDS=["beech","plane","ash","fig","giant","birch","pine","weeper","thorn","apple","laurel","willow","elder","rock0","rock1","rock2","rock3","rock4","rock5","stone0","stone1","stone2","stone3","stone4","stone5","stone6","log0","pole0","stump0","stub0","gorse"]
raw=(G/"models/plants/woods.bin").read_bytes(); d=zlib.decompress(raw[4:]); WOODS=np.frombuffer(d,np.uint8,-1,4+1025*4).reshape(-1,8)
xy=np.frombuffer(WOODS[:,:4].tobytes(),"<u2").reshape(-1,2)/32.0-HALF
plan=json.loads((G/"atlas/plan.json").read_text(encoding="utf-8"))
ways=json.loads((G/"models/plants/ways.json").read_text())
def height(x,z):
    x=np.clip(np.asarray(x,float)+HALF,0,W-1.001); z=np.clip(np.asarray(z,float)+HALF,0,W-1.001)
    i=x.astype(int); j=z.astype(int); tx=x-i; tz=z-j
    return (H[j,i]*(1-tx)+H[j,i+1]*tx)*(1-tz)+(H[j+1,i]*(1-tx)+H[j+1,i+1]*tx)*tz
def picture(scale=0.7):
    n=int(2048*scale); q=np.linspace(0,W-1,n).astype(int); h=H[np.ix_(q,q)]
    gx=np.gradient(h,axis=1); gz=np.gradient(h,axis=0); sh=np.clip(0.75-gx*0.25-gz*0.25,0.3,1.2)
    c=np.stack([0.62+0*h,0.70+0*h,0.48+0*h],-1)*sh[...,None]
    w=h<WATER; dep=np.clip((WATER-h)/14,0,1)[...,None]; blue=np.array([0.45,0.68,0.78])*(1-dep)+np.array([0.10,0.22,0.42])*dep
    c=np.where(w[...,None],blue,c); im=Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)); dr=ImageDraw.Draw(im)
    P=lambda x,z:((x+HALF)*scale,(z+HALF)*scale)
    for (x,z),k,sz in zip(xy,WOODS[:,4],WOODS[:,5]):
        if k<10: a,b=P(x,z); r=1.6; dr.ellipse([a-r,b-r,a+r,b+r],fill=(30,90,30))
        elif 13<=k<=18: a,b=P(x,z); dr.point([a,b],fill=(90,80,70))
    for l in plan["roads"]: dr.line([P(*p) for p in l],fill=(150,70,30),width=3)
    for l in plan["trails"]: dr.line([P(*p) for p in l],fill=(190,140,80),width=1)
    for p in plan["places"]:
        a,b=P(*p["at"]); r=p["radius"]*scale; dr.ellipse([a-r,b-r,a+r,b+r],outline=(220,30,30),width=2); dr.text((a-20,b-5),p["key"],fill=(120,0,0))
    for g in range(-1000,1001,100):
        a,_=P(g,0); dr.line([a,0,a,n],fill=(0,0,0) if g%500==0 else (110,120,110),width=1); dr.line([0,a,n,a],fill=(0,0,0) if g%500==0 else (110,120,110),width=1)
        if g%200==0: dr.text((a+2,2),str(g),fill=(0,0,0)); dr.text((2,a+2),str(g),fill=(0,0,0))
    return im,dr,P

# ------------------------------------------------ hours of the valley (light.gd): seconds since midnight
def hours():
    h=np.linspace(0,24,24001); al=(h-5.4)/(20.2-5.4)
    up=np.maximum(np.where((al>-.15)&(al<1.15),np.sin(np.pi*al)*58,-58*.45),-26)
    t=np.clip((up+11)/9,0,1); n=1-t*t*(3-2*t); rate=24/2160*(.85+(1.9-.85)*n)
    return h,np.concatenate([[0],np.cumsum((1/rate[1:]+1/rate[:-1])/2*np.diff(h))])
HOURS,TIMES=hours()

# ------------------------------------------------ the way: two loops that share the evening meadow and the crossroads
EAST=[(-183.13,623.07),(-162.21,699.84),(-118.37,734.77),(-59.86,740.74),(34.72,726.54),(77.51,717.64),(130.98,699.51),(269.43,692.10),(351.99,708.14),(444.50,716.75),(504.03,716.42),(561.22,698.44),(698.07,709.23),(824.44,722.05),(877.51,657.60),(844.02,543.20),(806.17,450.10),(780.70,410.13),(727.24,297.31),(626.62,240.80),(551.31,257.75),(468.33,260.09),(385.48,259.65),(329.17,260.57),(225.99,256.77),(152.00,243.20),(56.93,282.07),(-8.68,289.93),(-107.21,290.45),(-158.87,356.61),(-147.17,434.36),(-150.80,493.47),(-160.88,566.71)]
WEST=[(-183.13,623.07),(-209.37,656.44),(-259.55,687.02),(-290.18,722.23),(-337.32,816.13),(-352.72,848.87),(-406.88,886.85),(-564.69,848.86),(-638.97,820.90),(-698.94,808.46),(-876.05,739.48),(-934.00,623.60),(-914.13,548.94),(-874.59,428.21),(-836.50,382.07),(-750.46,317.69),(-604.87,364.10),(-485.62,440.68),(-399.01,437.97),(-317.94,354.09),(-256.40,337.36),(-194.86,362.20),(-147.17,434.36),(-150.80,493.47),(-160.88,566.71)]
STOPS={"est": [{"quoi": "dormir", "suit": 1, "h0": 2.0, "dur": 118}, {"quoi": "boire", "at": [160, 236], "dur": 30, "part": 1}], "ouest": [{"quoi": "dormir", "suit": 1, "h0": 2.0, "dur": 118}, {"quoi": "bain", "at": [-900, 560], "dur": 60, "part": 1.2}, {"quoi": "boire", "at": [-500, 405], "dur": 40, "part": 0.6}, {"quoi": "ecouter", "at": [-330, 372], "dur": 20, "part": 0.5}]}
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
w=json.loads((D/"world.json").read_text())
HH=np.fromfile(D/"heights.f32","f4").reshape(W,W)
Hs=gaussian_filter(HH,6)
def samp(A,x,z):
    x=np.clip(np.asarray(x,float)+HALF,0,W-1.001); z=np.clip(np.asarray(z,float)+HALF,0,W-1.001)
    i=x.astype(int); j=z.astype(int); tx=x-i; tz=z-j
    return (A[j,i]*(1-tx)+A[j,i+1]*tx)*(1-tz)+(A[j+1,i]*(1-tx)+A[j+1,i+1]*tx)*tz
T=np.array([[a[1],a[2],a[3]] for a in w["trees"] if not a[0].startswith("rock") and a[3]>9]); 
rects=[]
for p in w["places"]:
    for r in p["rects"]: rects.append(r)
rects+=w["town"]; rects=np.array(rects,float)
wide=(rects[:,2]-rects[:,0]<200)&(rects[:,3]-rects[:,1]<200); rects=rects[wide]
circles=np.array([[p["at"][0],p["at"][1],p["radius"]] for p in w["places"] if p["radius"]>0],float)
roads=[]
for l in plan["roads"]:
    l=np.array(l,float)
    for a,b in zip(l[:-1],l[1:]): n=max(2,int(np.hypot(*(b-a))/3)); roads.append(a+(b-a)*np.linspace(0,1,n)[:,None])
roads=np.concatenate(roads)
def curve(ctrl,n=1400):
    p=np.vstack([ctrl,ctrl[:1]]); d=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(p,axis=0).T)**0.5)])
    u=np.linspace(0,d[-1],n*6+1); q=CubicSpline(d,p,bc_type="periodic")(u); L=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(q,axis=0).T))])
    s=np.linspace(0,L[-1],n+1)[:-1]; return np.stack([np.interp(s,L,q[:,0]),np.interp(s,L,q[:,1])],1),L[-1]
def cost(ctrl,full=False):
    q,total=curve(ctrl); ds=total/len(q); t=np.roll(q,-1,0)-np.roll(q,1,0); ang=np.unwrap(np.arctan2(t[:,0],t[:,1])); k=np.abs(np.gradient(ang))/ds; k=k[2:-2]
    c1=np.sum(np.maximum(k-1/75,0)**2)*3e5*ds/4+np.sum(np.maximum(k-1/60,0))*300
    kd=cKDTree(q); d,_=kd.query(T[:,:2],distance_upper_bound=16)
    ok=np.isfinite(d); o=np.clip((15-d[ok])/6,0,1); hi=np.clip((T[ok,2]-13)/12,0,1.6); c2=np.sum(o*hi)*6
    feet=np.sum(np.clip(1-np.abs(d[ok]-8)/4,0,1))*0.5
    h=samp(Hs,*q.T); g=np.abs(np.gradient(h,ds)); c3=np.sum(np.maximum(g-0.22,0))*ds*4+np.sum(np.maximum(-12-h,0))*ds*0.02
    dx=np.maximum(np.maximum(rects[:,0][:,None]-q[:,0],q[:,0]-rects[:,2][:,None]),0); dz=np.maximum(np.maximum(rects[:,1][:,None]-q[:,1],q[:,1]-rects[:,3][:,None]),0)
    dr=np.hypot(dx,dz).min(0); c4=np.sum(np.maximum(19-dr,0))*ds*0.4
    dc=np.hypot(q[:,0]-circles[:,0][:,None],q[:,1]-circles[:,1][:,None])-circles[:,2][:,None]; c5=np.sum(np.maximum(17-dc.min(0),0))*ds*0.3
    c=c1+c2+feet+c3+c4+c5
    return (c,(c1,c2,feet,c3,c4,c5),total,1/k.max(),g.max(),h.min(),int((ok&(d<13)&(T[:,2]>20)).sum())) if full else c

if sys.argv[1]=="route":
    c0=np.array(EAST+WEST,float); free=np.ones(len(c0),bool)
    # shared part: same control points on both loops
    nE=len(EAST); pairs=[(0,nE)]+[(nE-1-i,len(c0)-1-i) for i in range(3)]; tie={b:a for a,b in pairs}
    x=c0.copy(); best=cost(x); print("depart",cost(x,True)); rng=np.random.default_rng(int(sys.argv[5]) if len(sys.argv)>5 else 1); t0=time.time(); n=0; lim=float(sys.argv[4]) if len(sys.argv)>4 else 55; cur=best; cx=x.copy()
    while time.time()-t0<lim:
        i=rng.integers(len(c0)); 
        if i in tie: i=tie[i]
        T0=max(1-(time.time()-t0)/lim,0); y=cx.copy(); y[i]+=rng.normal(0,2+9*T0,2)
        if i==0: y[0]=np.clip(y[0],c0[0]-6,c0[0]+6)
        o=y[i]-c0[i]; l=np.hypot(*o); m=70
        if l>m: continue
        for b,a in tie.items(): y[b]=y[a]
        c=cost(y); n+=1
        if c<cur or rng.random()<np.exp(-(c-cur)/(0.02+0.5*T0*T0)): cx,cur=y,c
        if c<best: x,best=y,c
    print("arrivee",n,cost(x,True)); Path(sys.argv[3]).write_text(json.dumps({"p":x.round(2).tolist(),"split":nE,"cost":float(best)}))

# ------------------------------------------------ feet, body, hours
if sys.argv[1]=="pas":
    clock_of=lambda x: float(np.interp(x,HOURS,TIMES))
    from scipy.ndimage import gaussian_filter1d, minimum_filter1d
    A=json.loads(Path(sys.argv[3]).read_text()) if sys.argv[3]!="-" else {"p":EAST+WEST,"split":len(EAST)}; ctrl=np.array(A["p"]); split=A["split"]
    DAY=2056.0253823674525; HIPZ=17.0; SIDE=8.3; DUTY=0.80; ANKLE=3.0; HIP=27.0; LEG=24.70; REACH=LEG*1.035; GLIDE=0.27; GMAX=3.6
    q,total=curve(ctrl,20000); L=np.linspace(0,total,len(q)+1)[:-1]
    N=round(total/32.0); stride=total/N; print("tour %.0f m, %d foulees de %.2f m"%(total,N,stride))
    SHIFT=0.0
    def P(s): s=np.mod(np.asarray(s,float)+SHIFT,total); return np.stack([np.interp(s,L,q[:,0],period=total),np.interp(s,L,q[:,1],period=total)],-1)
    def T(s): a=P(np.asarray(s)+1.5)-P(np.asarray(s)-1.5); return a/np.linalg.norm(a,axis=-1,keepdims=True)
    LEGS=[("rg",-1,1,0.0),("ag",-1,-1,0.25),("rd",1,1,0.5),("ad",1,-1,0.75)]     # left side: x<0 in the body; order of the steps
    trunks=np.array(w["trunks"]); tall=np.array([[a[1],a[2],0.25+a[3]*0.03] for a in w["trees"] if not a[0].startswith("rock") and a[3]>5.0])
    rocks=np.array([[a[1],a[2],a[3]*0.4] for a in w["trees"] if a[0].startswith("rock") and a[3]>3.0])
    discs=np.array([d for d in json.loads((D/"discs.json").read_text()) if d[2]<6]); posts=np.concatenate([trunks,tall,discs]); kd=cKDTree(posts[:,:2]); kr=cKDTree(roads)
    FOOT=4.75
    def bad(p):
        # metres of trespass at each candidate (N,2)
        out=np.zeros(len(p))
        for i,c in enumerate(p):
            for j in kd.query_ball_point(c,9.0): out[i]+=max(0,FOOT+posts[j,2]*0.7-np.hypot(*(posts[j,:2]-c)))
            d=kr.query(c)[0]; out[i]+=max(0,FOOT+3.2-d)*1.0
        dx=np.maximum(np.maximum(rects[:,0][:,None]-p[:,0],p[:,0]-rects[:,2][:,None]),0); dz=np.maximum(np.maximum(rects[:,1][:,None]-p[:,1],p[:,1]-rects[:,3][:,None]),0)
        out+=np.maximum(FOOT+0.6-np.hypot(dx,dz).min(0),0)*1.5
        return out
    yy,xx=np.mgrid[-3:3.01:1,-3:3.01:1]; m=xx**2+yy**2<9.1; dkx,dky=xx[m],yy[m]
    def level(p):
        hh=np.stack([samp(HH,p[...,0]+a,p[...,1]+b) for a,b in zip(dkx,dky)],-1); return hh.mean(-1),hh.max(-1)-hh.min(-1)
    gx,gy=np.meshgrid(np.arange(-5,5.01,0.5),np.arange(-2.0,3.51,0.5)); G=np.stack([gx.ravel(),gy.ravel()],1); G=G[np.argsort(np.hypot(G[:,0],G[:,1]*1.3))]
    def lay():
        feet={}; worst=[]; sumc=0.0
        for name,sx,sz,o in LEGS:
            pts=[]; ss=(np.arange(N)+o+DUTY/2)*stride-sz*HIPZ; C,TT=P(ss),T(ss); RR=np.stack([-TT[:,1],TT[:,0]],1)
            for k in range(N):
                c,t,r=C[k],TT[k],RR[k]
                b0=bad((c+SIDE*r*sx)[None])[0]; y,ro=level((c+SIDE*r*sx)[None])
                if b0<0.02 and ro[0]<2.8: p=c+SIDE*r*sx; bi=b0; cc=0
                else:
                    cand=c+np.outer(G[:,0],t)+np.outer(SIDE+G[:,1],r*sx); b=bad(cand); y,rough=level(cand); g=np.hypot(G[:,0],G[:,1]*1.3)+np.maximum(np.abs(G[:,0])-2.0,0)*2.5+np.maximum(np.abs(G[:,1])-1.5,0)*3.0
                    cost_=b*30+g+np.maximum(rough-2.6,0)*1.0; i=cost_.argmin(); p=cand[i]; bi=b[i]; cc=cost_[i]; y=y[i:i+1]
                sumc+=cc**1.5
                if bi>0.05: worst.append((name,k,round(float(ss[k])),p.round(1).tolist(),round(float(bi),2)))
                e=2.5; sl=np.array([samp(HH,p[0]+e,p[1])-samp(HH,p[0]-e,p[1]),samp(HH,p[0],p[1]+e)-samp(HH,p[0],p[1]-e)])/(2*e); ln=np.hypot(*sl); sl=sl*min(1,0.42/max(ln,1e-6))*0.8
                pts.append([p[0],float(y[0])-0.15,p[1],float(np.arctan2(-t[0],-t[1])),sl[0],sl[1]])
            feet[name]=np.array(pts)
        return feet,worst,sumc
    tries=[]
    for ph in (PH if (PH:=[float(a) for a in sys.argv[5].split(',')]) else []):
        SHIFT=ph*stride; f_,w_,c_=lay(); tries.append((sum(x[-1] for x in w_)*40+c_,ph,f_,w_)); print("decalage %.2f : cout %.0f, %d pieds mal poses %.2f"%(ph,tries[-1][0],len(w_),sum(x[-1] for x in w_)))
    _,ph,feet,worst=min(tries,key=lambda a:a[0]); SHIFT=ph*stride
    print("pieds mal poses :",len(worst),worst[:20])
    mv=np.concatenate([feet[n][:,1] for n in feet]); print("sol le plus bas sous un pied %.1f"%mv.min())
    # body: middle of the chord between the two pairs of hips
    ds=2.0; M=int(round(total/ds)); s=np.arange(M)*total/M; F_,R_=P(s+HIPZ),P(s-HIPZ); mid=(F_+R_)/2; d=F_-R_; yaw=np.arctan2(-d[:,0],-d[:,1]); half=np.linalg.norm(d,axis=1)/2
    def planted(name,o,s):
        u=s/stride-o; k=np.floor(u).astype(int); f=u-k; return k%N,f<DUTY+0.001
    gF=np.zeros(M); gR=np.zeros(M)
    def ends(y,pit): return y+np.sin(pit)*HIPZ,y-np.sin(pit)*HIPZ
    g=gaussian_filter1d(samp(Hs,*F_.T),6,mode="wrap"),gaussian_filter1d(samp(Hs,*R_.T),6,mode="wrap")
    pit=np.arctan2(g[0]-g[1],2*HIPZ)*0.62; y=(g[0]+g[1])/2+HIP
    ub=np.full(M,1e9)
    for name,sx,sz,o in LEGS:
        k,on=planted(name,o,s); ft=feet[name][k]; fw=np.stack([-np.sin(yaw),-np.cos(yaw)],1); rt=np.stack([np.cos(yaw),-np.sin(yaw)],1)
        # reach of the hip, at both ends of the stance and with a margin for the sway
        hip=mid+fw*(-sz*HIPZ*np.cos(pit))[:,None]+rt*(sx*7.9); dx=ft[:,[0,2]]-hip; al=(dx*fw).sum(1); la=(dx*rt).sum(1); al2=al-np.clip(al*GLIDE,-GMAX,GMAX)
        dh=np.sqrt(al2**2+la**2); vmax=np.sqrt(np.maximum(REACH**2-dh**2,1.0)); lim=ft[:,1]+ANKLE+vmax-0.35-(-sz)*np.sin(pit)*HIPZ
        ub=np.where(on,np.minimum(ub,lim),ub)
        print(name,"ecart le long %.1f  de cote %.1f  distance horizontale max %.1f"%(np.abs(al[on]).max(),np.abs(la[on]).max(),dh[on].max()))
    want=np.minimum(y,ub); low=minimum_filter1d(want,9,mode="wrap"); yb=gaussian_filter1d(low,3.2,mode="wrap"); print("corps : plus bas que voulu de %.2f au pire, depasse la portee de %.2f"%((y-yb).max(),(yb-ub).max()))
    belly=yb-HIP+19.5-np.maximum(samp(HH,*mid.T),-1.6); dr_=y-yb; ii=[int(i) for i in np.argsort(-dr_)[:400:40]]; print("creux du corps :",[(round(float(s[i])),mid[i].round().tolist(),round(float(dr_[i]),1)) for i in ii])
    print("ventre au-dessus du sol ou de l'eau : min %.1f"%belly.min())
    climb=np.abs(np.gradient(yb,ds)); print("pente du corps max %.2f, tangage max %.1f deg, virage max %.2f deg/m"%(climb.max(),np.degrees(np.abs(pit).max()),np.degrees(np.abs(np.gradient(np.unwrap(yaw),ds)).max())))
    # trees brushed by the belly
    br=[(t[0],t[1],round(t[2],1)) for t in T_ALL if cKDTree(mid).query(t[:2])[0]<11 and t[2]+samp(HH,t[0],t[1])>np.interp(0,[0],[0])+yb[cKDTree(mid).query(t[:2])[1]]-6.5] if (T_ALL:=np.array([[a[1],a[2],a[3]] for a in w["trees"] if not a[0].startswith("rock") and a[3]>14])) is not None else 0
    print("cimes frolees par le ventre :",len(br),br[:8])
    # ------------------------------------------------ the two days
    iV=int(np.argmin(np.hypot(*(mid-ctrl[0]).T)[:M//4])) if np.hypot(*(mid[0]-ctrl[0]))<60 else 0
    near=lambda x,a,b:(lambda j:s[j])(np.where((s>=a)&(s<=b))[0][np.argmin(np.hypot(*(mid[(s>=a)&(s<=b)]-np.array(x)).T))])
    def window(x):   # all four feet on the ground: phase m/4 + 0.025
        m_=np.round((x/stride-0.025)*4); return (m_/4+0.025)*stride
    sV2=window(near(ctrl[split],total*0.3,total*0.7)); sV1=window(-SHIFT); print("V: ",sV1,sV2,total)
    h=clock_of; V0,V1=h(19.25),h(20.0)
    def day(sa,sb,stops,label):
        # stops: (metres after sa or place, start, seconds)
        ev=[(sa,V1)]
        for x,t0,t1 in stops: ev.append((window(x),t0,t1))
        return ev
    json_out={}
    E_=lambda x:x
    plan_=STOPS
    keys=[]     # s, arrive, leave, what
    PACE=1.5; RAMP=4.0
    def loop_(sa,sb,ta,tb,stops):
        """Walks from sa (left at ta) to sb (reached at tb) at PACE; the spare time goes to the stops, by their share."""
        pts=[]
        for a in stops:
            x=sa+PACE*(h(a["h0"])+(DAY if h(a["h0"])<ta%DAY else 0)+ (ta//DAY)*DAY-ta-RAMP) if a.get("suit") else near(a["at"],sa,sb)
            pts.append([window(x),a])
        walk=(sb-sa)/PACE+RAMP*(len(pts)+1); spare=(tb-ta)-walk; share=sum(a.get("part",0) for _,a in pts); fixed=sum(a.get("dur",0) for _,a in pts); left=spare-fixed
        pace=PACE
        if left<0: pace=(sb-sa)/((tb-ta)-fixed-RAMP*(len(pts)+1)); left=0
        print("boucle %.0f m, temps libre %.0f s, reste %.0f s a repartir, allure %.3f m/s"%(sb-sa,spare,left,pace))
        t=ta; s0=sa
        for x,a in pts:
            t+=(x-s0)/pace+RAMP; d=a.get("dur",0)+left*a.get("part",0)/max(share,1e-9); keys.append([x,t,t+d,a["quoi"]]); t+=d; s0=x
    keys.append([sV1,V0,V1,"vepres"]); loop_(sV1,sV2,V1,DAY+V0,plan_["est"]); keys.append([sV2,DAY+V0,DAY+V1,"vepres"]); loop_(sV2,sV1+total,DAY+V1,2*DAY+V0,plan_["ouest"]); keys.append([sV1+total,2*DAY+V0,2*DAY+V1,"vepres"])
    hour=lambda t: float(np.interp(t%DAY,TIMES,HOURS))
    for k in keys: print("%-9s de %5.2f h a %5.2f h  (%.0f s)  en %s"%(k[3],hour(k[1]),hour(k[2]),k[2]-k[1],P(k[0]).round()))
    keys.sort(key=lambda a:a[1]); ok=True
    for a,b in zip(keys[:-1],keys[1:]):
        dt=b[1]-a[2]; dd=b[0]-a[0]; print("%-9s s=%6.1f  part %7.1f -> %-9s s=%6.1f arrive %7.1f : %.0f m en %.0f s, %.2f m/s"%(a[3],a[0],a[2],b[3],b[0],b[1],dd,dt,dd/max(dt-4.0,1)))
    out={"total":round(total,4),"n":N,"stride":round(stride,5),"duty":DUTY,"day":DAY,"ds":round(total/M,6),
     "x":mid[:,0].round(3).tolist(),"z":mid[:,1].round(3).tolist(),"y":yb.round(3).tolist(),"yaw":np.unwrap(yaw).round(5).tolist(),"pitch":pit.round(5).tolist(),
     "feet":{n:feet[n].round(3).ravel().tolist() for n in feet},"offsets":{n:o for n,_,_,o in LEGS},"stops":[[round(float(k[0]),3),round(float(k[1]),3),round(float(k[2]),3),k[3]] for k in keys]}
    open(sys.argv[4],"w").write(json.dumps(out,separators=(",",":"))); print("ecrit",sys.argv[4],len(json.dumps(out))//1024,"Ko")
    im,dr,PP=picture(1.5); col={"rg":(255,120,0),"ag":(255,220,0),"rd":(0,200,255),"ad":(255,0,255)}
    dr.line([PP(*a) for a in mid],fill=(255,255,255),width=2)
    for r in rects: a,b=PP(r[0],r[1]),PP(r[2],r[3]); dr.rectangle([*a,*b],outline=(200,0,0))
    for n in feet:
        for p in feet[n]: a,b=PP(p[0],p[2]); R=FOOT*1.5; dr.ellipse([a-R,b-R,a+R,b+R],outline=col[n],width=2)
    for k in keys[:-1]: a,b=PP(*P(k[0])); dr.ellipse([a-12,b-12,a+12,b+12],outline=(255,255,255),width=3); dr.text((a+14,b-6),k[3],fill=(255,255,255))
    im.crop((0,1700,3072,3000)).save(D/"feet.png")
