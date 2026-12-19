import json
import urllib.request
import os
token=os.environ.get('GITHUB_TOKEN')
if token:
    q='query{user(login:"prajwal896"){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':q}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
    cal=json.load(urllib.request.urlopen(req))['data']['user']['contributionsCollection']['contributionCalendar']
    contribs=[{'date':d['date'],'count':d['contributionCount'],'level':min(4,(d['contributionCount']+2)//3)} for w in cal['weeks'] for d in w['contributionDays']]; total=cal['totalContributions']
else:
    d=json.load(urllib.request.urlopen('https://github-contributions-api.jogruber.de/v4/prajwal896?y=last')); contribs=d['contributions']; total=d['total']['lastYear']
active=sum(1 for c in contribs if c['count']>0); busiest=max(c['count'] for c in contribs)
weeks=[contribs[i:i+7] for i in range(0,len(contribs),7)]
tw,th=30,15; ox,oy=300,60
def iso(x,y,z=0): return (ox+(x-y)*tw/2, oy+(x+y)*th/2-z)
top=['#134e4a','#0f766e','#14b8a6','#2dd4bf','#5eead4']
left=['#0b3532','#0b4f4a','#0f766e','#14b8a6','#2dd4bf']
right=['#072622','#083f3a','#0b5e57','#0f8a7d','#14b8a6']
cells=[]
for x,w in enumerate(weeks):
    for y,c in enumerate(w): cells.append((x+y,x,y,c))
cells.sort(); shapes=''
for _,x,y,c in cells:
    lvl=c['level']; h=3+lvl*13+min(c['count'],30)*1.1
    p1=iso(x,y,h);p2=iso(x+1,y,h);p3=iso(x+1,y+1,h);p4=iso(x,y+1,h);b2=iso(x+1,y,0);b3=iso(x+1,y+1,0);b4=iso(x,y+1,0)
    pts=lambda *ps:' '.join(f'{a:.1f},{b:.1f}' for a,b in ps)
    bx,by=iso(x+0.5,y+0.5,0)
    delay=(x*0.04+y*0.02)
    anim=''
    if lvl>0:
        anim=f'<animateTransform attributeName="transform" type="scale" values="1 0.15;1 1;1 0.92;1 1" keyTimes="0;0.6;0.8;1" dur="2.4s" begin="{delay:.2f}s" fill="freeze"/>'
    shapes+=f'<g transform="translate({bx:.1f} {by:.1f})"><g>{anim}<g transform="translate({-bx:.1f} {-by:.1f})"><polygon points="{pts(p4,p3,b3,b4)}" fill="{left[lvl]}"/><polygon points="{pts(p2,p3,b3,b2)}" fill="{right[lvl]}"/><polygon points="{pts(p1,p2,p3,p4)}" fill="{top[lvl]}" stroke="#04100e" stroke-width=".4"/></g></g></g>'
    if lvl>=3:
        cx,cy=iso(x+0.5,y+0.5,h)
        shapes+=f'<circle cx="{cx:.1f}" cy="{cy-4:.1f}" r="2" fill="#aff5b4"><animate attributeName="opacity" values="0.2;1;0.2" dur="2s" begin="{delay:.2f}s" repeatCount="indefinite"/><animate attributeName="cy" values="{cy-2:.1f};{cy-10:.1f};{cy-2:.1f}" dur="2s" begin="{delay:.2f}s" repeatCount="indefinite"/></circle>'
F='font-family="Segoe UI,Arial,sans-serif"'
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="520" viewBox="0 0 1200 520"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06231f"/><stop offset=".55" stop-color="#0b3b34"/><stop offset="1" stop-color="#04100e"/></linearGradient><radialGradient id="glow" cx=".7" cy=".3" r=".8"><stop offset="0" stop-color="#14b8a6" stop-opacity=".28"/><stop offset="1" stop-color="#14b8a6" stop-opacity="0"/></radialGradient><linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="#5eead4" stop-opacity="0"/><stop offset=".5" stop-color="#5eead4" stop-opacity=".13"/><stop offset="1" stop-color="#5eead4" stop-opacity="0"/></linearGradient></defs><rect width="1200" height="520" rx="18" fill="url(#g)"/><rect width="1200" height="520" rx="18" fill="url(#glow)"><animate attributeName="opacity" values="0.6;1;0.6" dur="4s" repeatCount="indefinite"/></rect><rect x="1" y="1" width="1198" height="518" rx="17" fill="none" stroke="#14532d" stroke-opacity=".7"/>
<text x="48" y="66" {F} font-size="13" letter-spacing="4" fill="#5eead4">CONTRIBUTION CITY</text>
<text x="46" y="150" {F} font-size="84" font-weight="800" fill="#f8fafc">{total}</text>
<text x="48" y="186" {F} font-size="18" fill="#e2e8f0">contributions in the last year</text>
<text x="48" y="222" {F} font-size="16" fill="#94a3b8">{active} active days</text>
<text x="48" y="252" {F} font-size="16" fill="#94a3b8">Busiest day: <tspan fill="#5eead4" font-weight="700">{busiest}</tspan></text>
<text x="48" y="486" font-family="Consolas,monospace" font-size="13" fill="#64748b">@prajwal896</text>
{shapes}
<rect y="0" width="420" height="520" fill="url(#sweep)"><animate attributeName="x" from="-450" to="1250" dur="6s" repeatCount="indefinite"/></rect>
</svg>'''
open('city.svg','w').write(svg)
print('ok',len(svg))
