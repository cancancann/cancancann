"""Build light/dark GitHub profile activity cards (Python standard library only)."""
import os, json, urllib.request, datetime as dt, sys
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

def render(theme, stats=None, weekly=None, langs=None, date=None):
    dark=theme=='dark'
    fg='#e6edf3' if dark else '#24292f'; muted='#aab4c2' if dark else '#57606a'; border='#737c86' if dark else '#c4cdd7'; a,b,c=('#565d63','#41464c','#858b90') if dark else ('#f4f7fa','#e6ebf0','#ffffff')
    parts=[f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="290" viewBox="0 0 1000 290" role="img" aria-label="GitHub activity over the last 12 months">
<defs><linearGradient id="base" x2="0.8" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient><radialGradient id="shine" cx="47%" cy="0%" r="79%" gradientTransform="translate(0 0) scale(1 .65)"><stop stop-color="{c}" stop-opacity=".78"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient><clipPath id="bar"><rect x="35" y="173" width="930" height="11" rx="5.5"/></clipPath></defs>
<rect x="1" y="1" width="998" height="288" rx="23" fill="url(#base)" stroke="{border}" stroke-width="1.4"/><rect x="2" y="2" width="996" height="286" rx="22" fill="url(#shine)"/>
<g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif">''']
    def label(x,y,t,size=13,color=muted,weight=600,anchor='start',spacing=0):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" letter-spacing="{spacing}">{escape(str(t))}</text>')
    label(35,38,'LAST 12 MONTHS',14,spacing=1.5)
    for i,title in enumerate(['CONTRIBUTIONS','COMMITS','PULL REQUESTS','ACTIVE DAYS']):
        x=35+i*145
        label(x,76,f'{stats[i]:,}' if stats is not None else '—',34,fg,700)
        label(x,99,title,12,spacing=1)
    if weekly:
        peak=max(weekly) or 1; step=310/len(weekly)
        for i,v in enumerate(weekly):
            h=max(2,67*v/peak); x=655+i*step
            parts.append(f'<rect x="{x:.2f}" y="{109-h:.2f}" width="{max(1,step-1.3):.2f}" height="{h:.2f}" rx="2" fill="#58a6ff" opacity="{.3+.7*v/peak:.2f}"/>')
    else:
        parts.append(f'<path d="M655 108 H965" stroke="{muted}" stroke-dasharray="3 4" opacity=".45"/>')
    label(965,131,'CONTRIBUTIONS PER WEEK',12,anchor='end',spacing=1.0)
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
    parts.append('</g></svg>'); return '\n'.join(parts)

def main():
    args=(None,None,None,None) if '--placeholder' in sys.argv else collect()
    for theme in ('dark','light'):
        (ROOT/f'activity-{theme}.svg').write_text(render(theme,*args),encoding='utf-8')

if __name__=='__main__': main()
