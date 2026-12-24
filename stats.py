"""Draws the language and streak cards. Needs the gh CLI signed in (or GH_TOKEN)."""
import json,subprocess,datetime as D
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
draw('light','#FFFFFF','#D9DBE0','#1B1B1F','#5C5F66','#7F52FF'); draw('dark','#0D1117','#30363D','#E6EDF3','#9198A1','#B599FF')
print(total,cur,best,[(n,round(100*v/tot,1)) for n,v in top])
