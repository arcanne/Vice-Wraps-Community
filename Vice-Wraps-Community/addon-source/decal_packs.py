import math,random,os,sys,html
from playwright.sync_api import sync_playwright
F=os.path.abspath(os.environ.get('VW_FONTS','fonts'))+'/'  # Vice Wraps' source/editor/fonts
OUT=sys.argv[1]
fonts={f.split('-')[0]:F+f for f in os.listdir(F)}
css=''.join(f"@font-face{{font-family:{k};src:url(file://{v})}}" for k,v in fonts.items())
P=[] # pack,name,w,h,svg
def add(p,n,w,h,s): P.append((p,n,w,h,s))
def poly(pts,**k): return f'<path d="M{" L".join(f"{x:.1f},{y:.1f}" for x,y in pts)}Z" {at(k)}/>'
def at(k): return ' '.join(f'{a.replace("_","-")}="{v}"' for a,v in k.items())
def grad(i,stops,x1=0,y1=0,x2=1,y2=0,units=None):
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"'+(' gradientUnits="userSpaceOnUse"' if units else '')+'>'+''.join(f'<stop offset="{o}" stop-color="{c}"'+(f' stop-opacity="{a[0]}"' if a else '')+'/>' for o,c,*a in stops)+'</linearGradient>'
def bez(p,n=90):
    o=[]
    for i in range(n+1):
        t=i/n; q=[list(a) for a in p]
        while len(q)>1: q=[[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t] for a,b in zip(q,q[1:])]
        o.append(tuple(q[0]))
    return o
def spine(pts,w,prof=lambda t:math.sin(math.pi*t)**.7,bias=0):
    L=[];R=[];n=len(pts)-1
    for i,(x,y) in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(n,i+1)];dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy) or 1
        nx,ny=-dy/l,dx/l;k=w*prof(i/n)/2
        L.append((x+nx*k*(1+bias),y+ny*k*(1+bias)));R.append((x-nx*k*(1-bias),y-ny*k*(1-bias)))
    return L+R[::-1]
head=lambda t:(1-t)**.8*min(1,t*9)**.6     # thick at the start, thin tail
tail=lambda t:head(1-t)
def txt(x,y,s,font,size,**k):
    k.setdefault('text_anchor','middle'); return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" {at(k)}>{html.escape(s)}</text>'

# ---------- 1 Street Fury: long side vinyls ----------
A='1 Street Fury'
def blades(seed,cols,w=2048,h=620,n=9,skew=.0):
    r=random.Random(seed);s=''
    for i in range(n):
        y=h*(.24+.52*i/(n-1));l=r.uniform(.55,.97)*w;x=r.uniform(0,.05)*w
        p=bez([(x,y+r.uniform(-20,20)),(x+l*.35,y+r.uniform(-150,40)),(x+l*.7,y+r.uniform(-60,130)),(x+l,h*.42+r.uniform(-170,120))])
        s+=poly(spine(p,r.uniform(26,86),head if i%3 else (lambda t:math.sin(math.pi*t)**.55)),fill=cols[i%len(cols)])
    return s
def claw(x,y,l,h,th,fill,up=1):
    # a swept fin with a barbed back edge
    p=[(x,y)]+bez([(x,y),(x+l*.35,y-up*h*.15),(x+l*.75,y-up*h*.5),(x+l,y-up*h)],40)+bez([(x+l,y-up*h),(x+l*.8,y-up*h*.35),(x+l*.52,y-up*h*.05),(x+l*.44,y+up*th*.6)],30)+bez([(x+l*.44,y+up*th*.6),(x+l*.3,y+up*th*.9),(x+l*.1,y+up*th*.5),(x,y)],20)
    return poly(p,fill=fill)
