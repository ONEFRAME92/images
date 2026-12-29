#!/usr/bin/env python3
"""OneFrame reel builder.  usage: reel.py SPEC.json OUT.mp4
Spec: {"seed":1,"scenes":[{"image","title","a":[x0,y0,x1,y1],"b":[...],"sec":2.8,["body"]}]}
a and b = first and last crop (fractions of the picture); the camera moves from a to b.
Title sits on black on top (inside Instagram's safe area), picture 1080x1300 below. Music is generated here, so it is our own."""
import sys,json,base64,html,pathlib,subprocess,wave
import numpy as np,cv2
from playwright.sync_api import sync_playwright
sp=pathlib.Path(sys.argv[1]).resolve(); out=sys.argv[2]; J=json.loads(sp.read_text()); S=J['scenes']
F=pathlib.Path(__file__).resolve().parent/'fonts'; b64=lambda p:base64.b64encode(p.read_bytes()).decode()
FPS=30; W,H,T=1080,1920,620; PH=H-T
CSS="<style>@font-face{font-family:B;src:url(data:font/woff2;base64,%s);font-weight:400 900}@font-face{font-family:I;src:url(data:font/woff2;base64,%s);font-weight:100 900}*{box-sizing:border-box;margin:0;font-optical-sizing:none}body{width:1080px;height:620px;background:#000;color:#fff;overflow:hidden}.t{position:absolute;left:72px;right:72px;top:250px;height:340px;display:flex;flex-direction:column;justify-content:flex-end;gap:20px}h1{font:600 96px/1.04 B;font-variation-settings:'opsz' 28;letter-spacing:-2px;text-wrap:balance}p{font:400 40px/1.35 I}</style>"%(b64(F/'bodoni.woff2'),b64(F/'inter.woff2'))
heads=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':W,'height':T})
    for i,s in enumerate(S,1):
        bd=f"<p>{html.escape(s['body'],quote=False)}</p>" if s.get('body') else ''
        pg.set_content(CSS+f"<div class=t><h1>{html.escape(s['title'],quote=False)}</h1>{bd}</div>"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(200)
        if pg.evaluate("(()=>{let t=document.querySelector('.t'),h=t.children;return h[0].getBoundingClientRect().top<t.getBoundingClientRect().top-2||t.scrollWidth>t.clientWidth+2})()"): sys.exit(f'ERROR title too long in scene {i}')
        heads.append(cv2.imdecode(np.frombuffer(pg.screenshot(),np.uint8),1))
    b.close()
def rect(c,w,h):
    x0,y0,x1,y1=c[0]*w,c[1]*h,c[2]*w,c[3]*h; cx,cy=(x0+x1)/2,(y0+y1)/2
    a=W/PH; cw,ch=x1-x0,y1-y0
    if cw/ch>a: cw=ch*a
    else: ch=cw/a
    return cx,cy,cw
tot=sum(round(s['sec']*FPS) for s in S)
# music: slow chords with soft plucked notes
sr=44100; n=int(tot/FPS*sr); t=np.arange(n)/sr; mus=np.zeros(n); rng=np.random.default_rng(J.get('seed',1))
root=[57,55,60,53][J.get('seed',1)%4]; prog=[[0,7,12,15],[-4,3,8,12],[3,10,15,19],[-2,5,10,14]]; f=lambda m:440*2**((m-69)/12)
def note(st,m,amp,dec):
    i=int(st*sr)
    if i>=n: return
    u=t[:n-i]; mus[i:]+=amp*np.exp(-u*dec)*np.minimum(1,u*120)*(np.sin(2*np.pi*f(m)*u)+.35*np.sin(4*np.pi*f(m)*u)*np.exp(-u*3)+.12*np.sin(6*np.pi*f(m)*u)*np.exp(-u*6))
bar=2.4
for k in range(int(n/sr/bar)+1):
    c=prog[k%4]; note(k*bar,root+c[0]-12,.30,.9)
    for j in range(8): note(k*bar+j*bar/8,root+c[[0,1,2,3,2,1,3,2][j]]+(12 if rng.random()<.3 else 0),.13+.05*(j%4==0),2.4)
    e=np.clip((t-k*bar)/.8,0,1)*np.clip(((k+1)*bar+.6-t)/.8,0,1)
    for m in c[:3]: mus+=.035*e*np.sin(2*np.pi*f(root+m)*t+.4*np.sin(t*4))
d=int(.27*sr)
for g in (.35,.15): x=np.zeros(n); x[d:]=mus[:-d]*g; mus+=x
mus*=np.clip((n/sr-t)/.8,0,1); mus=mus/np.abs(mus).max()*.8
wv=out+'.wav'; w=wave.open(wv,'wb'); w.setparams((1,2,sr,0,'NONE','')); w.writeframes((mus*32767).astype(np.int16).tobytes()); w.close()
ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wv,'-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-profile:v','high','-c:a','aac','-b:a','192k','-ar','44100','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
prev=None; thumbs=[]
for i,s in enumerate(S):
    im=cv2.imread(str(sp.parent/s['image'])); h,w=im.shape[:2]; A,B=rect(s['a'],w,h),rect(s['b'],w,h); N=round(s['sec']*FPS)
    if W/min(A[2],B[2])>2.8: print(f'WARNING scene {i+1} enlarged {W/min(A[2],B[2]):.1f}x')
    k0=W/max(A[2],B[2]); r=1.0
    if k0<.7: r=k0*1.3; im=cv2.resize(im,None,fx=r,fy=r,interpolation=cv2.INTER_AREA)
    for q in range(N):
        e=q/(N-1); e=e*e*(3-2*e)*.6+e*.4
        cw=A[2]*(B[2]/A[2])**e; v=e if abs(A[2]-B[2])<1 else (cw-A[2])/(B[2]-A[2])
        cx,cy=(A[0]+(B[0]-A[0])*v),(A[1]+(B[1]-A[1])*v); k=W/(cw*r)
        x0=min(max(cx*r,cw*r/2),im.shape[1]-cw*r/2); hh=PH/k/2; y0=min(max(cy*r,hh),im.shape[0]-hh)
        pic=cv2.warpAffine(im,np.float32([[k,0,W/2-x0*k],[0,k,PH/2-y0*k]]),(W,PH),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        fr=np.vstack([heads[i],pic])
        if prev is not None and q<7: fr=cv2.addWeighted(prev,1-(q+1)/8,fr,(q+1)/8,0)
        if q==N//2 or q==N-1: thumbs.append(cv2.resize(fr,(270,480),interpolation=cv2.INTER_AREA))
        ff.stdin.write(cv2.cvtColor(fr,cv2.COLOR_BGR2RGB).tobytes())
    prev=fr
ff.stdin.close(); ff.wait(); pathlib.Path(wv).unlink()
cv2.imwrite('/tmp/oneframe_reel.png',np.hstack(thumbs)); print('OK',out,round(tot/FPS,1),'s')
