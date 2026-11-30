import math, json, subprocess, sys
def P(x,y): return f"{x:.1f},{y:.1f}"
def capsule(a,b,wa,wb,col):
    ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay;L=math.hypot(dx,dy) or 1;nx,ny=-dy/L,dx/L
    pts=[(ax+nx*wa/2,ay+ny*wa/2),(bx+nx*wb/2,by+ny*wb/2),(bx-nx*wb/2,by-ny*wb/2),(ax-nx*wa/2,ay-ny*wa/2)]
    s=f'<path d="M{P(*pts[0])} L{P(*pts[1])} L{P(*pts[2])} L{P(*pts[3])} Z" fill="{col}"/>'
    s+=f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="{wa/2:.1f}" fill="{col}"/><circle cx="{bx:.1f}" cy="{by:.1f}" r="{wb/2:.1f}" fill="{col}"/>'
    return s
def shade(h,k):
    n=int(h[1:],16);r,g,b=(n>>16)&255,(n>>8)&255,n&255
    return '#%02x%02x%02x'%(int(r*k),int(g*k),int(b*k))
def lerp(a,b,t): return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
def shoe(ankle,toe,col):
    # rounded shoe: capsule from heel to toe
    ax,ay=ankle;tx,ty=toe;dx,dy=tx-ax,ty-ay;L=math.hypot(dx,dy) or 1
    heel=(ax-dx/L*3,ay-dy/L*3+1)
    return capsule(heel,(tx,ty),8,7,col)
def leg(h,k,a,t,c,shorts_len):
    s=capsule(h,k,14,10,c['skin'])+capsule(k,a,10,7,c['skin'])
    s+=shoe(a,t,c['shoe'])
    m=lerp(h,k,shorts_len); s+=capsule(h,m,17,15,c['shorts'])
    return s
def arm(sh,e,hd,c,sleeve):
    s=capsule(sh,e,9,7.5,c['skin'])+capsule(e,hd,7.5,6.5,c['skin'])+f'<circle cx="{hd[0]:.1f}" cy="{hd[1]:.1f}" r="4.2" fill="{c["skin"]}"/>'
    if sleeve: s+=capsule(sh,lerp(sh,e,0.45),12,10.5,c['top'])
    return s
def torso(sh,hip,c,g):
    # tapered torso polygon along axis sh->hip
    dx,dy=hip[0]-sh[0],hip[1]-sh[1];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L
    ws,ww,wh=22,17,19
    if g=='f': ws,ww,wh=19,15,19
    w=lerp(sh,hip,0.62)
    pts=[(sh[0]+nx*ws/2,sh[1]+ny*ws/2),(w[0]+nx*ww/2,w[1]+ny*ww/2),(hip[0]+nx*wh/2,hip[1]+ny*wh/2),(hip[0]-nx*wh/2,hip[1]-ny*wh/2),(w[0]-nx*ww/2,w[1]-ny*ww/2),(sh[0]-nx*ws/2,sh[1]-ny*ws/2)]
    d='M'+' L'.join(P(*p) for p in pts)+' Z'
    top=f'<path d="{d}" fill="{c["top"]}" stroke="{c["top"]}" stroke-width="6" stroke-linejoin="round"/>'
    # shorts top band
    sb=lerp(sh,hip,0.78)
    pts2=[(sb[0]+nx*ww/2*1.05,sb[1]+ny*ww/2*1.05),(hip[0]+nx*wh/2,hip[1]+ny*wh/2),(hip[0]-nx*wh/2,hip[1]-ny*wh/2),(sb[0]-nx*ww/2*1.05,sb[1]-ny*ww/2*1.05)]
    d2='M'+' L'.join(P(*p) for p in pts2)+' Z'
    shorts=f'<path d="{d2}" fill="{c["shorts"]}" stroke="{c["shorts"]}" stroke-width="6" stroke-linejoin="round"/>'
    return top+shorts
def head(hc,c,g,pony,tilt):
    cx,cy=hc
    s=f'<g transform="rotate({tilt} {cx} {cy})">'
    if g=='f':
        # ponytail behind
        s+=f'<path d="M{cx-8},{cy-7} C{cx-18},{cy-10+pony*0.4} {cx-26},{cy-4+pony} {cx-24},{cy+6+pony} C{cx-20},{cy+2+pony} {cx-16},{cy-1} {cx-9},{cy-1} Z" fill="{c["hair"]}"/>'
        s+=f'<circle cx="{cx-9}" cy="{cy-6}" r="3" fill="{c["band"]}"/>'
    s+=f'<rect x="{cx-4}" y="{cy+6}" width="8" height="9" rx="3" fill="{c["skin"]}"/>'
    s+=f'<ellipse cx="{cx}" cy="{cy}" rx="10.5" ry="11.5" fill="{c["skin"]}"/>'
    s+=f'<ellipse cx="{cx+9}" cy="{cy+3}" rx="2.4" ry="2.2" fill="{c["skin"]}"/>'  # nose bump
    if g=='m':
        s+=f'<path d="M{cx-11},{cy+2} C{cx-13},{cy-9} {cx-5},{cy-14} {cx+3},{cy-13} C{cx+10},{cy-12} {cx+12},{cy-7} {cx+11},{cy-4} C{cx+5},{cy-6} {cx-1},{cy-5} {cx-4},{cy+1} C{cx-6},{cy+4} {cx-9},{cy+5} {cx-11},{cy+2} Z" fill="{c["hair"]}"/>'
    else:
        s+=f'<path d="M{cx-11},{cy+4} C{cx-13},{cy-9} {cx-5},{cy-14} {cx+3},{cy-13} C{cx+10},{cy-12} {cx+12},{cy-7} {cx+11},{cy-3} C{cx+5},{cy-6} {cx-1},{cy-6} {cx-4},{cy+2} C{cx-6},{cy+6} {cx-9},{cy+7} {cx-11},{cy+4} Z" fill="{c["hair"]}"/>'
    s+=f'<ellipse cx="{cx-3}" cy="{cy+1}" rx="2.6" ry="3.2" fill="{shade(c["skin"],0.85)}"/>'  # ear
    s+=f'<circle cx="{cx+5}" cy="{cy-1}" r="1.7" fill="#1B1410"/>'
    s+='</g>'
    return s
