"""Shizukuishi: open the public status page in an ordinary browser, wait our turn in the site's queue, read it once.
If the queue is too long, or anything but the queue and the page shows up, give up and keep the previous entry."""
import sys,re,json,unicodedata,datetime as dt
U='https://www.princehotels.co.jp/ski/shizukuishi/winter/coursemap/'
JS=r"""()=>{const out={lifts:[],runs:[]};
for(const a of document.querySelectorAll('a[href^="#course-cont"],a[href^="#lift-cont"]')){if(!a.querySelector('p.status'))continue;const p=[...a.querySelectorAll('p')];
 (a.getAttribute('href').startsWith('#lift')?out.lifts:out.runs).push({t:a.textContent.replace(/\s+/g,' ').trim(),html:p.slice(0,3).map(e=>e.outerHTML.replace(/\s+/g,' ')).join('')})}
out.text=document.body.innerText;out.legend=[...document.querySelectorAll('p')].filter(e=>/(滑走可否|運行状況)\s*：/.test(e.textContent)).map(e=>e.outerHTML.replace(/\s+/g,' '));return out}"""
def read(wait):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        c=p.chromium.launch_persistent_context('/tmp/sz-profile',headless=True,locale='ja-JP',viewport=dict(width=1200,height=900))
        try:
            g=c.new_page();g.goto(U,timeout=60000)
            try: g.wait_for_selector('a[href^="#lift-cont"]',state='attached',timeout=wait*1000)
            except Exception: raise RuntimeError('not reached: '+' | '.join((f.evaluate('document.body?document.body.innerText:""') or '')[:160].replace('\n',' ') for f in g.frames)[:500])
            return g.evaluate(JS)
        finally: c.close()
def state(html):
    m=re.search(r'class="status">\s*<img src="[^"]*ski_status_(open|part|close)',html);return m and m[1]
def clock(t):
    def f(m): h=int(m[1])+(12 if m[3]=='P' and m[1]!='12' else 0);return f'{h}:{m[2]}'
    m=re.search(r'営業時間 ?(\d+:\d\d ?[AP])\D*?(\d+:\d\d ?[AP])',t.replace('.M',''));return '–'.join(re.sub(r'(\d+):(\d\d) ?([AP])',f,x) for x in m.groups()) if m else ''
def entry(r,now=None):
    now=now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)));N=lambda x:unicodedata.normalize('NFKC',x).strip();L={};R={};H={}
    for x in r['lifts']:
        t=N(x['t']);k=t[0];st=state(x['html'])
        if k not in 'REBCDA' or not st: raise ValueError(('lift',x))
        H[k]=clock(t);L['L_'+k]={'open':'運行中'+(f'，今天 {H[k]}' if H[k] else ''),'part':'準備中','close':'停駛'}[st]
    for x in r['runs']:
        k=N(x['t'])[:2].lower();st=state(x['html'])
        if not re.fullmatch('[a-e][1-5]',k) or not st: raise ValueError(('run',x))
        R[k]={'open':['open',''],'part':['part','官網沒寫是哪一段'],'close':['closed','']}[st]
    if len(L)!=6 or len(R)<18: raise ValueError(('count',len(L),len(R)))
    zh=dict(R='ロープウェー',E='E 高速リフト',B='B 初級リフト',C='C サンシャイン',D='D パラダイス',A='A プリンス')
    on=[zh[k[2]]+(f'（{H[k[2]]}）' if H[k[2]] else '') for k in L if L[k].startswith('運行')];n=sum(v[0]!='closed' for v in R.values())
    x=('運行：'+'、'.join(on) if on else '目前沒有纜車在運行')+f'。開放雪道 {n} 條。'
    if L['L_R'].startswith('運行') and R['a1'][0]=='closed' and R['a3'][0]=='closed': x+='沒有雪道能滑回飯店，下山要搭ロープウェー。'
    if now.hour<8: x+='這是早上 8 點前讀的，官網可能還是前一天的狀況。'
    o=dict(at=now.strftime('%Y-%m-%dT%H:%M'),text=x,lifts=L,runs=R);m=re.search(r'山頂 ?(\d+) ?cm',N(r['text']))
    if m: o['depth']=f'山頂 {m[1]} cm'
    return o
if __name__=='__main__':
    f=sys.argv[1];d=json.load(open(f));d.pop('szraw',None)
    try: d['r']['sz']=entry(read(int(sys.argv[2])));d['log']['sz']='ok'
    except Exception as e: d['log']['sz']=repr(e)[:600]
    print(d['log']['sz']);json.dump(d,open(f,'w'),ensure_ascii=False,indent=1)