s='<defs>'+grad('a',[(0,'#ff2a2a'),(.6,'#d40e1c'),(1,'#7c0610')])+'</defs>'
for x,y,l,h,t,c in [(40,400,1950,330,120,'#111318'),(0,372,1800,290,96,'url(#a)'),(250,440,1500,210,60,'#f4f5f7'),(520,486,1240,170,46,'url(#a)'),(900,520,980,120,34,'#111318')]: s+=claw(x,y,l,h,t,c)
add(A,'Fury Red',2048,620,s)
s='<defs>'+grad('a',[(0,'#00e5ff'),(.55,'#1479ff'),(1,'#1b1f8f')])+grad('b',[(0,'#fff'),(1,'#9fd8ff')])+'</defs>'
for i,(y,l,wd,c,b) in enumerate([(330,1980,150,'#0b1020',-190),(335,1900,108,'url(#a)',-190),(420,1700,60,'url(#b)',-120),(250,1500,44,'url(#a)',-210),(490,1400,40,'url(#a)',-60),(540,1050,24,'url(#b)',-20)]):
    s+=poly(spine(bez([(20+i*30,y),(l*.3,y+110),(l*.6,y-60),(l,y+b)]),wd,head),fill=c)
for i in range(4): s+=poly([(1150+i*85,452-i*10),(1205+i*85,446-i*10),(1165+i*85,516-i*10),(1110+i*85,522-i*10)],fill='#0b1020')
add(A,'Ice Runner',2048,620,s)
s='<defs>'+grad('a',[(0,'#d8ff1f'),(.6,'#74e000'),(1,'#117a16')])+'</defs>'
r=random.Random(5);x=20
for i in range(13):
    w=190-i*11;h=430-i*26;y=310;k=150-i*3
    s+=poly([(x+k,y-h/2),(x+k+w*.62,y-h/2),(x+w*.62,y+0),(x+k*.55+w*.62,y+h/2),(x+k*.55,y+h/2),(x,y)],fill='url(#a)' if i%4!=2 else '#14171c');x+=w*.80
add(A,'Shockwave',2048,620,s.replace('url(#a)','#a6f000').replace('<defs>'+grad('a',[(0,'#d8ff1f'),(.6,'#74e000'),(1,'#117a16')])+'</defs>',''))
s='<defs>'+grad('a',[(0,'#ffe23d'),(.5,'#ff8a00'),(1,'#ff2e00')])+'</defs>'
def flame(k,fill,dx=0,sh=1):
    top=[];bot=[]
    tips=[(420,60),(760,20),(1120,70),(1480,30),(1830,120),(2030,250)]
    d=f'M{60+dx},330 C{40+dx},150 {200},110 {tips[0][0]*sh},{tips[0][1]+k}'
    px,py=tips[0]
    for q,(tx,ty) in enumerate(tips[1:]):
        vx=px-110+q*10; vy=205+q*18
        d+=f' C{px-80},{py+90+k} {vx-40},{vy+20} {vx+50},{vy+k*.6} C{vx+150},{vy-10} {tx-190},{ty+50+k} {tx-k*1.3},{ty+k}'; px,py=tx,ty
    low=[(1700,430),(1380,560),(980,520),(620,600),(300,540)]
    for q,(tx,ty) in enumerate(low):
        vx=(px+tx)/2+40; vy=360+q*8
        d+=f' C{px-120},{(py+vy)/2} {vx+120},{vy-30} {vx},{vy-k*.4} C{vx-60},{vy+20} {tx-160},{ty-120} {tx-k*1.2},{ty-k}' ; px,py=tx,ty
    return f'<path d="{d} C{px-140},{py-60} {80+dx},{470} {60+dx},330Z" fill="{fill}"/>'
fp=flame(0,'X');fd=fp.split('d="')[1].split('"')[0]
s=f'<defs><clipPath id="c"><path d="{fd}"/></clipPath>'+grad('a',[(0,'#fff6b8'),(.35,'#ffd21f'),(1,'#ff9a00')])+'</defs>'+f'<g transform="translate(30,30) scale(.96,.92)"><path d="{fd}" fill="#14090a" stroke="#14090a" stroke-width="22"/><path d="{fd}" fill="url(#a)"/><g clip-path="url(#c)" fill="none"><path d="{fd}" stroke="#ff7a00" stroke-width="74"/><path d="{fd}" stroke="#e01b0c" stroke-width="40"/></g></g>'
add(A,'Hot Lap Flames',2048,620,s)
s='<defs>'+grad('a',[(0,'#c13bff'),(1,'#4a10b8')])+'</defs>'+blades(41,['#15111f','url(#a)','#15111f','#f1e9ff','url(#a)'],n=10)
add(A,'Violet Blades',2048,620,s)
s=''
for i,c in enumerate(['#101216','#ff5a00','#f5f6f8']):
    o=i*58
    s+=poly([(0+o*1.4,470-o*.6),(620+o,470-o*.6),(840+o,250-o*.4),(1960-o*1.2,190-o*.1),(1840-o*1.4,238-o*.1),(870+o,300-o*.4),(660+o,520-o*.6),(60+o*1.4,520-o*.6)],fill=c)
