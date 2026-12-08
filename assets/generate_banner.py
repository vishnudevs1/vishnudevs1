import random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
random.seed(7)
W,H=1200,380
def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def grad(stops,t):
    t=max(0,min(1,t))
    for i in range(len(stops)-1):
        (p0,c0),(p1,c1)=stops[i],stops[i+1]
        if p0<=t<=p1: return lerp(c0,c1,(t-p0)/(p1-p0))
    return stops[-1][1]
hexc=lambda c:'#%02x%02x%02x'%c
def jitter(c,j=22): return tuple(max(0,min(255,v+random.randint(-j,j))) for v in c)

# text mask
mask=Image.new('L',(W,H),0); d=ImageDraw.Draw(mask)
f=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf',112)
txt='VISHNU KUMAR'
bb=d.textbbox((0,0),txt,font=f); tw=bb[2]-bb[0]
tx=(W-tw)//2-bb[0]; ty=100-bb[1]
d.text((tx,ty),txt,font=f,fill=255)
glow=mask.filter(ImageFilter.GaussianBlur(18))
mp=mask.load(); gp=glow.load()

sky=[(0,(8,10,32)),(0.55,(30,20,70)),(1,(70,30,90))]
textpal=[(0,(255,183,77)),(0.35,(255,110,120)),(0.7,(196,90,255)),(1,(90,170,255))]
hillpal=[(0,(20,60,90)),(1,(10,30,50))]
dots=[]
# sky dots
for _ in range(1500):
    x,y=random.uniform(0,W),random.uniform(0,H)
    if mp[int(x),int(y)]>100: continue
    g=gp[int(x),int(y)]/255
    c=grad(sky,y/H)
    if g>0.05: c=lerp(c,grad(textpal,x/W),min(1,g*1.6)*0.55)
    r=random.uniform(2.0,4.2)
    dots.append((x,y,r,jitter(c,14),random.uniform(0.55,0.95),'b'))
# stars
for _ in range(70):
    x,y=random.uniform(0,W),random.uniform(0,H*0.22)
    dots.append((x,y,random.uniform(0.9,1.8),(235,235,255),1,'s'))
# moon (pointillist)
mx,my,mr=1110,52,26
for _ in range(260):
    a=random.uniform(0,2*math.pi); rr=mr*math.sqrt(random.random())
    c=lerp((255,236,180),(255,190,120),rr/mr)
    dots.append((mx+rr*math.cos(a),my+rr*math.sin(a),random.uniform(1.5,3),jitter(c,12),0.95,'m'))
# hills
def hill(x,base,amp,ph,fr): return base+amp*math.sin(x/fr+ph)+amp*0.4*math.sin(x/(fr*0.37)+ph*2)
for layer,(base,amp,ph,fr,c0) in enumerate([(300,18,0.5,140,(40,90,120)),(330,14,2.1,95,(28,55,95))]):
    for _ in range(700):
        x=random.uniform(0,W); top=hill(x,base,amp,ph,fr)
        y=random.uniform(top,H)
        c=lerp(c0,(10,14,35),(y-top)/(H-top+1))
        dots.append((x,y,random.uniform(2.4,4.2),jitter(c,14),0.9,'h'))
# text dots: dense
sp=5.2
yy=80
while yy<240:
    xx=tx-10
    while xx<tx+tw+10:
        x,y=xx+random.uniform(-1.3,1.3),yy+random.uniform(-1.3,1.3)
        if mp[int(x),int(y)]>=128:
            c=grad(textpal,(x-tx)/tw)
            c=lerp(c,(255,255,255),max(0,(150-y)/200)*0.4)
            dots.append((x,y,random.uniform(2.0,2.9),jitter(c,24),1,'t'))
        xx+=sp
    yy+=sp*0.87
order={'b':0,'s':1,'m':2,'h':3,'t':4}
dots.sort(key=lambda d:order[d[5]])
out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Vishnu Kumar, pointillism banner">',
'<style>.s{animation:tw 3.2s ease-in-out infinite}.s:nth-child(3n){animation-delay:1.1s}.s:nth-child(3n+1){animation-delay:2.2s}@keyframes tw{0%,100%{opacity:1}50%{opacity:.2}}.t{animation:in 1.6s ease-out both}@keyframes in{from{opacity:0}to{opacity:1}}</style>',
f'<rect width="{W}" height="{H}" rx="18" fill="#080a20"/>','<g>']
for x,y,r,c,o,k in dots:
    cls={'s':' class="s"'}.get(k,'')
    op='' if o>=0.99 else f' fill-opacity="{o:.2f}"'
    out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{hexc(c)}"{op}{cls}/>')
out.append('</g>')
out.append(f'<text x="{W//2}" y="288" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="22" letter-spacing="3" fill="#e8e6ff" class="t">full-stack · web3 · hackathon builder</text>')
out.append('</svg>')
open(__import__('os').path.join(__import__('os').path.dirname(__file__),'banner.svg'),'w').write('\n'.join(out))
print(len(dots))
