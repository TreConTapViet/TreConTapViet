"""Ho den Schwarzschild bang ASCII cho nmzint.  Don vi: M (chan troi = 2M, quang cau = 3M, ISCO = 6M, bong = 5.196M).

Tham khao (chi dung cong thuc, khong chep ma nguon):
  - Bruneton, "Real-time High-Quality Rendering of Non-Rotating Black Holes": T^4 ~ u^3 (1 - sqrt(3u)), u = r_s/r
  - James, von Tunzelmann, Franklin, Thorne 2015 (Interstellar / DNGR): dia vat den 4500 K, giam Doppler cho de nhin
  - NASA SVS 13326 (Schnittman): vong photon, lan sang/toi bi keo truot, ben tien lai gan sang hon
  - rantonels/starless, Corg-Labs/horizon: cach to mau dia va ket xuat ra terminal
"""
import numpy as np, cv2, os
from numba import njit
from PIL import Image, ImageDraw, ImageFont
W,H=3240,1920; CORE_Y=240; FPS=30; T=14.0; N=int(T*FPS); TAU=2*np.pi
CW,CH=int(os.environ.get("CW",12)),int(os.environ.get("CH",20)); COLS,ROWS=W//CW,H//CH
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
cv2.setNumThreads(1)
SC=62.            # px / M  -> ban kinh loi toi ~ 322 px
ELEV=8.6          # goc nhin tren mat phang dia (do)
RI,RO=6.0,22.5    # mep trong = ISCO, mep ngoai
T_DISK=5000.      # K, o vanh nong nhat
ROLL=13.0         # nghieng sang trai (do)
DOPPLER=.55       # 1 = vat ly day du (lech han mot ben), 0 = nhu phim
BM,NB,NP,PSI=70.,3000,1600,3.6*np.pi

# ---------- ky tu ----------
RAMP=" .'`,:;-~=+<>i!lI?/|()1{}[]rjftxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
def _atlas():
    f=ImageFont.truetype(FONT,int(round(CW/.602))); a=[]
    for c in RAMP:
        im=Image.new("L",(CW,CH)); ImageDraw.Draw(im).text((CW/2,CH*.76),c,font=f,fill=255,anchor="ms"); a.append(np.array(im))
    a=np.array(a); o=np.argsort(a.mean((1,2)),kind="stable"); return a[o],a[o].mean((1,2))/255
ATLAS,COV=_atlas(); COVN=COV/COV[-1]
HASH=np.random.default_rng(2).random((ROWS,COLS))

# ---------- mau vat den ----------
def _bb(K):
    t=K/100.; r=np.where(t<=66,255,329.7*np.maximum(t-60,1e-3)**-.1332); g=np.where(t<=66,99.47*np.log(t)-161.12,288.12*np.maximum(t-60,1e-3)**-.0755)
    b=np.where(t>=66,255,np.where(t<=19,0,138.52*np.log(np.maximum(t-10,1e-3))-305.04)); return np.clip(np.stack([r,g,b],1),0,255)/255
BBT=_bb(np.linspace(900,12000,1200)).astype(np.float64)

# ---------- quy dao anh sang: u'' = -u + 3u^2 ----------
@njit(cache=True)
def geodesics(NB,NP,BM,PS):
    t=np.zeros((NB,NP),np.float32); q=PS/NP/4
    for i in range(NB):
        b=BM*((i+.5)/NB)**2; u=0.; v=1/b; dead=False
        for j in range(NP):
            if dead: t[i,j]=-1; continue
            t[i,j]=u
            for _ in range(4):
                k1=-u+3*u*u; um=u+v*q/2; vm=v+k1*q/2; k2=-um+3*um*um; u+=vm*q; v+=k2*q
            if u>.5 or u<0: dead=True
    return t
def plasma(nr=640,na=2048,seed=6):
    """fBm keo dai theo quy dao (soi plasma) + khia vanh manh + nut sang."""
    r=np.random.default_rng(seed); o=np.zeros((nr,na),np.float32)
    for gr,ga,a in[(5,3,1.),(10,5,.9),(20,8,.85),(42,12,.75),(84,20,.6),(160,34,.42)]:
        g=r.normal(0,1,(gr+3,ga)).astype(np.float32); g=np.hstack([g,g,g]); g=cv2.resize(g,(na*3,nr),interpolation=cv2.INTER_CUBIC)[:,na:2*na]; o+=a*g
    for i in range(nr): o[i]=np.roll(o[i],int(i/nr*na*.55))          # xoan theo chieu quay
    ring=cv2.resize(r.normal(0,1,(150,1)).astype(np.float32),(1,nr),interpolation=cv2.INTER_CUBIC); o+=1.75*ring
    lo,hi=np.quantile(o,[.02,.985]); return np.clip((o-lo)/(hi-lo),0,1.15)
