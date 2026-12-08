#!/usr/bin/env python3
"""Generate public-profile SVGs using only Python's standard library."""
import argparse, datetime as dt, json, os, urllib.request
from pathlib import Path
from html import escape
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]; ASSETS=ROOT/'assets'
PAPER='#faf5ef'; GREEN='#2d4a2d'; MID='#3d5c3d'; GOLD='#8b6914'; CRIMSON='#6b3a3a'; SPROUT='#308323'
FONT="'Cormorant Garamond', 'EB Garamond', Georgia, serif"
def svg(w,h,body,style=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><style>text {{ font-family: {FONT}; fill: {GREEN}; }} {style}</style>{body}</svg>\n'
def text(x,y,s,size=16,extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" {extra}>{escape(str(s))}</text>'
def label(x,y,s): return text(x,y,s,13,f'font-weight="600" letter-spacing="2.34" style="fill:{GOLD}"')
# Convert the canonical light artwork to the dark palette without changing its geometry.
DARK_PALETTE = {'#2d4a2d':'#e9e0d4','#3d5c3d':'#8b9d77','#8b6914':'#b9a16b','#6b3a3a':'#aa7c7c','#308323':'#83c779','#e9e5d8':'#222c29','#c6d0b4':'#394b3b','#97ae85':'#536e4d','#64845c':'#78936a'}
def save(name,content):
    import re
    # Keep contribution intensities distinct from the main text colour.
    dark = re.sub(r'#[0-9a-fA-F]{6}', lambda m: DARK_PALETTE.get(m[0],m[0]), content)
    if name == 'contributions.svg':
        dark = dark.replace('fill="#e9e0d4"','fill="#a6bd92"')
    for theme, value in [('light',content),('dark',dark)]:
        folder=ASSETS/theme; folder.mkdir(parents=True,exist_ok=True)
        (folder/name).write_text(value,encoding='utf-8')
def box(x,y,w,h,r=8): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="{GREEN}" stroke-opacity=".3"/>'
def query(q,variables):
    token=os.environ.get('PROFILE_TOKEN');
    if not token: raise SystemExit('Set PROFILE_TOKEN to a GitHub personal access token.')
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':q,'variables':variables}).encode(),headers={'Authorization':f'Bearer {token}','Content-Type':'application/json','User-Agent':'botanical-profile'})
    with urllib.request.urlopen(req,timeout=45) as response: result=json.load(response)
    if result.get('errors'): raise RuntimeError('GraphQL query failed: '+str(result['errors']))
    return result['data']['user']
ACTIVITY='''query($login:String!){user(login:$login){contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}'''
REPOS='''query($login:String!,$cursor:String){user(login:$login){repositories(first:100,after:$cursor,privacy:PUBLIC,isFork:false,ownerAffiliations:[OWNER]){pageInfo{hasNextPage endCursor} nodes{name languages(first:100,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}'''
def fetch(login):
    activity=query(ACTIVITY,{'login':login})['contributionsCollection']; sizes=Counter(); cursor=None
    while True:
        repos=query(REPOS,{'login':login,'cursor':cursor})['repositories']
        for repo in repos['nodes']:
            for edge in repo['languages']['edges']: sizes[edge['node']['name']]+=edge['size']
        if not repos['pageInfo']['hasNextPage']: break
        cursor=repos['pageInfo']['endCursor']
    return activity,sizes
LEVELS={'NONE':'#e9e5d8','FIRST_QUARTILE':'#c6d0b4','SECOND_QUARTILE':'#97ae85','THIRD_QUARTILE':'#64845c','FOURTH_QUARTILE':GREEN}
FACE=['001111100','010000010','100000001','101000101','100000001','101000101','100111001','010000010','001111100']
# Seven rows, like the source calendar; the face is centered in the same grid.
FACE=['001111100','010000010','101000101','100000001','101000101','010111010','001111100']
def contribution(activity):
    pending=activity is None
    if pending:
        # An empty preview is NOT a report of actual zero contributions.
        today=dt.datetime.now(dt.timezone.utc).date()
        start=today-dt.timedelta(days=(today.weekday()+1)%7+52*7)
        weeks=[{'contributionDays':[{'date':(start+dt.timedelta(days=c*7+r)).isoformat(),'weekday':r,'contributionCount':0,'contributionLevel':'NONE'} for r in range(7)]} for c in range(53)]
        activity={'contributionCalendar':{'weeks':weeks,'totalContributions':0}}
    cal=activity['contributionCalendar']; weeks=cal['weeks']; n=len(weeks); step=17; x0=(1040-n*step)/2; y0=87; today=dt.datetime.now(dt.timezone.utc).date().isoformat()
    status='Preview · awaiting GitHub data' if pending else f"{cal['totalContributions']:,} contributions · past year"
    body=label(32,34,'PL. VI · CONTRIBUTIONS')+text(1008,34,status,16,'text-anchor="end"')
    body+='<g class="calendar">'; last_month=None
    for col,week in enumerate(weeks):
        days=week['contributionDays']; month=days[0]['date'][5:7] if days else None
        if not pending and month and month!=last_month:
            body+=text(x0+col*step,73,dt.date(2000,int(month),1).strftime('%b'),12); last_month=month
        for day in days:
            row=day['weekday']; x=x0+col*step; y=y0+row*step; fill=SPROUT if day['date']==today and day['contributionCount'] else LEVELS[day['contributionLevel']]; wave=col%10
            body+=f'<rect class="tile w{wave}" x="{x}" y="{y}" width="13" height="13" rx="1" fill="{fill}"><title>{escape("Preview tile — no data" if pending else day["date"]+": "+str(day["contributionCount"])+" contributions")}</title></rect>'
    body+='</g><g class="face">'; fx=(1040-9*step)/2
    for r,line in enumerate(FACE):
        for c,pixel in enumerate(line):
            if pixel=='1': body+=f'<rect x="{fx+c*step}" y="{y0+r*step}" width="13" height="13" rx="1" fill="{GREEN}"/>'
    body+=text(520,235,'Found me!',26,'text-anchor="middle" font-style="italic"')+'</g>'
    body+='<g class="legend">'+text(32,235,'Less',13)
    for i,color in enumerate(LEVELS.values()): body+=f'<rect x="{72+i*17}" y="223" width="13" height="13" rx="1" fill="{color}"/>'
    body+=text(162,235,'More',13)+'</g>'
    if pending: body=body.replace('class="legend"','class="legend" visibility="hidden"')
    style=''' .face{opacity:0;animation:face 20s infinite;} .legend{animation:legend 20s infinite;} @keyframes face{0%,45%{opacity:0} 50%,76%{opacity:1} 84%,100%{opacity:0}} @keyframes legend{0%,40%{opacity:1} 49%,80%{opacity:0} 91%,100%{opacity:1}} '''
    for i in range(10):
        a=40+i*.55; b=a+5; style+=f'.w{i}{{animation:wave{i} 20s infinite;}} @keyframes wave{i}{{0%,{a}%{{opacity:1}} {b}%,{84+i*.5}%{{opacity:0}} {91+i*.5}%,100%{{opacity:1}}}}'
    style+='@media (prefers-reduced-motion: reduce){.tile,.legend,.face{animation:none!important}.tile,.legend{opacity:1}.face{opacity:0}}'
    return svg(1040,270,body,style)
def stats(activity,sizes):
    body=label(32,34,'PL. V · GITHUB STATS')+box(32,56,976,270)
    if activity is None: return svg(1040,350,body+text(64,110,'Awaiting the first GitHub Actions run.',26)+text(64,150,'Commit, pull request, issue and language data will appear here.',16))
    body+=text(64,92,'Activity · past year',26)+text(520,92,'Top languages · public repositories',24)
    for i,(key,name) in enumerate([('totalCommitContributions','Commits'),('totalPullRequestContributions','Pull requests'),('totalIssueContributions','Issues')]):
        body+=text(64,140+i*65,name,17)+text(450,140+i*65,f'{activity[key]:,}',26,'text-anchor="end"')
    total=sum(sizes.values()); top=sizes.most_common(5)
    if not total: body+=text(520,140,'No language data available.',16)
    for i,(name,count) in enumerate(top):
        pct=count/total*100; y=128+i*38; body+=text(520,y,name,16)+text(976,y,f'{pct:.1f}%',15,'text-anchor="end"')+f'<rect x="520" y="{y+8}" width="456" height="4" rx="2" fill="{GREEN}" opacity=".1"/><rect x="520" y="{y+8}" width="{456*pct/100:.2f}" height="4" rx="2" fill="{MID}"/>'
    return svg(1040,350,body)
def main():
    p=argparse.ArgumentParser(); p.add_argument('--username',default='YanaLupker'); p.add_argument('--placeholder',action='store_true'); a=p.parse_args(); ASSETS.mkdir(exist_ok=True)
    activity,sizes=(None,Counter()) if a.placeholder else fetch(a.username)
    # Build both before writing, so API errors never overwrite existing assets.
    outputs={'contributions.svg':contribution(activity),'stats.svg':stats(activity,sizes)}
    for name,value in outputs.items(): save(name,value)
if __name__=='__main__': main()
