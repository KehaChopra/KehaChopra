"""Draws the language and streak cards. Needs the gh CLI signed in (or GH_TOKEN)."""
import json,os,re,subprocess,urllib.request,datetime as D
USER='KehaChopra'
def q(s): return json.loads(subprocess.run(['gh','api','graphql','-f','query='+s],capture_output=True,text=True,check=True).stdout)['data']['user']
u=q('{user(login:"%s"){createdAt repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{languages(first:20){edges{size node{name color}}}}}}}'%USER)
size,col={}, {}
for r in u['repositories']['nodes']:
    for e in r['languages']['edges']:
        n=e['node']['name']
        if n=='Jupyter Notebook': continue
        size[n]=size.get(n,0)+e['size']; col[n]=e['node']['color'] or '#888888'
tot=sum(size.values()); top=sorted(size.items(),key=lambda x:-x[1])[:6]
today=(D.datetime.now(D.timezone.utc)+D.timedelta(hours=5.5)).date(); days={}
def graph(y):
    """The same contribution graph visitors see on the profile, private work included once the owner shares it."""
    url=f'https://github.com/users/{USER}/contributions?from={y}-01-01&to={y}-12-31'
    page=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'profile-stats'}),timeout=20).read().decode()
    cells={}
    for td in re.findall(r'<td[^>]*data-date[^>]*>',page):
        cells[re.search(r'\bid="([^"]+)"',td)[1]]=D.date.fromisoformat(re.search(r'data-date="([^"]+)"',td)[1])
    out={}
    for i,n in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution',page):
        out[cells[i]]=0 if n=='No' else int(n.replace(',',''))
    head=int(re.search(r'([\d,]+)\s+contributions?\s+in\s+%d'%y,page)[1].replace(',',''))
    if sum(out.values())!=head: raise ValueError(f'{y}: days add up to {sum(out.values())}, page says {head}')
    return out
try:
    for y in range(int(u['createdAt'][:4]),today.year+1):
        days.update({d:n for d,n in graph(y).items() if d<=today})
    print('source: profile graph')
except Exception as e:
    print('source: API, because',repr(e)); days={}
    for y in range(int(u['createdAt'][:4]),today.year+1):
        c=q('{user(login:"%s"){contributionsCollection(from:"%d-01-01T00:00:00Z",to:"%d-12-31T23:59:59Z"){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'%(USER,y,y))
        for w in c['contributionsCollection']['contributionCalendar']['weeks']:
            for d in w['contributionDays']:
                dt=D.date.fromisoformat(d['date'])
                if dt<=today: days[dt]=d['contributionCount']
total=sum(days.values()); one=D.timedelta(1)
best=(0,None,None); run=0
for d in sorted(days):
    run=run+1 if days[d] else 0
    if run>best[0]: best=(run,d-one*(run-1),d)