SPOT=np.array([[6*(2*T/TAU/k)**(2/3),k,ph,a,w] for k,ph,a,w in[(4,.3,1.5,.55),(3,2.6,1.3,.7),(3,5.3,.9,.6),(2,1.2,1.25,.95),(2,4.4,.9,.8),(1,3.3,1.2,1.5)]])
@njit(cache=True,fastmath=True)
def disk(tab,nz,bbt,sw,sh,sx,sy,se,ce,t,P,T0,dop,BM,PS,RI,RO,cr,sr,spot,TT):
    out=np.zeros((sh,sw,3),np.float32); nr,na=nz.shape; NB,NP=tab.shape
    f1=(t/P)%1; f2=(f1+.5)%1; w1=1-abs(2*f1-1); w2=1-w1; nrm=1/np.sqrt(w1*w1+w2*w2); pk=(.0021)
    for y in range(sh):
        Y0=-(y+.5-sh/2)/sy
        for x in range(sw):
            X0=(x+.5-sw/2)/sx; X=X0*cr+Y0*sr; Y=-X0*sr+Y0*cr; b=np.sqrt(X*X+Y*Y)+1e-6
            if b>=BM*.98: continue
            ca,sa=X/b,Y/b; psi=np.arctan2(se,-sa*ce); fi=np.sqrt(b/BM)*NB-.5; i=min(max(int(fi),0),NB-2); wi=fi-i; tr=1.
            for k in range(3):
                ps=psi+k*np.pi; fj=ps/PS*NP; j=int(fj)
                if j>=NP-1: break
                wj=fj-j; a,bb,c,d=tab[i,j],tab[i,j+1],tab[i+1,j],tab[i+1,j+1]
                if a<0 or bb<0 or c<0 or d<0: break
                u=(a*(1-wj)+bb*wj)*(1-wi)+(c*(1-wj)+d*wj)*wi
                if u<=1/RO or u>=1/RI: continue
                r=1/u; dx=r*np.sin(ps)*ca; df=r*(np.cos(ps)*ce-np.sin(ps)*sa*se); phi=np.arctan2(df,dx)
                om=2.0*(6/r)**1.5; q=np.log(r/RI)/np.log(RO/RI); rf=q*(nr-1); i0=min(int(rf),nr-2); wr=rf-i0; n=0.
                for m in range(2):
                    fr=f1 if m==0 else f2; w=w1 if m==0 else w2
                    p=((phi+om*(fr-.5)*P+1.9*m)/6.283185307)%1*na; p0=int(p)%na; p1=(p0+1)%na; g=p-int(p)
                    n+=w*((nz[i0,p0]*(1-g)+nz[i0,p1]*g)*(1-wr)+(nz[i0+1,p0]*(1-g)+nz[i0+1,p1]*g)*wr)
                n=.5+(n-.5)*nrm; n=max(0.,n); hs=0.
                for m in range(spot.shape[0]):
                    dr=(r-spot[m,0])/spot[m,4]
                    if dr*dr>9: continue
                    dp=(phi+6.283185307*spot[m,1]*t/TT-spot[m,2]+.045*(r-spot[m,0]))%6.283185307
                    if dp>5.2: dp=(dp-6.283185307)/.10
                    else: dp=dp/.62                                                   # duoi sao choi keo ve phia sau
                    hs+=spot[m,3]*np.exp(-dr*dr-abs(dp)**1.25)
                us=2/r; f=us**3*(1-np.sqrt(3*us))/pk; f=max(f,0.)                 # T^4 chuan hoa
                gd=np.sqrt(1-3/r)/(1+r**-1.5*X*ce); gd=gd**dop                      # Doppler + dich do hap dan (cong thuc chinh xac)
                Tk=T0*f**.40*gd*(.86+.20*n+.16*hs); edge=1-q**5
                I=f**.86*gd**4*(.045+2.1*n**2.7+1.7*hs)*edge*(3.1 if k==0 else 3.4 if k==1 else 13.)
                ti=(Tk-900)/11100*1199; ti=0. if ti<0 else 1198. if ti>1198 else ti; i1=int(ti)
                al=min(.96,(.35+.9*n+hs)*min(1.,(r-RI)*1.6))*(1-q**8)
                for c3 in range(3): out[y,x,c3]+=tr*I*bbt[i1,c3]
                tr*=1-al
    return out
