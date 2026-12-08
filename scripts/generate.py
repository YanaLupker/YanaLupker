#!/usr/bin/env python3
"""Generate public-profile SVGs using only Python's standard library."""
import argparse, datetime as dt, json, os, urllib.request, urllib.error, sys
from pathlib import Path
from html import escape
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
ACTIVITY = """query($login:String!){user(login:$login){login contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
def fetch(login):
    token=os.environ.get('PROFILE_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if not token:
        raise RuntimeError('No GitHub token available. Use the built-in Actions token or set PROFILE_TOKEN locally.')
    req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':ACTIVITY,'variables':{'login':login}}).encode(),headers={'Authorization':f'Bearer {token}','Content-Type':'application/json','User-Agent':'botanical-profile'})
    try:
        with urllib.request.urlopen(req,timeout=45) as response:
            result=json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'GitHub API HTTP {exc.code}. Check token validity, permissions and rate limits.') from None
    if result.get('errors'):
        raise RuntimeError('GraphQL: '+'; '.join(e.get('message','Unknown error') for e in result['errors']))
    user=result.get('data',{}).get('user')
    if not user or user['login'].lower()!=login.lower():
        raise RuntimeError(f'GitHub user {login} was not returned by the API.')
    activity=user['contributionsCollection']
    validate(activity)
    return activity

def validate(activity):
    cal=activity['contributionCalendar']; weeks=cal['weeks']; seen=set(); total=0
    if not 1<=len(weeks)<=54: raise ValueError('Unexpected calendar width')
    for week in weeks:
        for day in week['contributionDays']:
            date=dt.date.fromisoformat(day['date']); count=day['contributionCount']
            if date in seen or day['weekday']!=(date.weekday()+1)%7 or not isinstance(count,int) or count<0 or day['contributionLevel'] not in LEVELS:
                raise ValueError('Invalid or duplicate calendar day')
            seen.add(date); total+=count
    if not seen or total!=cal['totalContributions']:
        raise ValueError(f'Calendar day counts do not match reported total ({total} vs {cal["totalContributions"]})')
    return total
LEVELS={'NONE':'#e9e5d8','FIRST_QUARTILE':'#c6d0b4','SECOND_QUARTILE':'#97ae85','THIRD_QUARTILE':'#64845c','FOURTH_QUARTILE':GREEN}
# Seven rows, like the source calendar; the face is centered in the same grid.
FACE=['001111100','010000010','101000101','100000001','101000101','010111010','001111100']
def contribution(activity, snapshot_date=None):
    pending=activity is None
    if pending:
        # An empty preview is NOT a report of actual zero contributions.
        today=dt.datetime.now(dt.timezone.utc).date()
        start=today-dt.timedelta(days=(today.weekday()+1)%7+52*7)
        weeks=[{'contributionDays':[{'date':(start+dt.timedelta(days=c*7+r)).isoformat(),'weekday':r,'contributionCount':0,'contributionLevel':'NONE'} for r in range(7)]} for c in range(53)]
        activity={'contributionCalendar':{'weeks':weeks,'totalContributions':0}}
    cal=activity['contributionCalendar']; weeks=cal['weeks']; n=len(weeks); step=17; x0=(1040-n*step)/2; y0=87; today=dt.datetime.now(dt.timezone.utc).date().isoformat()
    status='Preview · awaiting GitHub data' if pending else f"{cal['totalContributions']:,} contributions · {'public snapshot '+snapshot_date if snapshot_date else 'past year'}"
    body=label(32,34,'PL. V · CONTRIBUTIONS')+text(1008,34,status,16,'text-anchor="end"')
    body+='<g class="calendar">'; last_month=None
    for col,week in enumerate(weeks):
        days=week['contributionDays']; month=days[0]['date'][5:7] if days else None
        if not pending and month and month!=last_month:
            body+=text(x0+col*step,73,dt.date(2000,int(month),1).strftime('%b'),12,'class="legend"'); last_month=month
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
def main():
    p=argparse.ArgumentParser(); p.add_argument('--username',default=None); p.add_argument('--placeholder',action='store_true'); p.add_argument('--snapshot',type=Path); a=p.parse_args()
    login=a.username or json.loads((ROOT/'profile.json').read_text(encoding='utf-8'))['username']
    if a.placeholder and a.snapshot: p.error('Choose only one of --placeholder and --snapshot')
    snapshot_date=None
    try:
        if a.snapshot:
            data=json.loads(a.snapshot.read_text(encoding='utf-8'))
            if data['username'].lower()!=login.lower(): raise ValueError('Snapshot username mismatch')
            activity=data['activity']; snapshot_date=data['as_of']; validate(activity)
        elif a.placeholder: activity=None
        else: activity=fetch(login)
        content=contribution(activity,snapshot_date)
        save('contributions.svg',content)
        if activity is not None:
            print(f'Calendar for {login}: {activity["contributionCalendar"]["totalContributions"]} contributions; {len(activity["contributionCalendar"]["weeks"])} weeks. Generated both themes.')
        else: print('Generated labelled empty preview (not live data).')
    except (RuntimeError, ValueError, KeyError, OSError) as exc:
        print(f'::error::Contribution update failed: {exc}',file=sys.stderr)
        return 1
    return 0
if __name__=='__main__': sys.exit(main())