for i in range(7): s+=poly([(1010+i*78,330+i*-4),(1056+i*78,328+i*-4),(990+i*78,402+i*-4),(944+i*78,404+i*-4)],fill='#ff5a00' if i%2==0 else '#101216')
add(A,'Angle Attack',2048,620,s)
s='<defs>'+grad('a',[(0,'#ff2f92'),(.5,'#ff6a3d'),(1,'#ffd23f')])+'</defs>'
for i in range(15):
    y=300+math.sin(i*.55)*95;s+=poly(spine(bez([(10+i*44,y+i*14-60),(560+i*30,y-180+i*20),(1250,y+150-i*8),(2030-i*62,210+i*18)]),17-i*.5,lambda t:math.sin(math.pi*t)**.35),fill='url(#a)')
add(A,'Slipstream',2048,620,s)
s=''
p=[(0,330),(520,250),(470,322),(1010,205),(945,290),(1500,160),(1425,248),(2040,96),(1600,330),(1650,262),(1120,395),(1190,318),(640,470),(705,392),(90,452)]
s+=poly(p,fill='#0d1117',stroke='#0d1117',stroke_width=34,stroke_linejoin='miter')+poly(p,fill='#ffd400')+f'<g transform="translate(150,62) scale(.80)">{poly(p,fill="#fff6bf")}</g>'
add(A,'Live Wire',2048,620,s)

# ---------- 2 Midnight Tribal ----------
B='2 Midnight Tribal'
def curl(x,y,a,l,w,turn,fill,thorn=1):
    pts=[];ang=a;n=70;X,Y=x,y
    for i in range(n+1):
        pts.append((X,Y));t=i/n;ang+=turn*(t**2.0)/n*2.6;st=l/n;X+=math.cos(ang)*st;Y+=math.sin(ang)*st
    s=poly(spine(pts,w,lambda t:(1-t)**.75*min(1,t*3.2+.02)**.8),fill=fill)
    for tt in ([.30,.52] if thorn else []):
        i=int(tt*n);x0,y0=pts[i];x1,y1=pts[i+6];d=math.atan2(y1-y0,x1-x0);sd=-1 if turn>0 else 1
        q=[(x0,y0),(x0+math.cos(d+sd*.75)*w*1.9,y0+math.sin(d+sd*.75)*w*1.9),(x1+math.cos(d)*w*.5,y1+math.sin(d)*w*.5)]
        s+=f'<path d="M{q[0][0]:.1f},{q[0][1]:.1f} Q{(q[0][0]+q[1][0])/2-sd*math.sin(d)*w*.1:.1f},{(q[0][1]+q[1][1])/2+w*.05:.1f} {q[1][0]:.1f},{q[1][1]:.1f} Q{(q[1][0]+q[2][0])/2:.1f},{(q[1][1]+q[2][1])/2:.1f} {q[2][0]:.1f},{q[2][1]:.1f}Z" fill="{fill}"/>'
    return s
def tribal(seed,fill,w=2048,h=760,n=6):
    r=random.Random(seed);s=''
    main=bez([(40,h*.56),(w*.3,h*.18),(w*.55,h*.92),(w-40,h*.36)],120)
    s+=poly(spine(main,120,lambda t:math.sin(math.pi*t)**.8),fill=fill)
    for i in range(n):
        for sd in (-1,1):
            k=int((.08+.74*(i+(.5 if sd>0 else 0))/n)*120);x,y=main[k];x1,y1=main[k+3];d=math.atan2(y1-y,x1-x)
            s+=curl(x-60*math.cos(d),y-60*math.sin(d),d+sd*r.uniform(.42,.66),r.uniform(400,600)*(1-.35*i/n),r.uniform(56,78)*(1-.3*i/n),-sd*r.uniform(1.7,3.1),fill,(i+sd)%2==0)
    return s
