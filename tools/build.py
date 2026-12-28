#!/usr/bin/env python3
"""OneFrame carousel builder.  usage: build.py SPEC.json OUTDIR
Spec: {"slides":[{...}, ...]}  Image paths are relative to the spec file.
Slide types (all optional keys in brackets):
  cover    title, image [crop, invert]          big title on top, picture below
  hook     title, image [crop, body]            close-up first, title below
  detail   image, title, body [number, crop]    close-up + headline + text
  text     title, body [invert]                 text-only magazine page
  full     image [caption]                      whole artwork, uncropped, on black
  bleed    image [title, crop]                  picture fills the slide, short label below
  closing  image, title, credit:[lines] [crop]  whole picture + question + credit
crop = [x0,y0,x1,y1] in fractions of the picture. invert = true: black on white.
Exits with an error if text does not fit or a picture is too small."""
import sys,json,base64,io,html,pathlib
from PIL import Image
from playwright.sync_api import sync_playwright
spec=pathlib.Path(sys.argv[1]).resolve(); out=pathlib.Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
F=pathlib.Path(__file__).resolve().parent/'fonts'
b64=lambda b:base64.b64encode(b).decode()
CSS="""<style>
@font-face{font-family:B;src:url(data:font/woff2;base64,%s);font-weight:400 900}
@font-face{font-family:I;src:url(data:font/woff2;base64,%s);font-weight:100 900}
*{box-sizing:border-box;margin:0;font-optical-sizing:none}
body{width:1080px;height:1350px;overflow:hidden;font-family:I}
.p{width:1080px;height:1350px;display:flex;flex-direction:column;background:#000;color:#fff}
.w{background:#fff;color:#000}
h1,.n,.b{font-family:B;font-variation-settings:'opsz' 28;font-weight:600}
h1{line-height:1.02;letter-spacing:-2px;text-wrap:balance}
.b{font-size:36px;line-height:1}
.t{flex:1;min-height:0;overflow:hidden;padding:64px 72px;display:flex;flex-direction:column;justify-content:space-between;gap:28px}
p{font-size:36px;line-height:1.42;white-space:pre-line}
img{display:block;width:1080px;object-fit:cover}
.r{display:flex;gap:44px}.n{font-size:220px;line-height:.8;width:130px;flex-shrink:0}
.c{display:flex;flex-direction:column;gap:22px}
.cr{font-size:29px;line-height:1.45}.cr div:first-child{font-weight:600}
</style>"""%(b64((F/'bodoni.woff2').read_bytes()),b64((F/'inter.woff2').read_bytes()))
E=lambda s:html.escape(s or '',quote=False)
def img(s,w,h,contain=False):
    im=Image.open(spec.parent/s['image']).convert('RGB')
    if s.get('crop'):
        x0,y0,x1,y1=s['crop']; im=im.crop((int(x0*im.width),int(y0*im.height),int(x1*im.width),int(y1*im.height)))
    if contain: k=min(w/im.width,h/im.height); W,H=round(im.width*k),round(im.height*k)
    else:
        k=max(w/im.width,h/im.height); W,H=w,h
        cw,ch=w/k,h/k; l,t=(im.width-cw)/2,(im.height-ch)/2; im=im.crop((round(l),round(t),round(l+cw),round(t+ch)))
    if k>2.2: sys.exit(f"ERROR picture too small ({k:.1f}x enlarged): {s['image']} - capture it at a higher scale or crop less")
    im=im.resize((W,H),Image.LANCZOS); b=io.BytesIO(); im.save(b,'JPEG',quality=95,subsampling=0)
    return f'<img src="data:image/jpeg;base64,{b64(b.getvalue())}" style="width:{W}px;height:{H}px">'
def H(s,z): return f'<h1 style="font-size:{z}px">{E(s["title"])}</h1>'
BR='<div class="b">OneFrame</div>'
def slide(s):
    t=s['type']; w=' w' if s.get('invert') else ''
    P=f'<p>{E(s.get("body"))}</p>' if s.get('body') else ''
    if t=='cover': return f'<div class="p{w}"><div class="t">{H(s,116)}{BR}</div>{img(s,1080,760)}</div>'
    if t=='hook': return f'<div class="p{w}">{img(s,1080,860)}<div class="t">{H(s,92)}{P}{BR}</div></div>'
    if t=='detail':
        n=f'<div class="n">{s["number"]}</div>' if s.get('number') else ''
        return f'<div class="p{w}">{img(s,1080,800)}<div class="t"><div class="r">{n}<div class="c">{H(s,68)}{P}</div></div>{BR}</div></div>'
    if t=='text': return f'<div class="p{w}"><div class="t" style="padding:96px 84px">{H(s,108)}<p style="font-size:43px">{E(s.get("body"))}</p>{BR}</div></div>'
    if t=='full':
        c=f'<p style="font-size:30px;text-align:center">{E(s.get("caption"))}</p>' if s.get('caption') else ''
        return f'<div class="p{w}" style="align-items:center;justify-content:center;gap:36px">{img(s,1080,1200,True)}{c}</div>'
    if t=='bleed':
        c=f'<div style="height:150px;display:flex;align-items:center;justify-content:space-between;padding:0 60px;gap:40px"><h1 style="font-size:46px;letter-spacing:-1px">{E(s.get("title"))}</h1>{BR}</div>'
        return f'<div class="p{w}">{img(s,1080,1200)}{c}</div>'
    if t=='closing':
        cr=''.join(f'<div>{E(l)}</div>' for l in s['credit'])
        return f'<div class="p w">{img(s,1080,720)}<div class="t">{H(s,104)}<div class="cr">{cr}</div></div></div>'
    sys.exit('ERROR unknown slide type '+t)
S=json.loads(spec.read_text())['slides']
if not 3<=len(S)<=10: sys.exit('ERROR use 3 to 10 slides')
ims=[]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1350})
    for i,s in enumerate(S,1):
        pg.set_content(CSS+slide(s)); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
        if pg.evaluate("[...document.querySelectorAll('.t,h1')].some(e=>e.scrollHeight>e.clientHeight+(e.tagName=='H1'?30:2)||e.scrollWidth>e.clientWidth+2)"): sys.exit(f'ERROR text does not fit on slide {i}: shorten it')
        im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB'); im.save(out/f'{i}.jpg',quality=94,subsampling=0); ims.append(im.resize((432,540)))
    b.close()
sh=Image.new('RGB',(442*len(ims),540),'#888')
for i,im in enumerate(ims): sh.paste(im,(442*i,0))
sh.save('/tmp/oneframe_sheet.png'); print('OK',len(ims),'slides. Look at /tmp/oneframe_sheet.png before posting')
