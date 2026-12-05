"""Build light/dark GitHub profile activity cards (Python standard library only)."""
import os, json, urllib.request, datetime as dt, sys, math, base64
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
from html import escape

ROOT = Path(__file__).resolve().parents[1]
USER = os.getenv('PROFILE_USER', 'cancancann')
NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)

def graphql(query, variables):
    req = urllib.request.Request('https://api.github.com/graphql', data=json.dumps({'query':query,'variables':variables}).encode(), headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Content-Type':'application/json','User-Agent':'profile-activity-card'})
    with urllib.request.urlopen(req, timeout=60) as response:
        result=json.load(response)
    if result.get('errors'):
        raise RuntimeError(str(result['errors']))
    return result['data']

def collect():
    q='''query($login:String!, $from:DateTime!, $to:DateTime!) { user(login:$login) { contributionsCollection(from:$from,to:$to) { totalCommitContributions totalPullRequestContributions contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }'''
    start=NOW-dt.timedelta(days=364)
    c=graphql(q,{'login':USER,'from':start.replace(hour=0,minute=0,second=0).isoformat(),'to':NOW.isoformat()})['user']['contributionsCollection']
    cal=c['contributionCalendar']; weeks=cal['weeks']
    days=[d for w in weeks for d in w['contributionDays']]
    stats=[cal['totalContributions'],c['totalCommitContributions'],c['totalPullRequestContributions'],sum(d['contributionCount']>0 for d in days)]
    weekly=[sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]
    q='''query($login:String!, $after:String) { user(login:$login) { repositories(first:50,after:$after,ownerAffiliations:[OWNER],isFork:false,privacy:PUBLIC) { pageInfo { hasNextPage endCursor } nodes { languages(first:100,orderBy:{field:SIZE,direction:DESC}) { edges { size node { name color } } } } } } }'''
    sizes=defaultdict(int); colors={}; cursor=None
    while True:
        repos=graphql(q,{'login':USER,'after':cursor})['user']['repositories']
        for repo in repos['nodes']:
            for edge in repo['languages']['edges']:
                name=edge['node']['name']; sizes[name]+=edge['size']; colors[name]=edge['node']['color'] or '#8b949e'
        if not repos['pageInfo']['hasNextPage']: break
        cursor=repos['pageInfo']['endCursor']
    total=sum(sizes.values()); ranked=sorted(sizes,key=sizes.get,reverse=True)
    langs=[(n,sizes[n]/total*100,colors[n]) for n in ranked[:5]] if total else []
    if len(ranked)>5: langs.append(('Other',sum(sizes[n] for n in ranked[5:])/total*100,'#8b949e'))
    return stats,weekly,langs,NOW.date().isoformat()

BAND_H=150

def band():
    """Header band: darts fly from Deadpool into a dartboard. SMIL only; GitHub's <img> blocks external resources, so the PNG is embedded."""
    cx,cy,D=100,78,7.0  # board centre, loop length in seconds
    k=lambda *ts: ';'.join(f'{t/D:.4f}' for t in ts)
    p=lambda r,a: f'{cx+r*math.cos(math.radians(a)):.2f},{cy+r*math.sin(math.radians(a)):.2f}'
    out=[f'<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif"><g filter="url(#shadow)"><circle cx="{cx}" cy="{cy}" r="70" fill="#151515" stroke="#3a3a3a" stroke-width="2"/>']
    for i,n in enumerate([20,1,18,4,13,6,10,15,2,17,3,19,7,16,8,11,14,9,12,5]):
        a=-90+i*18; ring,single=('#d62828','#1b1b1b') if i%2==0 else ('#1f8a3b','#efe3c2')
        for r1,r2,color in ((52,56,ring),(36,52,single),(32,36,ring),(7,32,single)):
            out.append(f'<path d="M{p(r2,a-9)}A{r2},{r2} 0 0 1 {p(r2,a+9)}L{p(r1,a+9)}A{r1},{r1} 0 0 0 {p(r1,a-9)}Z" fill="{color}" stroke="#a7adb4" stroke-width=".35"/>')
        x,y=p(63,a).split(',')
        out.append(f'<text x="{x}" y="{y}" fill="#f0f0f0" font-size="8" font-weight="700" text-anchor="middle" dominant-baseline="central">{n}</text>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="#1f8a3b" stroke="#a7adb4" stroke-width=".35"/><circle cx="{cx}" cy="{cy}" r="3.2" fill="#d62828"/></g>')
    out.append(f'<image href="data:image/png;base64,{base64.b64encode((ROOT/"assets/deadpool.png").read_bytes()).decode()}" x="872" y="{BAND_H+1-170*.6:.0f}" width="110.5" height="170"/>')  # seat line sits at 60% of the PNG's height: put it on the card's top edge
    dart='<path d="M0 0L-10-1.2V1.2Z" fill="#d7dde3"/><rect x="-24" y="-2.6" width="14" height="5.2" rx="1.5" fill="#7d8894"/><rect x="-37" y="-1.1" width="13" height="2.2" fill="#2b2b2b"/><path d="M-35 0L-47-8H-52L-45 0L-52 8H-47Z" fill="#e5383b"/>'
    for i,(tx,ty) in enumerate(((103,73),(94,84),(109,86))):
        go=1+i*.8; hit=go+.5
        out.append(f'''<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{k(0,go,go+.01,5.6,5.9,D)}" dur="{D}s" repeatCount="indefinite"/>
<animateMotion path="M925 112Q480 -15 {tx} {ty}" rotate="auto" keyPoints="0;0;1;1" keyTimes="{k(0,go,hit,D)}" calcMode="linear" dur="{D}s" repeatCount="indefinite"/>
<g>{dart}<animateTransform attributeName="transform" type="rotate" values="0;0;-7;5;-3;1;0;0" keyTimes="{k(0,hit,hit+.07,hit+.14,hit+.21,hit+.28,hit+.35,D)}" dur="{D}s" repeatCount="indefinite"/></g></g>''')
    for ch,x,color,a,b in (('?',905,'#79b8ff',.1,1.1),('!',955,'#ff7b72',3.2,4.4)):
        out.append(f'''<g transform="translate({x} 58)"><g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{k(0,a,a+.01,b,b+.2,D)}" dur="{D}s" repeatCount="indefinite"/>
<animateTransform attributeName="transform" type="scale" values="0;0;1.25;1;1;0;0" keyTimes="{k(0,a,a+.15,a+.25,b,b+.2,D)}" dur="{D}s" repeatCount="indefinite"/>
<text fill="{color}" stroke="#0d1117" stroke-width="1.5" paint-order="stroke" font-size="22" font-weight="900" text-anchor="middle" dominant-baseline="central">{ch}</text></g></g>''')
    out.append('</g>'); return '\n'.join(out)

def render(theme, stats=None, weekly=None, langs=None, date=None):
    dark=theme=='dark'
    fg='#e6edf3' if dark else '#24292f'; muted='#aab4c2' if dark else '#57606a'; border='#737c86' if dark else '#c4cdd7'; a,b,c=('#565d63','#41464c','#858b90') if dark else ('#f4f7fa','#e6ebf0','#ffffff')
    parts=[f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{290+BAND_H}" viewBox="0 0 1000 {290+BAND_H}" role="img" aria-label="GitHub activity over the last 12 months">
<defs><filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="3" stdDeviation="3" flood-opacity=".45"/></filter><linearGradient id="base" x2="0.8" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><radialGradient id="shine" cx="47%" cy="0%" r="79%" gradientTransform="translate(0 0) scale(1 .65)"><stop stop-color="{c}" stop-opacity=".78"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient><clipPath id="bar"><rect x="35" y="173" width="930" height="11" rx="5.5"/></clipPath></defs>
<g transform="translate(0 {BAND_H})"><rect x="1" y="1" width="998" height="288" rx="23" fill="url(#base)" stroke="{border}" stroke-width="1.4"/><rect x="2" y="2" width="996" height="286" rx="22" fill="url(#shine)"/>
<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif">''']
    def label(x,y,t,size=13,color=muted,weight=600,anchor='start',spacing=0):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{spacing}">{escape(str(t))}</text>')
    label(35,38,'LAST 12 MONTHS',14,spacing=1.5)
    for i,title in enumerate(['CONTRIBUTIONS','COMMITS','PULL REQUESTS','ACTIVE DAYS']):
        x=35+i*145
        label(x,76,f'{stats[i]:,}' if stats is not None else '—',34,fg,700)
        label(x,99,title,12,spacing=1)
    if weekly:
        peak=max(weekly) or 1; step=240/len(weekly)  # chart ends at x=855, clear of the dangling legs
        for i,v in enumerate(weekly):
            h=max(2,67*v/peak); x=615+i*step
            parts.append(f'<rect x="{x:.2f}" y="{109-h:.2f}" width="{max(1,step-1.3):.2f}" height="{h:.2f}" rx="2" fill="#58a6ff" opacity="{.3+.7*v/peak:.2f}"/>')
    else:
        parts.append(f'<path d="M615 108 H855" stroke="{muted}" stroke-dasharray="3 4" opacity=".45"/>')
    label(855,131,'CONTRIBUTIONS PER WEEK',12,anchor='end',spacing=1.0)
    label(35,158,'LANGUAGES',14,spacing=1.5)
    parts.append(f'<rect x="35" y="173" width="930" height="11" rx="5.5" fill="{muted}" opacity=".25"/>')
    if langs:
        x=35; parts.append('<g clip-path="url(#bar)">')
        for name,pct,color in langs:
            width=pct*9.3; parts.append(f'<rect x="{x:.2f}" y="173" width="{width:.2f}" height="11" fill="{escape(color)}"/>'); x+=width
        parts.append('</g>')
        # Two rows with fixed columns avoid long language names overlapping.
        for i,(name,pct,color) in enumerate(langs):
            x=35+(i%3)*310; y=211+(i//3)*25
            parts.append(f'<circle cx="{x+6}" cy="{y-5}" r="6" fill="{escape(color)}"/>'); label(x+19,y,f'{name} {pct:.1f}%',15,fg,500)
    else: label(35,213,'Language data will appear after the first successful workflow.' if stats is None else 'No language data in public repositories.',14)
    label(965,269,'updated '+date if date else 'Waiting for first GitHub Actions run',12,weight=400,anchor='end')
    parts.append('</g></g>\n'+band()+'\n</svg>'); return '\n'.join(parts)  # band last so the legs overlap the card

def main():
    args=(None,None,None,None) if '--placeholder' in sys.argv else collect()
    for theme in ('dark','light'):
        svg=render(theme,*args); ET.fromstring(svg)  # a malformed SVG shows as a broken image on the profile
        (ROOT/f'activity-{theme}.svg').write_text(svg,encoding='utf-8')

if __name__=='__main__': main()