D=lambda i,a,b:'<defs>'+grad(i,[(0,a),(1,b)])+'</defs>'
add(B,'Black Thorn',2048,760,tribal(3,'#0c0d10'))
add(B,'Blood Thorn',2048,760,D('a','#ff3131','#7d0010')+tribal(11,'url(#a)'))
add(B,'White Fang',2048,760,tribal(24,'#f6f7f9',n=5))
def sym(seed,fill,w=1500,h=1500,n=5):
    r=random.Random(seed);s=''
    s+=poly(spine([(w/2,h*.06+i*(h*.88)/60) for i in range(61)],120,lambda t:math.sin(math.pi*t)**1.1*(.72+.28*math.cos(t*14))),fill=fill);half=''
    for i in range(n):
        y=h*(.24+.56*i/n);half+=curl(w/2-10,y+90,-.95+i*.13+r.uniform(-.1,.1),r.uniform(560,690)*(1-.09*i),r.uniform(72,92),r.uniform(1.6,3.4)*(1 if i%2 else -1)*(.8),fill,i%2==0)
    return '<g transform="translate(150,240) scale(.8)">'+s+half+f'<g transform="translate({w},0) scale(-1,1)">{half}</g></g>'
add(B,'Hood Crest',1500,1500,sym(7,'#0c0d10'))
add(B,'Hood Crest Gold',1500,1500,'<defs>'+grad('a',[(0,'#ffe9a0'),(.5,'#d99a1c'),(1,'#7d4c05')],x2=0,y2=1)+'</defs>'+sym(19,'url(#a)'))
add(B,'Twin Hooks',1600,700,D('a','#19d3ff','#0a3bd6')+'<g>'+''.join(curl(120+i*250,560-i*40,-.55,760-i*70,96-i*10,(2.7 if i%2 else -1.2),'url(#a)',1) for i in range(5))+'</g>')
s=''
for i in range(11):
    x=60+i*172;k=1-abs(i-5)/8;s+=curl(x,420,-1.0,420*k,64*k,1.9,'#0c0d10',0)+curl(x+40,380,2.15 if 0 else .85,420*k,64*k,-1.9,'#0c0d10',0)
s+=poly(spine([(20+i*20,400) for i in range(101)],46),fill='#0c0d10')
add(B,'Rocker Vine',2048,800,s)
add(B,'Toxic Thorn',2048,760,D('a','#e4ff2e','#23a300')+tribal(37,'url(#a)',n=7))

