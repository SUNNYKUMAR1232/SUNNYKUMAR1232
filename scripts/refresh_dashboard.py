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
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="820" viewBox="0 0 1100 820" role="img"><title>Sunny Kumar | Engineering Control Room</title><defs><linearGradient id="hero" x2="1" y2="1"><stop stop-color="#101d31"/><stop offset="1" stop-color="#1b1630"/></linearGradient><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#8297c5" opacity=".075"/></pattern></defs>']
    def rect(x,y,w,h,f='#111827',stroke='#253047',r=12): s.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{stroke}"/>')
    def txt(x,y,t,size=13,c='#dce6f6',weight=400,anchor='start',mono=False):
        font='DejaVu Sans Mono,monospace' if mono else 'DejaVu Sans,Arial,sans-serif'
        s.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{c}">{html.escape(str(t))}</text>')
    def dot(x,y,c): s.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{c}"/>')
    def line(x,y,x2,y2): s.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="#24324a"/>')
    def count(v): return '—' if v is None else str(v)
    cyan='#39e7d0';muted='#8799b5';violet='#a78bfa';white='#edf4ff'
    rect(1,1,1098,818,'#090e19','#273349',18)
    rect(20,20,1060,184,'url(#hero)','#28364d',13);rect(21,21,1058,182,'url(#grid)','none')
    rect(40,36,36,36,'#153e40','#286565',9);txt(58,60,'>_',17,cyan,700,'middle',True)
    txt(88,50,'SUNNY / SYSTEMS',12,white,700,mono=True);txt(88,66,'PERSONAL ENGINEERING CONSOLE',10,muted,mono=True)
    dot(814,51,cyan);txt(826,55,'PUBLIC TELEMETRY',11,cyan,700,mono=True);txt(1057,72,'SNAPSHOT / v3',10,muted,anchor='end',mono=True)
    txt(42,123,'Sunny Kumar',44,white,700);txt(44,151,'BACKEND  /  FULL-STACK  /  APPLIED AI',16,cyan,700,mono=True)
    txt(44,179,'NIT Rourkela · B.Tech 2026  /  Build. Measure. Improve.',13,muted)
    line(725,89,725,181);txt(748,106,'ENGINEERING FOCUS',10,muted,700,mono=True)
    for y,label,c in [(129,'Scalable APIs',cyan),(150,'AI / RAG systems',violet),(171,'Developer infrastructure','#fbbf24')]: dot(751,y-4,c);txt(765,y,label,13,white,600)
    txt(20,234,'01 / OVERVIEW',12,muted,700,mono=True);txt(1080,234,d['updated'],11,muted,anchor='end',mono=True)
    repos=d['repos'];user=d['user'];p=d['probe'];days=d['days']
    pc='#34d399' if p['label']=='REACHABLE' else '#fbbf24' if p['label'] in ('UNAVAILABLE','NOT CHECKED') else '#fb7185'
    cards=[('PUBLIC REPOS',count(user.get('public_repos')),'GitHub account',cyan),('FOLLOWERS',count(user.get('followers')),'GitHub account',violet),('TRACKED STARS',count(sum(r.get('stargazers_count',0) for r in repos.values()) if len(repos)==len(PROJECTS) else None),'4 selected projects','#fbbf24'),('HTTP PROBE',count(p.get('code')),'Convertara · '+p['label'],pc)]
    for i,(label,val,sub,c) in enumerate(cards):
        x=20+i*270;rect(x,246,250,104,'#101827');rect(x+14,260,4,16,c,c,2);txt(x+25,272,label,11,muted,700,mono=True);txt(x+16,311,val,29,c,700,mono=True);txt(x+16,334,sub,11,muted)
    rect(20,370,690,246);rect(730,370,350,246)
    txt(39,396,'02 / CONTRIBUTIONS',12,white,700,mono=True);txt(691,396,'LAST 30 DAYS',10,muted,anchor='end',mono=True)
    txt(39,429,f'{sum(v["contributionCount"] for v in days)} contributions' if days else 'Activity data pending',24,cyan,700)
    for y in (465,515,565): line(40,y,690,y)
    if days:
        m=max(1,max(v['contributionCount'] for v in days));gap=650/len(days)
        for i,v in enumerate(days):
            n=v['contributionCount'];h=max(3,n/m*100) if n else 2;rect(round(42+i*gap,1),round(565-h,1),round(max(2,gap-5),1),round(h,1),cyan if n else '#28374e','none',2)
        txt(40,585,days[0]['date'][5:],11,muted,mono=True);txt(690,585,days[-1]['date'][5:],11,muted,anchor='end',mono=True)
    else:
        rect(166,481,397,53,'#0b1220');txt(365,503,'AWAITING CONTRIBUTION SYNC',12,muted,700,'middle',True);txt(365,521,'No invented activity values',11,muted,anchor='middle')
    txt(750,396,'03 / ENDPOINT PROBE',12,white,700,mono=True);txt(750,424,'Convertara',20,white,700);txt(750,444,'Public HTTP check',12,muted)
    dot(754,470,pc);txt(768,474,p['label'],13,pc,700,mono=True);line(750,486,1060,486)
    txt(750,509,'HTTP STATUS',11,muted,mono=True);txt(1060,509,count(p.get('code')),14,white,700,'end',True)
    txt(750,534,'RESPONSE TIME',11,muted,mono=True);txt(1060,534,str(p['ms'])+' ms' if p.get('ms') is not None else '—',14,white,700,'end',True)
    line(750,548,1060,548);txt(750,570,'Refresh: hourly schedule',11,muted);txt(750,589,'Reachability only · not uptime SLA',11,muted)
    rect(20,635,1060,159);txt(39,660,'04 / PROJECT REGISTRY',12,white,700,mono=True);txt(1059,660,'PUBLIC REPOSITORIES',10,muted,anchor='end',mono=True)
    for x,label in [(40,'REPOSITORY'),(525,'DOMAIN'),(709,'STARS'),(802,'OPEN*'),(1057,'LAST PUSH')]:txt(x,679,label,10,muted,700,'end' if x==1057 else 'start',True)
    for i,(name,domain,c) in enumerate(PROJECTS):
        y=700+i*25;line(39,y-13,1060,y-13);dot(44,y-4,c);txt(56,y,name,12,white,600);txt(525,y,domain,11,c,mono=True);r=repos.get(name,{});txt(709,y,count(r.get('stargazers_count')),12,white,mono=True);txt(802,y,count(r.get('open_issues_count')),12,white,mono=True);txt(1057,y,(r.get('pushed_at') or '—')[:10],11,muted,anchor='end',mono=True)
    txt(21,810,'* Open issues + pull requests / Cached snapshots, not live streaming',10,muted,mono=True);txt(1078,810,'GITHUB API + HTTP',10,muted,anchor='end',mono=True)
    s.append('</svg>')
    return '\n'.join(s)+'\n'

if __name__=='__main__':
    (ROOT/'assets').mkdir(exist_ok=True)
    (ROOT/'assets'/'control-room.svg').write_text(render(collect()),encoding='utf-8')
