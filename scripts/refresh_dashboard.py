#!/usr/bin/env python3
import datetime as dt
import re
import json
import os
from pathlib import Path
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
OWNER = 'SUNNYKUMAR1232'
PROJECTS = [('Convertara','MEDIA ENGINE','#38bdf8'),('The-Lenny-Growth-Assistant','AI / RAG','#a78bfa'),('Redis-Clone','SYSTEMS','#fbbf24'),('Auth','IDENTITY API','#34d399')]
TOKEN = os.environ.get('GH_TOKEN','')
URL = 'https://convertara.onrender.com/'

def request(url, body=None):
    headers={'User-Agent':'sunny-profile-monitor/1.0','Accept':'application/vnd.github+json'}
    if TOKEN: headers['Authorization']='Bearer '+TOKEN
    if body is not None: headers['Content-Type']='application/json'
    with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,headers=headers),timeout=15) as response:
        return json.load(response)

def collect():
    now=dt.datetime.now(dt.timezone.utc)
    data={'updated':now.strftime('%d %b %Y · %H:%M UTC'),'user':{},'repos':{},'days':[],'probe':{'label':'UNAVAILABLE','ms':None,'code':None}}
    try: data['user']=request('https://api.github.com/users/'+OWNER)
    except Exception as e: print('User metrics unavailable:',e)
    for name,*_ in PROJECTS:
        try: data['repos'][name]=request(f'https://api.github.com/repos/{OWNER}/{name}')
        except Exception as e: print(name,e)
    if TOKEN:
        start=now-dt.timedelta(days=29)
        q='query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}'
        try:
            r=request('https://api.github.com/graphql',{'query':q,'variables':{'login':OWNER,'from':start.replace(hour=0,minute=0,second=0,microsecond=0).isoformat(),'to':now.isoformat()}})
            data['days']=[d for w in r['data']['user']['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays'] if start.date().isoformat()<=d['date']<=now.date().isoformat()]
        except Exception as e: print('Contribution metrics unavailable:',e)
    t=time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'sunny-profile-monitor/1.0'}),timeout=25) as r:
            data['probe']={'label':'REACHABLE' if 200<=r.status<400 else 'HTTP ERROR','code':r.status,'ms':round((time.monotonic()-t)*1000)}
    except urllib.error.HTTPError as e: data['probe']={'label':'HTTP ERROR','code':e.code,'ms':round((time.monotonic()-t)*1000)}
    except Exception as e: print('HTTP probe:',e);data['probe']['label']='NO RESPONSE'
    return data

def render(d):
    u=d['user']; days=d['days']; p=d['probe']
    def n(v): return '—' if v is None else str(v)
    status={'REACHABLE':'Reachable','HTTP ERROR':'HTTP error','NO RESPONSE':'No response','UNAVAILABLE':'Unavailable'}.get(p['label'],'Not checked')
    latency=str(p['ms'])+' ms' if p.get('ms') is not None else '—'
    activity=n(sum(a['contributionCount'] for a in days) if days else None)
    lines=[
        '| Public repos | Contributions · 30d | Followers |',
        '| :---: | :---: | :---: |',
        f"| **{n(u.get('public_repos'))}** | **{activity}** | **{n(u.get('followers'))}** |",''
    ]
    if days:
        # Render an actual data-derived chart as text, not an image.
        chars='▁▂▃▄▅▆▇█'; peak=max(1,max(a['contributionCount'] for a in days))
        spark=''.join('·' if not a['contributionCount'] else chars[min(7,(a['contributionCount']*7)//peak)] for a in days)
        lines.extend([f"Daily activity · <code>{spark}</code> · {days[0]['date'][5:]} → {days[-1]['date'][5:]}",''])
    lines.extend([
        f"**[Convertara]({URL})** · {status} · HTTP \x60{n(p.get('code'))}\x60 · \x60{latency}\x60",'',
        f"<sub>Last checked: {d['updated']}</sub>",'',
        '<details>','<summary>Repository monitor · 4 projects</summary>','',
        '| Repository | Last push (UTC) | Stars | Open issues + PRs |',
        '| :--- | :---: | ---: | ---: |'
    ])
    labels={'Convertara':'Convertara','The-Lenny-Growth-Assistant':'Lenny Growth Assistant','Redis-Clone':'Redis Clone','Auth':'Auth'}
    for name,*_ in PROJECTS:
        r=d['repos'].get(name,{})
        lines.append(f"| [{labels[name]}](https://github.com/{OWNER}/{name}) | {(r.get('pushed_at') or '—')[:10]} | {n(r.get('stargazers_count'))} | {n(r.get('open_issues_count'))} |")
    lines.extend(['','</details>'])
    return '\n'.join(lines)

if __name__=='__main__':
    path=ROOT/'README.md'
    original=path.read_text(encoding='utf-8')
    start='<!-- TELEMETRY:START -->'
    end='<!-- TELEMETRY:END -->'
    if original.count(start)!=1 or original.count(end)!=1 or original.index(start)>original.index(end):
        raise SystemExit('Expected exactly one ordered telemetry marker pair')
    before, rest=original.split(start,1)
    _, after=rest.split(end,1)
    updated=before+start+'\n'+render(collect())+'\n'+end+after
    path.write_text(updated,encoding='utf-8')