# ---------- 3 Fake Sponsors ----------
C='3 Garage Sponsors'
def box(w,h,s): return s
add(C,'Griphouse',1800,520,poly([(70,40),(1790,40),(1730,480),(10,480)],fill='#e3122b')+poly([(100,66),(1758,66),(1706,454),(42,454)],fill='none',stroke='#fff',stroke_width=12)+txt(900,348,'GRIPHOUSE','RacingSansOne',280,fill='#fff'))
add(C,'Hexa Fuel',1500,620,''.join(poly([(270+k*math.cos(math.pi/6+i*math.pi/3),310+k*math.sin(math.pi/6+i*math.pi/3)) for i in range(6)],fill=c) for k,c in [(260,'#0f1a12'),(222,'#7dff2a'),(176,'#0f1a12')])+f'<path d="M270,175 C345,275 372,320 372,365 A102,96 0 0 1 168,365 C168,320 205,270 270,175Z" fill="#7dff2a"/>'+txt(560,330,'HEXA','RussoOne',290,fill='#0f1a12',text_anchor='start')+txt(565,520,'FUEL SYSTEMS','RussoOne',112,fill='#4bc700',text_anchor='start'))
add(C,'Saltline Speed',1700,640,f'<ellipse cx="850" cy="320" rx="830" ry="300" fill="#0b2b5c"/><ellipse cx="850" cy="320" rx="792" ry="268" fill="none" stroke="#fff" stroke-width="14"/>'+txt(850,378,'Saltline','Pacifico',300,fill='#fff')+txt(850,508,'SPEED CO.','BebasNeue',110,fill='#ffb21c',letter_spacing=26))
add(C,'Overrun',1800,460,D('a','#ff7a00','#ff1f5a')+''.join(poly([(10+i*0,70+i*84),(330-i*62,70+i*84),(300-i*62,130+i*84),(-20+20,130+i*84)],fill='url(#a)') for i in range(4))+f'<g transform="skewX(-12)">'+txt(1130,385,'OVERRUN','Anton',360,fill='#14161b')+'</g>')
add(C,'Mantis Brakes',1700,700,f'<circle cx="340" cy="350" r="320" fill="#101316"/><circle cx="340" cy="350" r="262" fill="none" stroke="#d6dadf" stroke-width="74"/>'+''.join(f'<circle cx="{340+262*math.cos(a*math.pi/12+ (.08 if a%2 else 0)):.1f}" cy="{350+(262)*math.sin(a*math.pi/12):.1f}" r="13" fill="#101316"/>' for a in range(24))+f'<path d="M150,110 A300,300 0 0 0 110,560 L205,500 A190,190 0 0 1 228,196Z" fill="#00c46a"/><circle cx="340" cy="350" r="92" fill="#d6dadf"/>'+txt(710,350,'MANTIS','BlackOpsOne',210,fill='#101316',text_anchor='start')+txt(716,500,'BRAKES','BlackOpsOne',136,fill='#00a358',text_anchor='start',letter_spacing=14))
add(C,'Nine Lives Tuning',1300,1100,poly([(650,1085),(90,820),(60,190),(330,300),(970,300),(1240,190),(1210,820)],fill='#121318')+poly([(650,1030),(140,790),(116,270),(330,350),(970,350),(1184,270),(1160,790)],fill='none',stroke='#ffc400',stroke_width=16)+txt(650,720,'9','Graduate',420,fill='#ffc400')+txt(650,850,'LIVES TUNING','BebasNeue',138,fill='#fff',letter_spacing=6))
add(C,'Torq Theory',1800,420,f'<rect x="8" y="8" width="1784" height="404" rx="70" fill="#f5d400"/><rect x="34" y="34" width="1732" height="352" rx="50" fill="#111"/>'+txt(900,282,'TORQ THEORY','Audiowide',188,fill='#f5d400'))
add(C,'Palmetto Performance',1500,760,D('a','#ff3f8e','#ff9d3c')+f'<path d="M80,560 A420,420 0 0 1 920,560Z" fill="url(#a)" transform="translate(250,-20)"/>'+''.join(f'<rect x="300" y="{390+i*46}" width="900" height="{9+i*5}" fill="#fff"/>' for i in range(3))+f'<rect x="60" y="530" width="1380" height="200" rx="26" fill="#17122b"/>'+txt(750,676,'PALMETTO','Righteous',170,fill='#fff',letter_spacing=24))

# ---------- 4 Race Day ----------
R='4 Race Day'
def number(n,fc,oc,oc2,font='RacingSansOne'):
    g=lambda c,w:txt(700,820,n,font,860,fill=c,stroke=c,stroke_width=w,stroke_linejoin='round')
    return g(oc2,96)+g(oc,54)+g(fc,0)
add(R,'Number 07',1400,1000,number('07','#fff','#d31027','#111318'))
add(R,'Number 19',1400,1000,number('19','#ffd400','#0b2f8a','#fff'))
add(R,'Number 32',1400,1000,number('32','#111318','#fff','#ff5a00','Graduate').replace('font-size="860"','font-size="760"').replace('y="820"','y="760"'))
add(R,'Roundel 64',1100,1100,f'<circle cx="550" cy="550" r="540" fill="#111318"/><circle cx="550" cy="550" r="505" fill="#f6f4ec"/>'+txt(550,770,'64','Anton',640,fill='#111318'))
s=''
r=random.Random(2)
for c in range(20):
    for q in range(8):
        if (c+q)%2: continue
        k=1 if c<9 else max(0,1-(c-9)/11*1.02)
        x,y=c*100,q*80; z=k*(1 if c<9 else r.uniform(.75,1.1)); 
        if z>.05: s+=poly([(x+50+(dx*50.6*z)-(y-280)*.18+60,y+40+dy*40.6*z) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]],fill='#0e0f13')
add(R,'Checker Fade',2048,640,s)
add(R,'Twin Stripes Blue',700,2048,''.join(f'<rect x="{x}" y="0" width="{w}" height="2048" fill="{c}"/>' for x,w,c in [(20,28,'#0d47c8'),(78,230,'#0d47c8'),(392,230,'#0d47c8'),(652,28,'#0d47c8')]))
add(R,'Fender Hash Marks',900,1000,poly([(330,10),(560,10),(240,990),(10,990)],fill='#e0132b')+poly([(660,10),(890,10),(570,990),(340,990)],fill='#e0132b'))
s=''
for i,c in enumerate(['#0b2f8a','#1fa7e8','#ff4a1c']):
    s+=f'<path d="M0,{420+i*66} H1150 C1420,{420+i*66} 1480,{120+i*66} 2048,{70+i*66} V{122+i*66} C1510,{172+i*66} 1440,{472+i*66} 1160,{472+i*66} H0Z" fill="{c}"/>'