ART=['                                               ##                       ##     ',
     '                                                                        ##     ',
     '##########.   #############.   ##########   #####      ##########.   ##########', "##      `##   ##    ##    ##         .##'      ##      ##      `##      ##     ", "##       ##   ##    ##    ##       .##'        ##      ##       ##      ##     ", "##       ##   ##    ##    ##     .##'          ##      ##       ##      ##     ", "##       ##   ##    ##    ##   .##'            ##      ##       ##      ##     ", '##       ##   ##    ##    ##   ##########   ########   ##       ##      `##### ']
def ss(x,a,b): x=np.clip((x-a)/(b-a),0,1); return x*x*x*(x*(6*x-15)+10)

class BlackHole:
    TW=476; TY=-124        # be ngang chu (px) va do lech len tren tam
    def __init__(s):
        s.tab=geodesics(NB,NP,BM,PSI); s.nz=plasma(); s._word()
        r=np.random.default_rng(4); s.st=[(r.uniform(-25,25),r.uniform(-15,15),r.random(),int(r.integers(1,4))) for _ in range(340)]
        y,x=np.mgrid[-520:520,-620:620].astype(np.float32); s.tr=np.hypot(x,y); s.ta=np.arctan2(y,x)
    # --- dao dien: 0-5 xoay | 5-9.8 zoom vao chu | 9.4-12 chu cuon vao tam | 12-14 mo lai ---
    def cam(s,t):
        if t<10.6: return np.exp(.010*t+3.22*np.clip((t-4.6)/5.2,0,1)**2.7),1-float(ss(t,9.5,10.2))
        q=np.clip((t-11.75)/2.25,0,1); return np.exp(-.010*(T-t)-.13*(1-q)**3),float(ss(q,0,.95))
    def roll(s,t): return np.radians(ROLL+1.8*np.sin(TAU*t/T+.6))
    # --- chu nmzint = tranh ASCII ve tay 79x8 ky tu; '#' la than chu, con lai la ky tu bo goc ---
    def _word(s):
        s.gc,s.gr=79,8; cw,chh=20,34; f=ImageFont.truetype(FONT,34); g=[]
        for i in range(95):
            im=Image.new("L",(cw,chh)); ImageDraw.Draw(im).text((cw/2,27),chr(32+i),font=f,fill=255,anchor="ms"); g.append(np.array(im))
        s.gl=np.array(g); a=np.array([[ord(c) for c in l.ljust(79)] for l in ART]).ravel()
        s.full=a==ord("#"); s.wi=a-32; r=np.random.default_rng(5); s.h1,s.h2=r.random(len(a)),r.random(len(a))
    def word(s,t,rev):
        D=np.array([ord(c)-32 for c in "NMZ#W@8"]); j=(np.floor(s.h1*7)+np.floor(t*3+s.h2)).astype(int)%7     # than chu doi ky tu lien tuc, khep vong sau T
        ix=np.where(s.full,D[j],s.wi); on=(s.wi>0)&(s.h1<rev); a=s.gl[ix]*on[:,None,None]
        a=np.maximum(a,(s.full&on).astype(np.uint8)[:,None,None]*np.uint8(118))
        a=a.reshape(s.gr,s.gc,34,20).transpose(0,2,1,3).reshape(s.gr*34,s.gc*20); o=np.zeros((800,1760),np.uint8); y,x=(800-a.shape[0])//2,(1760-a.shape[1])//2; o[y:y+a.shape[0],x:x+a.shape[1]]=a; return o
    def text(s,out,t):
        if t<11.9:
            z=1+1.02*float(ss(t,5.2,9.7)); up=s.TY*(1-float(ss(t,5.2,9.6))); p=np.clip((t-9.35)/2.45,0,1); a=1.; rev=1.1
        else: z,up,p,a=1.,s.TY,0.,1.; rev=1.1*float(ss(t,12.3,13.8))
        if p>=1 or rev<=0: return out
        cy=H/2+up; cx=W/2; k=s.TW*z/(s.gc*20); txt=s.word(t,rev); ta=s.ta
        if k<.9: txt=cv2.GaussianBlur(txt,(0,0),max(.01,.42/k-.42)+.01)
        if p==0: mx=(np.cos(ta)*s.tr/k+880); my=(np.sin(ta)*s.tr/k+400)
        else:   # xoay + co lai: cang gan tam cang quay nhanh -> chu cuon thanh xoan oc roi bien mat
            sh=(1-p**1.55)**1.25+1e-4; rs=s.tr/sh; th=ta+(9.5*p**1.7)*np.exp(-rs/250)+(7.0*p**2.0)
            mx=np.cos(th)*rs/k+880; my=np.sin(th)*rs/k+400; a=1-float(ss(p,.88,1))
        m=cv2.remap(txt,mx.astype(np.float32),my.astype(np.float32),cv2.INTER_LINEAR); m=cv2.convertScaleAbs(m,alpha=a*1.12)
        y0,x0=int(round(cy))-520,int(round(cx))-620; r=out[y0:y0+1040,x0:x0+1240]
        sd=255-cv2.convertScaleAbs(cv2.GaussianBlur(m,(0,0),7),alpha=.9); r[:]=cv2.multiply(r,cv2.merge([sd]*3),scale=1/255)
        gl=cv2.GaussianBlur(cv2.resize(m,(310,260),interpolation=cv2.INTER_AREA),(0,0),6); gl=cv2.convertScaleAbs(cv2.resize(gl,(1240,1040)),alpha=.22)
        m3=cv2.merge([m]*3); r[:]=cv2.add(cv2.multiply(r,255-m3,scale=1/255),m3); r[:]=cv2.add(r,cv2.merge([gl,cv2.convertScaleAbs(gl,alpha=.85),cv2.convertScaleAbs(gl,alpha=.65)])); return out
    def frame(s,t):
        z,br=s.cam(t); e=np.radians(ELEV+2.0*np.sin(TAU*t/T)); rl=s.roll(t); sw,sh=COLS*6,ROWS*8
        lin=np.zeros((sh,sw,3),np.float32) if br<=0 else disk(s.tab,s.nz,BBT,sw,sh,SC*z*sw/W,SC*z*sh/H,np.sin(e),np.cos(e),t,3.5,T_DISK,DOPPLER,BM,PSI,RI,RO,np.cos(rl),np.sin(rl),SPOT,T)
        cel=cv2.resize(lin,(COLS,ROWS),interpolation=cv2.INTER_AREA); mxx=cv2.resize(cv2.dilate(lin,np.ones((3,3),np.uint8)),(COLS,ROWS),interpolation=cv2.INTER_AREA)
        cel=(cel*.62+mxx*.38)*br; lum=cel.max(2); L=1-np.exp(-.98*lum); hue=(cel/np.maximum(lum,1e-5)[...,None])**1.45
        hot=np.clip((lum-2.0)/4.2,0,.80)[...,None]; hue=hue*(1-hot)+np.array((1.,.97,.90))*hot                 # chay sang nhe nhu may quay
        # do sang -> ky tu (dai mat do co dien), co lech nhe theo o de lo ro chat ASCII
        v=np.clip(L*1.02+(HASH-.5)*.075*(L>.03),0,1)**1.12; idx=np.clip(np.searchsorted(COVN,v),0,len(COVN)-1); idx[L<.018]=0
        col=hue*(.36+.64*L**.7)[...,None]
        for X,Y,p,f in s.st:
            lf=(t/T*f+p*3.7)%1; X=X+(lf-.5)*2.6; Y=Y+(lf-.5)*.6; d=np.hypot(X,Y); k=(d+np.sqrt(d*d+4*34))/2/max(d,.1); c,r=int((W/2+X*k*SC*z)//CW),int((H/2+Y*k*SC*z)//CH)
            if k*d>8 and 0<=c<COLS and 0<=r<ROWS and L[r,c]<.02: idx[r,c]=STAR[0 if p<.72 else 1 if p<.93 else 2]; col[r,c]=np.array((1,.95,.86) if p<.8 else (.75,.86,1))*(.30+.70*p)*np.sin(np.pi*lf)**.8*br
        mask=ATLAS[idx].transpose(0,2,1,3).reshape(H,W)
        cu=cv2.resize(np.clip(col*255,0,255).astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST); out=cv2.multiply(cu,cv2.merge([mask]*3),scale=1/255)
        em=np.clip(hue*L[...,None]*255,0,255).astype(np.uint8)
        g1=cv2.GaussianBlur(em,(0,0),1.1); g2=cv2.GaussianBlur(em,(0,0),7); g=cv2.addWeighted(g1,.13,g2,.15,0); g=cv2.add(g,np.clip(hue*(np.clip(L-.62,0,1)**1.5*1.15*255)[...,None],0,255).astype(np.uint8))
        out=cv2.add(out,cv2.resize(g,(W,H),interpolation=cv2.INTER_LINEAR)); out=cv2.add(out,BG); return s.text(out,t)
BG=np.zeros((H,W,3),np.uint8); BG[:]=(4,3,4)
_o=sorted(RAMP,key=lambda c:0); STAR=[]
def _ix(c):
    f=ImageFont.truetype(FONT,int(round(CW/.602))); im=Image.new("L",(CW,CH)); ImageDraw.Draw(im).text((CW/2,CH*.76),c,font=f,fill=255,anchor="ms"); a=np.array(im); return int(np.argmin(np.abs(ATLAS.astype(int)-a).sum((1,2))))
STAR=[_ix("."),_ix("+"),_ix("*")]
