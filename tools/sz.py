"""Shizukuishi: open the public status page in an ordinary browser, wait our turn in the site's queue, read it once.
If the queue is too long, or anything but the queue and the page shows up, give up and keep the previous entry."""
import sys,re,json
from playwright.sync_api import sync_playwright
U='https://www.princehotels.co.jp/ski/shizukuishi/winter/coursemap/'
JS=r"""()=>{const out={lifts:[],runs:[]};
for(const a of document.querySelectorAll('a[href^="#course-cont"],a[href^="#lift-cont"]')){const p=[...a.querySelectorAll('p')];
 (a.getAttribute('href').startsWith('#lift')?out.lifts:out.runs).push({t:a.textContent.replace(/\s+/g,' ').trim(),html:p.slice(0,3).map(e=>e.outerHTML.replace(/\s+/g,' ')).join('')})}
out.text=document.body.innerText;out.legend=[...document.querySelectorAll('p')].filter(e=>/(滑走可否|運行状況)\s*：/.test(e.textContent)).map(e=>e.outerHTML.replace(/\s+/g,' '));return out}"""
def read(wait):
    with sync_playwright() as p:
        c=p.chromium.launch_persistent_context('/tmp/sz-profile',headless=True,locale='ja-JP',viewport=dict(width=1200,height=900))
        try:
            g=c.new_page();g.goto(U,timeout=60000)
            try: g.wait_for_selector('a[href^="#lift-cont"]',state='attached',timeout=wait*1000)
            except Exception: raise RuntimeError('not reached: '+' | '.join((f.evaluate('document.body?document.body.innerText:""') or '')[:160].replace('\n',' ') for f in g.frames)[:500])
            return g.evaluate(JS)
        finally: c.close()
if __name__=='__main__':
    f=sys.argv[1];d=json.load(open(f))
    try:
        r=read(int(sys.argv[2]));d['log']['sz']='raw';d['szraw']=dict(legend=r['legend'],lifts=r['lifts'],runs=r['runs'][:4],snow=re.findall(r'積雪量[\s\S]{0,60}',r['text'])[:1])
    except Exception as e: d['log']['sz']=repr(e)[:600]
    print(d['log']['sz']);json.dump(d,open(f,'w'),ensure_ascii=False,indent=1)
