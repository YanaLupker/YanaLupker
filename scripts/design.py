#!/usr/bin/env python3
"""Generate README and static SVGs from profile.json using the standard library."""
from generate import *
import textwrap
from urllib.parse import urlsplit
ASSETS.mkdir(exist_ok=True)
p=json.loads((ROOT/'profile.json').read_text(encoding='utf-8'))
def wrap(s,width): return textwrap.wrap(s,width) or ['']
def lines(x,y,s,width=80,size=20,spacing=30):
    return ''.join(text(x,y+i*spacing,l,size) for i,l in enumerate(wrap(s,width)))
def safe_url(value):
    if not value: return None
    u=urlsplit(value)
    if u.scheme not in ('https','http') or not u.netloc: raise ValueError(f'Invalid web URL: {value}')
    return value
def img(file,alt,width=1040,url=None):
    # GitHub hides the anchor based on its href suffix, not just the image src.
    # If a project URL already has a meaningful fragment, use a single picture
    # to avoid overwriting the destination fragment.
    a=escape(alt,quote=True)
    if url and urlsplit(url).fragment:
        return (f'<a href="{escape(url,quote=True)}"><picture>'
                f'<source media="(prefers-color-scheme: dark)" srcset="./assets/dark/{file}" />'
                f'<img src="./assets/light/{file}" alt="{a}" width="{width}" />'
                '</picture></a>')
    images=[]
    for theme in ('dark','light'):
        suffix=f'#gh-{theme}-mode-only'
        src=f'./assets/{theme}/{file}{suffix}'
        href=escape((url+suffix) if url else src,quote=True)
        images.append(f'<a href="{href}"><img src="{src}" alt="{a}" width="{width}" /></a>')
    return '  '+''.join(images)

# Original pen drawing of a stylized wild rose; no filled botanical shapes.
plant='''<g fill="none" stroke="#2d4a2d" stroke-width="1" stroke-linecap="round" stroke-linejoin="round">
<path d="M158 264 C144 222 173 173 153 126 S154 77 163 48 M153 183 Q118 145 77 130 M157 153 Q191 119 229 108 M150 221 Q186 197 221 190"/>
<path d="M127 156 Q91 167 66 124 Q103 112 127 156 Z M115 147 Q88 122 73 125 M101 138 L96 151 M89 131 L85 120 M183 135 Q198 96 240 102 Q228 132 183 135 Z M191 130 Q213 109 236 104 M211 116 L212 128 M220 111 L219 104 M175 207 Q194 177 232 185 Q214 214 175 207 Z M182 205 Q205 191 228 186 M204 194 L204 206 M214 191 L211 184 M150 119 Q119 93 123 67 Q151 72 150 119 Z M146 111 Q135 87 125 71"/>
<path stroke="#6b3a3a" d="M163 48 C143 56 127 42 137 29 C125 11 151 3 163 19 C175 1 199 13 190 30 C203 45 183 57 163 48 Z M163 48 C149 40 150 28 163 19 M163 48 C177 42 181 30 190 30 M137 29 Q150 24 163 34 Q177 23 190 30 M163 34 Q158 39 163 48"/>
<circle cx="163" cy="35" r="3" stroke="#8b6914"/><path d="M159 51 Q149 59 153 68 M166 51 Q177 57 172 66 M151 193 l-6 -5 M156 169 l7 -5 M150 233 l-6 -4"/>
</g>'''

name=p['name']; tagline=p['tagline']; intro=p['about']
name_size=max(18,min(68,int(1550/max(1,len(name)))))
tag_lines=wrap(tagline,55); hh=max(300,190+30*len(tag_lines))
header=(label(32,65,'PL. I · PORTFOLIO')+text(30,139,name,name_size,'font-weight="400" letter-spacing="1"')
        +''.join(text(32,185+i*29,line,23,f'font-style="italic" style="fill:{MID}"') for i,line in enumerate(tag_lines))
        +f'<g transform="translate(740 4) scale(.91)">{plant}</g>'
        +text(884,278,'Rosa canina · Plate XII',13,'font-style="italic" text-anchor="middle"')
        +f'<path d="M32 {hh-22} H700" stroke="{GOLD}" stroke-opacity=".4"/>')
save('header.svg',svg(1040,hh,header))
sprig=f'<g stroke="{GREEN}" fill="none" stroke-width="1"><path opacity=".3" d="M32 32 H493 M547 32 H1008"/><path d="M500 38 Q520 30 540 25 M520 31 Q501 8 494 21 Q505 35 520 31 M520 31 Q535 10 547 16 Q539 31 520 31"/><path stroke="{MID}" d="M520 31 L499 21 M520 31 L542 18"/></g>'
save('sprig.svg',svg(1040,64,sprig))