end=today if days.get(today) else today-one; cur=0
while days.get(end-one*cur): cur+=1
f=lambda d:f'{d:%b} {d.day}'
span=lambda a,b:f(a) if a==b else f'{f(a)} - {f(b)}'
S="font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"
def draw(name,bg,line,ink,grey,acc):
    t=lambda x,y,s,z,c,w=400,a='start':f'<text x="{x}" y="{y}" font-size="{z}" font-weight="{w}" fill="{c}" text-anchor="{a}" style="{S}">{s}</text>'
    def save(n,label,b): open(f'assets/{n}-{name}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 220" width="430" height="220" role="img" aria-label="{label}"><rect x=".5" y=".5" width="429" height="219" rx="10" fill="{bg}" stroke="{line}"/>{b}</svg>')
    b=t(28,44,'Most used languages',20,acc,700)+'<clipPath id="r"><rect x="28" y="66" width="374" height="10" rx="5"/></clipPath><g clip-path="url(#r)">'; x=28; s=sum(v for _,v in top)
    for n,v in top: w=374*v/s; b+=f'<rect x="{x:.2f}" y="66" width="{w+.4:.2f}" height="10" fill="{col[n]}"/>'; x+=w
    b+='</g>'
    for i,(n,v) in enumerate(top):
        X,Y=28+(i//3)*198,112+(i%3)*34; b+=f'<circle cx="{X+6}" cy="{Y-5}" r="6" fill="{col[n]}"/>'+t(X+22,Y,f'{n} {100*v/tot:.1f}%',15,ink)
    save('languages','Most used languages: '+', '.join(f'{n} {100*v/tot:.1f}%' for n,v in top),b)
    b=f'<path d="M144 44V176M286 44V176" stroke="{line}"/>'
    since=D.date.fromisoformat(u['createdAt'][:10])
    b+=t(73,106,total,30,ink,700,'middle')+t(73,138,'Contributions',14,ink,400,'middle')+t(73,160,f'since {since:%b %Y}',12,grey,400,'middle')
    b+=f'<circle cx="215" cy="95" r="38" fill="none" stroke="{acc}" stroke-width="5"/>'+t(215,105,cur,30,ink,700,'middle')+t(215,158,'Current streak',14,acc,700,'middle')+t(215,178,'days',12,grey,400,'middle')
    b+=t(357,106,best[0],30,ink,700,'middle')+t(357,138,'Longest streak',14,ink,400,'middle')+t(357,160,span(best[1],best[2]) if best[0] else '',12,grey,400,'middle')
    save('streak',f'{total} contributions, current streak {cur} days, longest streak {best[0]} days',b)
# Merged pull requests. The daily run may not see private repos, so keep the highest count seen.
seen=q('{user(login:"%s"){pullRequests(states:MERGED){totalCount}}}'%USER)['pullRequests']['totalCount']
last=json.load(open('stats.json'))['mergedPRs'] if os.path.exists('stats.json') else 0
merged=max(seen,last); json.dump({'mergedPRs':merged},open('stats.json','w'))
M="font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
def c(s): return f'<tspan fill="@ACC">{s}</tspan>'
q=lambda s:c('"'+s+'"')
lines=[c('@Composable'),c('fun')+' Keha() {','  Profile(','    name = '+q('Keha Chopra')+',','    studies = '+q('Computer Engineering, Thapar Institute')+',','    builds = '+q('Apps and websites')+',','    with = listOf('+', '.join(map(q,['Kotlin','Compose','React','Node.js']))+'),','    wins = listOf('+q('2nd at BIOS 2026')+', '+q('Snapdragon finalist')+'),','    mergedPRs = '+c(merged)+',','    next = '+q('Open source'),'  )','}']
plain=[re.sub('<[^>]+>','',l) for l in lines]
H=70+len(lines)*30+22
b=f'<rect x=".5" y=".5" width="879" height="{H-1}" rx="12" fill="@BG" stroke="@LINE"/><text x="36" y="42" font-size="14" fill="@GREY" style="{M}">Keha.kt</text>'
clock=.2
for i,l in enumerate(lines):
    y=80+i*30; n=len(plain[i]); dur=max(.12,n*.016)
    b+=f'<text x="58" y="{y}" font-size="14" fill="@GREY" text-anchor="end" style="{M}">{i+1}</text><clipPath id="c{i}"><rect class="w" x="78" y="{y-20}" width="790" height="28" style="animation-duration:{dur:.2f}s;animation-delay:{clock:.2f}s;animation-timing-function:steps({max(n,1)})"/></clipPath><g clip-path="url(#c{i})"><text x="82" y="{y}" font-size="17" fill="@INK" xml:space="preserve" style="{M}">{l}</text></g>'
    clock+=dur
b+=f'<rect class="k" x="98" y="{80+(len(lines)-1)*30-15}" width="9" height="19" fill="@ACC" style="animation-delay:{clock:.2f}s"/>'
css='@keyframes w{from{width:0}}@keyframes k{0%,49%{opacity:1}50%,100%{opacity:0}}.w{animation:w linear both}.k{opacity:0;animation:k 1.1s infinite}@media (prefers-reduced-motion:reduce){.w,.k{animation:none}.k{opacity:1}}'
A=f"Kotlin code: Keha Chopra studies Computer Engineering at Thapar Institute, builds apps and websites, 2nd at BIOS 2026, Snapdragon finalist, {merged} merged pull requests, next open source"
hero=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {H}" width="880" height="{H}" role="img" aria-label="{A}"><style>{css}</style>{b}</svg>'
for n,v in {'light':('#FFFFFF','#1B1B1F','#5C5F66','#7F52FF','#D9DBE0'),'dark':('#0D1117','#E6EDF3','#9198A1','#B599FF','#30363D')}.items():
    h=hero
    for k,x in zip(('@BG','@INK','@GREY','@ACC','@LINE'),v): h=h.replace(k,x)
    open(f'assets/hero-{n}.svg','w').write(h)
draw('light','#FFFFFF','#D9DBE0','#1B1B1F','#5C5F66','#7F52FF'); draw('dark','#0D1117','#30363D','#E6EDF3','#9198A1','#B599FF')
print("merged seen",seen,"shown",merged); print(total,cur,best,[(n,round(100*v/tot,1)) for n,v in top])
# GitHub caches images by file name, so a changed image gets a new name and the README points to it.
import glob,hashlib,shutil
readme=open('README.md').read()
before=set(re.findall(r'assets/[\w-]+\.svg',readme))  # kept for one more update, for pages GitHub still has cached
for n in ('hero','languages','streak'):
    for theme in ('light','dark'):
        p=f'assets/{n}-{theme}'; new=f"{p}-{hashlib.sha256(open(p+'.svg','rb').read()).hexdigest()[:8]}.svg"
        shutil.copy(p+'.svg',new); before.add(p+'.svg')  # the plain name always works too
        readme=re.sub(re.escape(p)+r'(?:-[0-9a-f]{8})?\.svg(?:\?v=\w+)?',new,readme)
open('README.md','w').write(readme)
after=set(re.findall(r'assets/[\w-]+\.svg',readme))
for f in glob.glob('assets/*.svg'):
    if f not in before|after: os.remove(f)