add(R,'Endurance Stripes',2048,620,s)

# ---------- 5 Vice Neon ----------
V='5 Vice Neon'
def neon(body,c,w=16,extra=''):
    f='<filter id="g" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="26"/></filter><filter id="h" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter>'
    q=lambda col,wd,fl='':f'<g fill="none" stroke="{col}" stroke-width="{wd}" stroke-linecap="round" stroke-linejoin="round" {fl}>{body}</g>'
    return f'<defs>{f}{extra}</defs>'+q(c,w*2.4,'filter="url(#g)" opacity=".75"')+q(c,w*1.5,'filter="url(#h)"')+q(c,w)+q('#fff',w*.36,'opacity=".92"')
def palm(x,y,h,k=1):
    s=f'<path d="M{x},{y} C{x+30*k},{y-h*.4} {x+20*k},{y-h*.7} {x+90*k},{y-h}"/>';tx,ty=x+90*k,y-h
    for a,l,dr in [(-2.75,250,120),(-2.2,240,60),(-1.55,190,40),(-.95,240,60),(-.4,250,120),(.05,200,170),(3.1,200,170)]:
        ex,ey=tx+math.cos(a)*l,ty+math.sin(a)*l+dr;mx,my=tx+math.cos(a)*l*.6,ty+math.sin(a)*l*.95-50
        s+=f'<path d="M{tx},{ty} Q{mx:.0f},{my:.0f} {ex:.0f},{ey:.0f} Q{mx:.0f},{my+66:.0f} {tx},{ty}"/>'
    return s
add(V,'Neon Palm',1000,1300,neon(palm(420,1180,760)+'<path d="M200,1190 H820"/><path d="M300,1235 H700"/>','#ff2f9e'))
add(V,'Neon Sunset',1300,1000,neon('<path d="M170,640 A480,480 0 0 1 1130,640"/>'+''.join(f'<path d="M{170+i*0+a},{640+i*58} H{1130-a}"/>' for i,a in enumerate([0,12,52,112,205])),'#ff7a2f'))
add(V,'Neon Bolt',800,1300,neon('<path d="M500,90 L190,700 H390 L280,1210 L630,540 H420 L560,90Z"/>','#ffe52e',20))
add(V,'Neon Pulse',2048,560,neon('<path d="M70,300 H620 L690,220 L760,300 H850 L920,90 L1010,480 L1090,180 L1150,300 H1290 L1350,240 L1410,300 H1980"/>','#19f0ff',18))
add(V,'Night Drive',1700,760,neon(txt(850,480,'Night Drive','Pacifico',300),'#ff3cac',9)+neon('<path d="M330,600 H1370"/>','#2ce8ff',14).replace('id="g"','id="g2"').replace('id="h"','id="h2"').replace('#g)','#g2)').replace('#h)','#h2)'))
g=''.join(f'<path d="M{1024+(i-8)*70},300 L{1024+(i-8)*330},760"/>' for i in range(17) if abs((i-8)*70)<900)+''.join(f'<path d="M{1024-560-(y-300)*2.6:.0f},{y:.0f} H{1024+560+(y-300)*2.6:.0f}"/>' for y in [300,322,356,406,480,590,745])
g=f'<g clip-path="url(#cp)">{g}</g>'
add(V,'Neon Grid',2048,800,neon(g,'#a63cff',8,'<clipPath id="cp"><rect x="40" y="270" width="1968" height="490"/></clipPath>'))
add(V,'Neon Wave',2048,700,neon(''.join(f'<path d="M60,{420+i*62} C{300},{250+i*62} {440},{250+i*62} {620},{400+i*62} S{980},{580+i*40} {1180},{400+i*62} S{1560},{200+i*70} {1980},{330+i*62}"/>' for i in range(4)).replace('580','520'),'#2ce8ff',13))
add(V,'Sunset Stripes',2048,520,'<defs>'+''.join(grad(f's{i}',[(0,c),(1,c,0)]) for i,c in enumerate(['#ff2f92','#ff5a5f','#ff8a3d','#ffb63d','#ffe05a']))+'</defs>'+''.join(poly([(60+i*46,20+i*98),(2048,20+i*98),(2048,92+i*98-i*7),(26+i*46,92+i*98-i*7)],fill=f'url(#s{i})') for i in range(5)))

