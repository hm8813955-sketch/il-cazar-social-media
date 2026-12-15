import sys, json, subprocess, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
W,H,FPS=1080,1920,30
F='/tmp/fonts/'
def tj(sz,w='Bold'): return ImageFont.truetype(F+f'Tajawal-{w}.ttf',sz,layout_engine=ImageFont.Layout.RAQM)
pf=ImageFont.truetype(F+'PlayfairDisplay.ttf',118)
try: pf.set_variation_by_axes([500])
except Exception: pass
GREEN=(38,51,31); CREAM=(243,240,230); LIME=(214,230,178); GOLD=(201,178,122)
SRC='/tmp/reels/src/'
BAND_Y,BAND_H=400,700
def prep(name):
    im=Image.open(SRC+name).convert('RGB')
    s=BAND_H*1.0/im.height
    if im.width*s<W*1.35: s=W*1.35/im.width
    im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
    im=im.filter(ImageFilter.UnsharpMask(2,60,2))
    return ImageEnhance.Contrast(im).enhance(1.04)
cache={}
def band(name,t):  # t in 0..1 pan
    if name not in cache: cache[name]=prep(name)
    im=cache[name]; mx=im.width-W; my=im.height-BAND_H
    x=int(mx*t); y=int(my*0.5)
    return im.crop((x,y,x+W,y+BAND_H))
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def text(d,y,s,font,fill,alpha=1.0,dy=0):
    c=tuple(int(GREEN[i]+(fill[i]-GREEN[i])*alpha) for i in range(3))
    d.text((W//2,y+dy),s,font=font,fill=c,anchor='ma',direction='rtl' if any('؀'<=ch<='ۿ' for ch in s) else None)
def base():
    im=Image.new('RGB',(W,H),GREEN); d=ImageDraw.Draw(im)
    d.text((W//2,95),'I L   C A Z A R   D E V E L O P M E N T S',font=tj(30,'Medium'),fill=GOLD,anchor='ma')
    d.text((W//2,140),'Park Sight',font=pf,fill=CREAM,anchor='ma')
    text(d,300,'بارك سايت  |  المرحلة الثانية  |  العاصمة الإدارية',tj(40,'Medium'),LIME)
    d.text((W//2,1855),'* الصور تصميمات معمارية (Renders)',font=tj(30,'Medium'),fill=(150,165,140),anchor='ma',direction='rtl')
    return im
BASE=None
def frame(spec,f):
    global BASE
    if BASE is None: BASE=base()
    T=f/FPS; im=BASE.copy(); d=ImageDraw.Draw(im)
    imgs=spec['imgs']; dur=spec['dur']; seg=dur/len(imgs)
    k=min(int(T//seg),len(imgs)-1); lt=(T-k*seg)/seg
    b=band(imgs[k],lt*0.9+0.05)
    if k>0 and T-k*seg<0.5:
        a=(T-k*seg)/0.5; prev=band(imgs[k-1],0.95); b=Image.blend(prev,b,a)
    im.paste(b,(0,BAND_Y))
    d.rectangle((0,BAND_Y+BAND_H,W,BAND_Y+BAND_H+6),fill=GOLD)
    for sc in spec['scenes']:
        s0,s1=sc['t']
        if not (s0<=T<s1): continue
        y=1170
        for i,(s,sz,col) in enumerate(sc['lines']):
            st=s0+sc.get('stagger',0.35)*i
            a=ease((T-st)/0.45); 
            if T>s1-0.3: a*=max(0,(s1-T)/0.3)
            if a>0:
                fill={'c':CREAM,'l':LIME,'g':GOLD}[col]
                text(d,y,s,tj(sz,'ExtraBold' if sz>=60 else 'Bold'),fill,a,int((1-a)*30))
            y+=int(sz*1.45)
    return im
def render(spec,out):
    n=int(spec['dur']*FPS)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
       '-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-shortest','-c:v','libx264','-preset','medium','-crf','20','-pix_fmt','yuv420p',
       '-profile:v','high','-c:a','aac','-b:a','64k','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for f in range(n): p.stdin.write(frame(spec,f).tobytes())
    p.stdin.close(); p.wait()
if __name__=='__main__':
    specs=json.load(open(sys.argv[1])); only=sys.argv[3:] 
    for sp in specs:
        if only and sp['id'] not in only: continue
        render(sp,f"{sys.argv[2]}/{sp['id']}.mp4"); print('done',sp['id'],flush=True)
