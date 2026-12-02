# 12/1 아이디어 6종(심전도·점 뱀·달리는 숫자·불꽃·종이비행기·선 사람) SVG 생성기.
# 예전에는 /tmp 의 사람 생성기(gen)를 불러왔으나 이 파일에서는 쓰지 않아 뺐다(12/2, 앱 아이콘 스크립트가 이 파일을 import).
import math, sys
def F(v): return f"{v:.1f}"
# ---------- 1 ECG ----------
def ecg_shape(x0,amp=1.0):
    # P-QRS-T complex starting at x0, width ~40
    pts=[(0,0),(4,-3),(8,0),(11,0),(13,4),(16,-30),(19,10),(22,0),(27,0),(31,-7),(36,0)]
    return [(x0+x*1.0, y*amp) for x,y in pts]
def ecg(frame,rest=False):
    col='#8FD9BE'
    base=55; period=50 if not rest else 100
    shift=frame*(period/4) if not rest else frame*12
    amp=1.0 if not rest else 0.35
    out=[]
    # build polyline across -period..200
    x=-2*period+(shift%period)
    pts=[]
    while x<140:
        pts.append((x,0)); 
        for p in ecg_shape(x+6,amp): pts.append(p)
        x+=period
    pts=[(px,base+py) for px,py in pts if -60<=px<=170]
    d=' '.join(f"{F(a)},{F(b)}" for a,b in pts)
    s=f'<defs><linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset="0.35" stop-color="{col}" stop-opacity="0.6"/><stop offset="1" stop-color="{col}" stop-opacity="1"/></linearGradient><clipPath id="c"><rect x="6" y="10" width="88" height="80"/></clipPath></defs>'
    s+=f'<g clip-path="url(#c)"><polyline points="{d}" fill="none" stroke="url(#fade)" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/></g>'
    return s
# ---------- 2 Snake ----------
def snake(frame,rest=False):
    col='#8FD9BE'
    s=''
    n=7
    ph=frame*math.pi/2
    for i in range(n):
        x=78-i*10
        amp=0 if rest else 9
        y=52+amp*math.sin(x/40*2*math.pi*0.9+ph)
        if rest: y=52+ (1.5 if (frame+i)%2 else -1.5)*(i/n)
        sz=11 if i==0 else 10-i*0.6
        s+=f'<rect x="{F(x-sz/2)}" y="{F(y-sz/2)}" width="{F(sz)}" height="{F(sz)}" rx="2" fill="{col}"/>'
        if i==0:
            s+=f'<rect x="{F(x+0.5)}" y="{F(y-3.5)}" width="2.6" height="2.6" fill="#000"/>'
            hy=y
    # apple
    if not rest:
        s+=f'<rect x="88" y="{F(48)}" width="7" height="7" rx="1.5" fill="#FF6B57"/>'
    return s
# ---------- 3 Running number ----------
def number(frame,rest=False,txt='42'):
    col='#F4F1EC'
    dy=[0,-5,0,-5][frame] if not rest else [0,1][frame%2]
    s=f'<g transform="translate(0,{dy})">'
    # legs (behind)
    hipL=(41,62);hipR=(59,62)
    if not rest:
        A=[(25,-30),(-35,-80),(-25,-30),(35,-10)]
        B=[(-25,-30),(35,-10),(25,-30),(-35,-80)]
        legs=[(hipL,A[frame]),(hipR,B[frame])]
    else:
        legs=[(hipL,(5,0)),(hipR,(-5,0))]
    for hip,(th,sh) in legs:
        k=(hip[0]+12*math.sin(math.radians(th)),hip[1]+12*math.cos(math.radians(th)))
        a=(k[0]+12*math.sin(math.radians(sh)),k[1]+12*math.cos(math.radians(sh)))
        t=(a[0]+6,a[1])
        s+=f'<polyline points="{F(hip[0])},{F(hip[1])} {F(k[0])},{F(k[1])} {F(a[0])},{F(a[1])}" fill="none" stroke="{col}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        s+=f'<line x1="{F(a[0]-1)}" y1="{F(a[1])}" x2="{F(t[0])}" y2="{F(t[1])}" stroke="#FF9F0A" stroke-width="6" stroke-linecap="round"/>'
    s+=f'<text x="50" y="62" text-anchor="middle" font-family="DejaVu Sans, Arial Black, sans-serif" font-weight="900" font-size="44" fill="{col}" transform="rotate({0 if rest else 8} 50 45)">{txt}</text>'
    # eyes on number
    ey=34
    s+='</g>'
    return s