# ---------- 6 Full Wraps ----------
W='6 Full Wraps'
def full(body,bg): return f'<rect width="2048" height="2048" fill="{bg}"/>'+body
def splinter(seed,cols,n=130,bg='#1a1d22'):
    r=random.Random(seed);s=''
    for i in range(n):
        x,y=r.uniform(-100,2148),r.uniform(-100,2148);a=r.choice([.5,.62,2.3,2.45,1.4])+r.uniform(-.12,.12);l=r.uniform(260,640);w=r.uniform(70,190);c,q=math.cos(a),math.sin(a)
        s+=poly([(x-c*l/2,y-q*l/2),(x-q*w*r.uniform(.3,.8),y+c*w*r.uniform(.3,.8)),(x+c*l/2,y+q*l/2),(x+q*w*r.uniform(.2,.7),y-c*w*r.uniform(.2,.7))],fill=r.choice(cols))
    return full(s,bg)
add(W,'Splinter Night',2048,2048,splinter(4,['#0c0e12','#2b3038','#444b56','#15181d','#6a7280']))
add(W,'Splinter Miami',2048,2048,splinter(9,['#ff2f92','#19d3e6','#fff','#1c1140','#ff7ab8','#0b8aa8'],bg='#1c1140'))
s='<defs>'+grad('a',[(0,'#00d0ff'),(1,'#0a1a6a')],x2=0,y2=2048,units=1)+'</defs>';r=random.Random(3);R0=62
for q in range(-1,23):
    for c in range(-1,21):
        x=c*R0*1.74+(q%2)*R0*.87;y=q*R0*1.5;k=min(1,max(.0,1.12-y/2048+r.uniform(-.22,.22)))
        s+=poly([(x+R0*.94*k*math.sin(i*math.pi/3),y+R0*.94*k*math.cos(i*math.pi/3)) for i in range(6)],fill='url(#a)')
add(W,'Hex Fade',2048,2048,full(s.replace('gradientUnits="userSpaceOnUse"','gradientUnits="userSpaceOnUse"'),'#0a0c12'))
s=''
r=random.Random(8)
for i in range(30):
    y=-60+i*74
    for sd in (0,1):
        l=r.uniform(620,1120);y0=y+r.uniform(-24,24)+sd*36;x0=-30 if sd==0 else 2078;d=1 if sd==0 else -1
        s+=poly(spine(bez([(x0,y0),(x0+d*l*.35,y0+r.uniform(-60,90)),(x0+d*l*.7,y0+r.uniform(-90,60)),(x0+d*l,y0+r.uniform(-30,110))]),r.uniform(44,76),lambda t:(1-t)**.6*(1+.22*math.sin(t*17))),fill='#0d0d10')
add(W,'Tiger',2048,2048,'<defs>'+grad('a',[(0,'#ff9a1f'),(.5,'#ffb84a'),(1,'#ff9a1f')])+'</defs>'+full(s,'url(#a)'))
import numpy as np
def field(seed,n=300):
    g=np.random.default_rng(seed);y,x=np.mgrid[0:n,0:n]/n;z=np.zeros((n,n))
    for _ in range(26):
        a,b=g.random(2)*1.2-.1;w=g.uniform(.05,.2);z+=g.uniform(-1,1)*np.exp(-((x-a)**2+(y-b)**2)/(2*w*w))
    return z
def contours(seed,levels,**k):
    import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    z=field(seed);cs=plt.contour(z,levels=levels);s=''
    for i,seg in enumerate(cs.allsegs):
        for l in seg:
            if len(l)>8: s+=f'<path d="M{" L".join(f"{a*2048/299:.1f},{b*2048/299:.1f}" for a,b in l)}" fill="none" stroke-width="{9 if i%4==0 else 4}" {at(k)}/>'
    plt.close();return s