body=label(32,36,'PL. II · ABOUT ME')+lines(32,78,intro,94,22,32)
save('about.svg',svg(1040,max(120,76+32*len(wrap(intro,94))),body))
body=label(32,36,'PL. III · IN CODE')
y=57
for category in ('languages','frameworks','tools'):
    body+=label(32,y+24,category.upper()); x=220
    for item in p['skills'][category]:
        w=max(58,len(item)*10+30)
        if w>788: raise ValueError('Skill label is too long')
        if x+w>1008: x=220; y+=50
        body+=box(x,y,w,38,6)+text(x+w/2,y+25,item,17,'text-anchor="middle"'); x+=w+12
    y+=53
save('stack.svg',svg(1040,y+10,body))
div=img('sprig.svg','Botanical sprig divider')
readme=['<!-- Generated from profile.json; edit that file instead. -->','<div align="center">',img('header.svg',name+' — '+tagline+'; botanical wild rose illustration.'),div,img('about.svg','About me: '+intro),div,img('stack.svg','Tech stack. '+'. '.join(k.title()+': '+', '.join(v) for k,v in p['skills'].items())),div,'</div>','','## Projects','','<div align="center">']
for i,project in enumerate(p['projects'],1):
    filename=f'project-{i:02d}.svg'; name=project['name']; desc=project['description']; tech=' · '.join(project['tech']); url=safe_url(project.get('url'))
    title_lines=wrap(name,46); desc_lines=wrap(desc,90); tech_lines=wrap(tech,82); dy=79+38*(len(title_lines)-1)+34; ty=dy+25*len(desc_lines)+22; h=max(170,ty+24*len(tech_lines)+18)
    body=box(16,10,1008,h-20)+label(48,38,f'PL. IV · {i:02d}')+''.join(text(48,79+j*38,l,30,'font-weight="400" letter-spacing=".7"') for j,l in enumerate(title_lines))+lines(48,dy,desc,90,18,25)+lines(48,ty,tech,82,15,24)
    if url: body+=text(990,h-22,'View project',16,'text-anchor="end" font-style="italic"')
    save(filename,svg(1040,h,body)); readme.append(img(filename,name+' — '+desc+' Technologies: '+tech,1040,url))
for f in ASSETS.glob('*/project-*.svg'):
    if f.name not in {f'project-{i:02d}.svg' for i in range(1,len(p['projects'])+1)}: f.unlink()
readme += [div,img('contributions.svg','GitHub contribution calendar with a hidden smiley face and Found me caption.'),div,'</div>','','## Contact &amp; social links','','<div align="center">']
for slug in ('github','linkedin','website','email'):
    value=p['socials'].get(slug); name=slug.title() if value else ('Website · Soon…' if slug=='website' else '[EMAIL]' if slug=='email' else slug.title()+' · Soon…')
    if slug=='email' and value:
        if '@' not in value or any(c.isspace() for c in value): raise ValueError('Email must be a plain email address')
        url='mailto:'+value
    else: url=safe_url(value)
    body=f'<rect x="4" y="4" width="222" height="44" rx="6" fill="#435b49" stroke="{GOLD}" stroke-opacity=".6"/><text x="115" y="31" text-anchor="middle" font-size="13" font-weight="600" letter-spacing="2" style="fill:{PAPER}">{escape(name.upper())}</text>'
    save(slug+'.svg',svg(230,52,body)); readme.append(img(slug+'.svg',name,180,url))
# Remove retired stats assets from current and previous layouts.
for old in ASSETS.glob('*/stats.svg'): old.unlink()
if (ASSETS/'stats.svg').exists(): (ASSETS/'stats.svg').unlink()
from hashlib import sha256

readme += ['</div>', '']
content = '\n'.join(readme)

for theme in ('dark', 'light'):
    folder = ASSETS / theme
    rendered = folder / 'rendered'
    rendered.mkdir(exist_ok=True)

    for old in rendered.glob('*.svg'):
        old.unlink()

    for asset in folder.glob('*.svg'):
        if asset.name == 'contributions.svg':
            continue

        data = asset.read_bytes()
        version = sha256(data).hexdigest()[:12]

        filename = f'{asset.stem}-{version}.svg'
        (rendered / filename).write_bytes(data)

        content = content.replace(
            f'./assets/{theme}/{asset.name}',
            f'./assets/{theme}/rendered/{filename}'
        )

(ROOT / 'README.md').write_text(
    content,
    encoding='utf-8'
)
