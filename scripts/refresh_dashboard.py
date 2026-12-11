#!/usr/bin/env python3
import datetime as dt
import html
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
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="292" viewBox="0 0 840 292" role="img"><title>Public engineering activity and endpoint monitoring</title>']
    def box(x,y,w,h,fill='#161b22',stroke='#30363d',r=8):
        s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')
    def text(x,y,value,size=13,color='#e6edf3',weight=400,anchor='start'):
        s.append(f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(str(value))}</text>')
    def line(x,y,x2,y2):
        s.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="#30363d"/>')
    def num(v): return '—' if v is None else str(v)
    muted='#9da7b3'; green='#b6f36b'; white='#e6edf3'; blue='#79c0ff'
    box(.5,.5,839,291,'#0d1117','#30363d',12)
    text(18,25,'ACTIVITY / PUBLIC SIGNALS',11,muted,700)
    text(822,25,d['updated'],10,muted,400,'end')
    u=d['user'];r=d['repos'];days=d['days'];p=d['probe']
    for x,label,value,color in [(16,'Repositories',num(u.get('public_repos')),white),(220,'Followers',num(u.get('followers')),white),(424,'Contributions / 30d',num(sum(a['contributionCount'] for a in days) if days else None),green),(628,'Endpoint latency',str(p['ms'])+' ms' if p.get('ms') is not None else '—',blue)]:
        box(x,39,196,75);text(x+12,60,label,12,muted);text(x+12,94,value,26,color,700)
    box(16,126,504,146);box(532,126,292,146)
    text(30,148,'Contribution history',13,white,700)
    text(506,148,'Last 30 days',10,muted,400,'end')
    if days:
        peak=max(1,max(a['contributionCount'] for a in days));gap=474/len(days)
        for y in (174,207,240): line(30,y,506,y)
        for i,a in enumerate(days):
            n=a['contributionCount'];h=max(3,n/peak*65)
            box(round(31+i*gap,1),round(240-h,1),round(max(2,gap-4),1),round(h,1),green if n else '#30363d','none',2)
        text(30,259,days[0]['date'][5:],10,muted);text(506,259,days[-1]['date'][5:],10,muted,400,'end')
    else:
        text(30,190,'Contribution data unavailable',14,muted);text(30,210,'See GitHub’s native contribution history below.',11,muted)
    text(546,148,'Convertara / HTTP probe',13,white,700)
    status=p['label'];color=green if status=='REACHABLE' else '#d29922' if status in ('UNAVAILABLE','NOT CHECKED') else '#ff7b72'
    s.append(f'<circle cx="552" cy="171" r="4" fill="{color}"/>')
    text(565,176,status,12,color,700)
    line(546,188,810,188)
    text(546,210,'HTTP status',12,muted);text(810,210,num(p.get('code')),13,white,700,'end')
    text(546,233,'Response time',12,muted);text(810,233,str(p['ms'])+' ms' if p.get('ms') is not None else '—',13,white,700,'end')
    text(546,259,'Point-in-time check · not an uptime SLA',10,muted)
    s.append('</svg>')
    return '\n'.join(s)+'\n'

if __name__=='__main__':
    (ROOT/'assets').mkdir(exist_ok=True)
    (ROOT/'assets'/'control-room.svg').write_text(render(collect()),encoding='utf-8')