add(W,'Topo Lines',2048,2048,full(contours(5,34,stroke='#e8c27a'),'#16211d'))
s='<defs>';body='';r=random.Random(12);N=9;pt=[[(c*2048/(N-1)+(r.uniform(-95,95) if 0<c<N-1 else 0),q*2048/(N-1)+(r.uniform(-95,95) if 0<q<N-1 else 0)) for c in range(N)] for q in range(N)]
def mixc(a,b,t): return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))
for q in range(N-1):
    for c in range(N-1):
        for tri in ([pt[q][c],pt[q][c+1],pt[q+1][c]],[pt[q][c+1],pt[q+1][c+1],pt[q+1][c]]):
            t=sum(p[0]+p[1] for p in tri)/3/4096;cc=mixc('#3b0f8f','#ff2f7d',min(1,t*1.9)) if t<.52 else mixc('#ff2f7d','#ffc23d',min(1,(t-.52)*2.1));cc=mixc(cc,'#ffffff' if r.random()>.5 else '#000000',r.uniform(0,.26));body+=poly(tri,fill=cc,stroke=cc,stroke_width=2)
add(W,'Low Poly Sunset',2048,2048,body)
r=random.Random(21);s=''
for i in range(260):
    x,y=r.gauss(1024,520),r.gauss(1024,520);k=min(150,abs(r.gauss(0,1))**2*34+6);c=r.choice(['#00e0ff','#ff2f92','#ffe03d','#fff','#8b3cff'])
    pts=[(x+k*(1+r.uniform(-.28,.28))*math.cos(a*.26),y+k*(1+r.uniform(-.28,.28))*math.sin(a*.26)) for a in range(24)];d='M'+' '.join(('' if j==0 else 'Q%.1f,%.1f '%pts[j])+'%.1f,%.1f'%((pts[j][0]+pts[(j+1)%24][0])/2,(pts[j][1]+pts[(j+1)%24][1])/2) for j in range(24))+'Z'
    s+=f'<path d="{d}" fill="{c}"/>'
    if k>50:
        for _ in range(9):
            a=r.uniform(0,6.28);l=k*r.uniform(1.4,3);s+=poly(spine([(x+math.cos(a)*k*.7,y+math.sin(a)*k*.7),(x+math.cos(a)*l,y+math.sin(a)*l)],k*.3,lambda t:1-t*.8),fill=c)+f'<circle cx="{x+math.cos(a)*l:.1f}" cy="{y+math.sin(a)*l:.1f}" r="{k*.13:.1f}" fill="{c}"/>'
add(W,'Paint Bomb',2048,2048,full(s,'#101116'))
s=''
r=random.Random(31)
for i in range(900):
    w=r.choice([32,64,96,160,256]);x=round(r.uniform(-40,2048)/32)*32;y=round(r.uniform(0,2048)/32)*32;s+=f'<rect x="{x}" y="{y}" width="{w}" height="32" fill="{r.choice(["#3c4a3e","#5c6b54","#1f2723","#87917a","#2b362f"])}"/>'
add(W,'Pixel Camo',2048,2048,full(s,'#46543f'))

if __name__=='__main__':
    only=sys.argv[2:] 
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--allow-file-access-from-files']);pg=b.new_page()
        os.makedirs(OUT,exist_ok=True)
        for p,n,w,h,s in P:
            if only and not any(o in p+n for o in only): continue
            t=OUT+'/_t.html';open(t,'w').write(f'<style>{css}body{{margin:0;background:transparent}}svg{{display:block}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{s}</svg>')
            pg.set_viewport_size({'width':w,'height':h});pg.goto('file://'+t);pg.evaluate('document.fonts.ready');pg.wait_for_timeout(60)
            os.makedirs(f'{OUT}/{p[2:]}',exist_ok=True);pg.screenshot(path=f'{OUT}/{p[2:]}/{n}.png',omit_background=True)
        b.close()
    from PIL import Image
    import glob
    for f in glob.glob(OUT+'/*/*.png'):
        a=Image.open(f).convert('RGBA');bb=a.getchannel('A').point(lambda v:255 if v>4 else 0).getbbox();m=8;a=a.crop((max(0,bb[0]-m),max(0,bb[1]-m),min(a.width,bb[2]+m),min(a.height,bb[3]+m)));a.save(f,optimize=True)
    if os.path.exists(OUT+'/_t.html'): os.remove(OUT+'/_t.html')