# ---------- 4 Flame ----------
def flame(frame,rest=False):
    if rest:
        r=[9,11][frame]
        return f'<circle cx="50" cy="68" r="{r+6}" fill="#FF9F0A" opacity="0.18"/><ellipse cx="50" cy="70" rx="{r}" ry="{r*0.8}" fill="#FF6B3D"/><ellipse cx="50" cy="72" rx="{r*0.5}" ry="{r*0.4}" fill="#FFD36B"/><circle cx="46" cy="69" r="1.6" fill="#000"/><circle cx="54" cy="69" r="1.6" fill="#000"/>'
    sway=[0,6,-2,-7][frame]; h=[0,-4,2,-3][frame]
    def drop(w,top,bot,sx,col):
        return f'<path d="M50,{bot} C{50-w},{bot} {50-w},{bot-20} {50-w*0.55},{bot-32} C{50-w*0.25},{bot-40} {50+sx-3},{top+10} {50+sx},{top} C{50+sx+4},{top+14} {50+w*0.8},{bot-26} {50+w},{bot-14} C{50+w},{bot-4} {50+w*0.6},{bot} 50,{bot} Z" fill="{col}"/>'
    s=f'<circle cx="50" cy="66" r="30" fill="#FF9F0A" opacity="0.12"/>'
    s+=drop(24,14+h,86,sway,'#FF6B3D')
    s+=drop(14,34+h,86,sway*0.6,'#FFB547')
    s+=drop(7,52+h,86,sway*0.3,'#FFE9A3')
    s+=f'<circle cx="45" cy="70" r="2" fill="#2A1208"/><circle cx="55" cy="70" r="2" fill="#2A1208"/>'
    return s
# ---------- 5 Paper plane ----------
def plane(frame,rest=False):
    col='#F4F1EC'
    bob=[0,-3,0,3][frame] if not rest else [0,2][frame%2]
    tilt=[-4,-8,-4,0][frame] if not rest else 6
    s=''
    if not rest:
        for i,(y,L) in enumerate([(40,26),(52,34),(64,22)]):
            off=(frame*8+i*11)%30
            s+=f'<line x1="{6+off}" y1="{y+bob}" x2="{6+off+L*0.6}" y2="{y+bob}" stroke="{col}" stroke-opacity="0.45" stroke-width="3" stroke-linecap="round"/>'
    s+=f'<g transform="translate(0,{bob}) rotate({tilt} 60 50)">'
    s+=f'<path d="M94,46 L36,30 L52,52 Z" fill="{col}"/>'
    s+=f'<path d="M94,46 L52,52 L48,66 Z" fill="#B8B4AE"/>'
    s+=f'<path d="M94,46 L52,52 L44,56 Z" fill="#DCD8D1"/>'
    s+='</g>'
    return s
# ---------- 6 Stick runner ----------
def stick(frame,rest=False):
    col='#F4F1EC'; W=7
    LT,LS,LU,LF=14,14,12.5,12
    def fk(o,a,L): return (o[0]+L*math.sin(math.radians(a)),o[1]+L*math.cos(math.radians(a)))
    if not rest:
        hip=(48,58); lean=14; dy=[0,-4,0,-4][frame]
        legsets=[((24,4),(-22,-112)),((-38,-62),(52,-8)),((-22,-112),(24,4)),((52,-8),(-38,-62))]
        armsets=[((-50,100),(42,150)),((28,130),(-36,105)),((42,150),(-50,100)),((-36,105),(28,130))]
        lg=legsets[frame]; ag=armsets[frame]
    else:
        hip=(46,60); lean=55; dy=[0,1][frame%2]
        lg=((16,-4),(10,-8)); ag=((20,10),(14,6))
    sh=(hip[0]+18*math.sin(math.radians(lean)),hip[1]-18*math.cos(math.radians(lean)))
    hd=(sh[0]+9*math.sin(math.radians(lean)),sh[1]-9*math.cos(math.radians(lean)))
    s=f'<g transform="translate(0,{dy})">'
    def limb(o,a,b,L1,L2,c):
        k=fk(o,a,L1);e=fk(k,b,L2)
        return f'<polyline points="{F(o[0])},{F(o[1])} {F(k[0])},{F(k[1])} {F(e[0])},{F(e[1])}" fill="none" stroke="{c}" stroke-width="{W}" stroke-linecap="round" stroke-linejoin="round"/>'
    far='#8E8A84'
    s+=limb(sh,ag[1][0],ag[1][1],LU,LF,far)+limb(hip,lg[1][0],lg[1][1],LT,LS,far)
    s+=f'<line x1="{F(hip[0])}" y1="{F(hip[1])}" x2="{F(sh[0])}" y2="{F(sh[1])}" stroke="{col}" stroke-width="{W+2}" stroke-linecap="round"/>'
    s+=limb(hip,lg[0][0],lg[0][1],LT,LS,col)+limb(sh,ag[0][0],ag[0][1],LU,LF,col)
    s+=f'<circle cx="{F(hd[0]+2)}" cy="{F(hd[1]-3)}" r="7" fill="{col}"/>'
    s+='</g>'
    return s
IDEAS=[('ecg','심전도',ecg),('snake','점 뱀',snake),('number','달리는 숫자',number),('flame','불꽃',flame),('plane','종이비행기',plane),('stick','선 사람',stick)]
def frames(fn):
    return [fn(i) for i in range(4)]+[fn(i,True) for i in range(2)]
if __name__=='__main__':
    W=110
    body=''
    for r,(k,nm,fn) in enumerate(IDEAS):
        for c,f in enumerate(frames(fn)):
            body+=f'<g transform="translate({c*W+5},{r*W+5})"><rect width="100" height="100" fill="#000"/><svg width="100" height="100" viewBox="0 0 100 100">{f}</svg></g>'
    open('sheet.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{6*W*2}" height="{6*W*2}" viewBox="0 0 {6*W} {6*W}"><rect width="100%" height="100%" fill="#222"/>{body}</svg>')