COL={'m':dict(skin='#E39A7E',hair='#3B2A22',top='#4FA3E0',shorts='#2E3F8F',shoe='#E5533D',band='#000'),
     'f':dict(skin='#E39A7E',hair='#3B2A22',top='#F4C44E',shorts='#E5533D',shoe='#2E3F8F',band='#E5533D')}
def far(c): return {k:(shade(v,0.76) if k!='hair' else v) for k,v in c.items()}
# poses (viewBox 0 0 150 190), facing right — forward kinematics, angles from straight down, + = forward
import math as _m
LT,LS,LU,LF,LTOR=37,36,21,20,36
def fk(o,a,L): return (o[0]+L*_m.sin(_m.radians(a)),o[1]+L*_m.cos(_m.radians(a)))
def legk(hip,th,sh_):
    k=fk(hip,th,LT); a=fk(k,sh_,LS); t=fk(a,sh_+95,10); return [k,a,t]
def armk(s,up,fo):
    e=fk(s,up,LU); h=fk(e,fo,LF); return [e,h]
def body(hip,lean):
    sh=(hip[0]+LTOR*_m.sin(_m.radians(lean)),hip[1]-LTOR*_m.cos(_m.radians(lean)))
    hc=(sh[0]+20*_m.sin(_m.radians(lean+8)),sh[1]-20*_m.cos(_m.radians(lean+8)))
    return sh,hc
def run_pose(i):
    hip=(70,98); dy=[0,-7,0,-7][i]; sh,hc=body(hip,13)
    contact=legk(hip,24,4); kick=legk(hip,-22,-112)
    push=legk(hip,-38,-62); knee=legk(hip,52,-8)
    armf=armk(sh,42,150); armb=armk(sh,-50,100)
    armf2=armk(sh,28,130); armb2=armk(sh,-36,105)
    if i==0: legs=(contact,kick); arms=(armb,armf)
    if i==1: legs=(push,knee); arms=(armf2,armb2)
    if i==2: legs=(kick,contact); arms=(armf,armb)
    if i==3: legs=(knee,push); arms=(armb2,armf2)
    return dict(hip=hip,sh=sh,hc=hc,dy=dy,legs=legs,arms=arms,pony=[5,-6,5,-6][i],tilt=8)
def rest_pose(j):
    hip=(62,100); sh,hc=body(hip,64+[0,-4][j])
    legs=(legk(hip,16,-4),legk(hip,10,-8))
    k0=legs[0][0];k1=legs[1][0]
    def to(s,t):
        import math
        dx,dy=t[0]-s[0],t[1]-s[1]; a=math.degrees(math.atan2(dx,dy)); return [ ( (s[0]+t[0])/2+3, (s[1]+t[1])/2 ), (t[0],t[1]-3) ]
    return dict(hip=hip,sh=sh,hc=hc,dy=[1,-1][j],legs=legs,arms=(to(sh,k0),to(sh,k1)),pony=9,tilt=[22,16][j])
def still_pose():
    hip=(74,98); sh,hc=body(hip,0)
    return dict(hip=hip,sh=sh,hc=hc,dy=0,legs=(legk(hip,3,1),legk(hip,-3,-1)),arms=(armk(sh,6,12),armk(sh,-4,4)),pony=10,tilt=0)
def frame_svg(p,g,small=False):
    c=COL[g]; cf=far(c)
    s=f'<g transform="translate(0,{p["dy"]})">'
    (nl,fl)=p['legs'];(na,fa)=p['arms']
    s+=arm(p['sh'],fa[0],fa[1],cf,g=='m')
    s+=leg(p['hip'],fl[0],fl[1],fl[2],cf,0.42 if g=='m' else 0.3)
    s+=torso(p['sh'],p['hip'],c,g)
    s+=leg(p['hip'],nl[0],nl[1],nl[2],c,0.42 if g=='m' else 0.3)
    s+=head(p['hc'],c,g,p['pony'],p['tilt'])
    s+=arm(p['sh'],na[0],na[1],c,g=='m')
    s+='</g>'
    return s
poses=[run_pose(i) for i in range(4)]+[rest_pose(0),rest_pose(1),still_pose()]
names=['run_1','run_2','run_3','run_4','rest_1','rest_2','still']
if __name__=='__main__':
    import os
    os.makedirs('svg',exist_ok=True)
    for g in 'mf':
        for n,p in zip(names,poses):
            open(f'svg/runner{g}_{n}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 190" width="300" height="380">{frame_svg(p,g)}</svg>')
    # sheet
    W=150;H=190
    body=''.join(f'<g transform="translate({i*W},{r*H})">{frame_svg(p,g)}</g>' for r,g in enumerate('mf') for i,p in enumerate(poses))
    open('sheet.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W*7} {H*2}" width="{W*7*1.4:.0f}" height="{H*2*1.4:.0f}"><rect width="100%" height="100%" fill="#F3F1EC"/>{body}</svg>')
