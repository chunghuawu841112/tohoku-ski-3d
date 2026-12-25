"""Read each resort's public status page once and write out/status.json.
A resort that can't be read or parsed keeps its previous entry, with its old time."""
import sys,os,re,json,html,io,datetime as dt,urllib.request
UA='tohoku-ski-3d status reader (+https://github.com/chunghuawu841112/tohoku-ski-3d)'
NOW=dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
STAMP=NOW.strftime('%Y-%m-%dT%H:%M')
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept-Language':'ja'}),timeout=30) as r: return r.read()
def tokens(b):
    s=b.decode('utf-8','replace');s=re.sub(r'(?is)<(script|style|noscript)\b.*?</\1>|<!--.*?-->',' ',s)
    s=html.unescape(re.sub(r'(?s)<[^>]+>','\n',s));return [t for t in (re.sub(r'\s+',' ',x).strip() for x in s.split('\n')) if t]
def stamp(mo,d,h,m):
    y=NOW.year-(1 if int(mo)>NOW.month+6 else 0);return f'{y}-{int(mo):02}-{int(d):02}T{int(h):02}:{m}'
def after(T,k,n=1):
    return next((T[i+n] for i,t in enumerate(T[:-n]) if t==k),None)
def mark(s):
    if re.search('運行中|営業中|[●○〇◯◎]',s): return '運行中'
    if re.search('運行予定|△|▲',s): return '預定運行'
    if '準備' in s: return '準備中'
    if re.search('運休|見合|停止|終了|[×✕✖Ｘ]',s): return '停駛'

def appi():
    T=tokens(get('https://www.appi.co.jp/snow-mountain-resort/info/'));J='\n'.join(T)
    names={'安比ゴンドラ':'L_G','セントラルクワッド':'L_CQ','セントラル第2リフト':'L_C2','セントラル第5リフト':'L_C5','ザイラークワッド':'L_SQ','ビスタクワッド':'L_VQ'}
    a=next(i for i,t in enumerate(T) if 'LIFT OPERATION' in t);L={};H={}
    for i in range(a,min(a+60,len(T))):
        k=names.get(T[i])
        if not k or k in L: continue
        seg=[]
        for t in T[i+1:i+7]:
            if t in names or '運行中' in t: break
            seg.append(t)
        hrs=next((t for t in seg if re.search(r'\d:\d\d',t)),None);st=next((mark(t) for t in seg if mark(t)),None)
        L[k]=st or ('時刻 '+hrs if hrs else '未運行');H[k]=hrs
    raw=get('https://www.appi.co.jp/snow-mountain-resort/info/').decode();q=raw.rfind('LIFT OPERATION');global DBG;DBG=[re.sub(r'\s+',' ',raw[q:q+2600]),T[a:a+30],[t for t in T if 'ゴンドラ' in t or '運行中' in t],T[next(i for i,t in enumerate(T) if 'コースオープン' in t):][:60]]
    if len(L)<5: raise ValueError(('lifts',L,T[a:a+30]))
    if L.get('L_G') in('運行中','預定運行') and re.search(r'安比ゴンドラ[^\n]{0,12}\n?[^\n]{0,12}(観光|遊覧)[^\n]{0,8}(運行中|営業中)',J): L['L_G']='只載觀光，不能帶雪具'
    zh={'L_G':'安比ゴンドラ','L_CQ':'セントラルクワッド','L_C2':'セントラル第2','L_C5':'セントラル第5','L_SQ':'ザイラークワッド','L_VQ':'ビスタクワッド'}
    run=[zh[k]+(f'（{H[k]}）' if H[k] else '') for k in L if L[k]=='運行中'];plan=[zh[k] for k in L if L[k]=='預定運行']
    x=('運行：'+'、'.join(run) if run else '目前沒有載滑雪客的纜車在運行')+'。'
    if plan: x+='預定運行：'+'、'.join(plan)+'。'
    if L.get('L_G','').startswith('只載'): x+=f"安比ゴンドラ只載觀光客（{H['L_G']}），不能帶雪具。"
    g=next((i for i,t in enumerate(T) if 'コースオープン' in t),None);op=[]
    if g:
        areas={'セントラル','西森','ザイラー','セカンド'}
        for i in range(g+1,min(g+260,len(T))):
            if T[i] in '〇○◯●' :
                for t in reversed(T[max(g+1,i-7):i]):
                    if not re.fullmatch(r'[\d.]*\s*(cm)?|\d+:\d\d|[×〇○◯●]',t) and t not in areas: op.append(re.sub(r'\s+','',t));break
        x+=f"開放雪道 {len(op)} 段"+('：'+'、'.join(op) if 0<len(op)<9 else '')+'。'
    m=re.search(r'(\d+)月(\d+)日\s*(\d+):(\d\d)\s*更新',J);dep=re.search(r'積雪\n(\d+)\s*\n?cm',J)
    r=dict(at=stamp(*m.groups()) if m else STAMP,text=x,lifts=L)
    if dep: r['depth']=dep[1]+' cm'
    return r

def tz():
    T=tokens(get('https://www.tazawako-ski.com/'));J='\n'.join(T)
    names={'水沢リフト':'L_MZ','ぎんれい第1リフト':'L_G1','ぎんれい第3リフト':'L_G3','黒森山リフト':'L_KR','ぎんれいクワッドリフト':'L_GQ','かもしかクワッドリフト':'L_KQ'}
    a=next(i for i,t in enumerate(T) if 'リフト運行情報' in t);L={};Z={}
    for i in range(a,min(a+50,len(T))):
        k=names.get(T[i])
        if k and k not in L:
            seg=[]
            for t in T[i+1:i+4]:
                if t in names or 'お知らせ' in t: break
                seg.append(t)
            word=next((mark(t) for t in reversed(seg) if mark(t)),None);L[k]=word or ' '.join(seg)[:12];Z[k]=T[i]
    if len(L)<5: raise ValueError(('lifts',L,T[a:a+30]))
    run=[Z[k] for k in L if L[k]=='運行中']
    x='運行：'+'、'.join(run)+'。' if run else '官網顯示纜車全部準備中，還沒運行。' if set(L.values())=={'準備中'} else '目前沒有纜車在運行。'
    if not run and re.search('オープン延期',J): x+='官網有延後開幕的公告，新日期請看官網。'
    C=['白樺コース','水沢コース','かもしかコース','かもしかジュニアコース','国体コース（上部）','国体コース（下部）','ユートピアコース','駒ケ岳第2コース','駒ケ岳第3コース','ぎんれい第2コース','ぎんれいパラダイス','水沢チャンピオンコース','黒森山コース','かもしか林間コース']
    op=[c.replace('コース','') for c in C if re.search('滑走可|圧雪|オープン|OPEN|[○〇◯●]',after(T,c) or '') and not re.search('不可|準備|クローズ',after(T,c))]
    if op: x+='開放雪道：'+'、'.join(op)+'。'
    m=re.search(r'(\d+)/(\d+)[^\d]{0,8}(\d+):(\d\d)\s*更新',J);dep=re.search(r'積雪\s*(\d+)\s*cm',J)
    r=dict(at=stamp(*m.groups()) if m else STAMP,text=x,lifts=L)
    if dep: r['depth']=dep[1]+' cm'
    return r

# Geto: the base picture draws every lift as stopped and every run as open; overlays change that.
ENDS={'L_G1':((409,256),(1218,993)),'L_P2':((707,694),(1026,932)),'L_P1':((336,676),(995,972)),'L_G2':((878,294),(1239,884)),'L_Q':((1166,348),(1453,836))}
LAB={'A1':(165,496),'A2':(257,497),'A3':(204,422),'A4':(299,263),'A5':(408,497),'A6':(410,209),'B1':(450,355),'B2':(517,355),'B3':(512,240),'C1':(588,355),'C2':(634,355),'C3':(713,355),'C4':(926,400),'C5':(867,400)}
def look(b):
    from PIL import Image
    im=Image.open(io.BytesIO(b));fr=getattr(im,'n_frames',1);im=im.convert('RGBA')
    if im.size!=(1920,1080): return {'k':'?','size':im.size}
    a=im.getchannel('A').point(lambda v:255 if v>20 else 0);bb=a.getbbox()
    if not bb: return {'k':'empty'}
    cover=a.histogram()[255]/1920/1080
    d={'bb':bb,'fr':fr,'cov':round(cover,3)}
    if cover>.8: return dict(d,k='base')
    if bb[0]>1500 and bb[3]<360: return dict(d,k='legend')
    for k,E in ENDS.items():
        px=[im.getpixel(p) for p in E]
        near=abs(bb[0]-E[0][0])<30 and abs(bb[1]-E[0][1])<30 and abs(bb[2]-E[1][0])<30 and abs(bb[3]-E[1][1])<30
        if near and all(p[3]>200 for p in px):
            r,g,bl,_=px[0];s='運行中' if bl>r+60 else '暫停運行' if r>bl+60 else '準備中';return dict(d,k='lift',id=k,s=s,c=px[0][:3])
    hit=[]
    for k,(x,y) in LAB.items():
        X,Y=round((x-1)*1.9216),round((y-69)*1.9216);n=sum(im.getpixel((X+i,Y+j))[3]>235 for i in range(-18,19,4) for j in(-11,-10,10,11))
        if n>=30: hit.append(k)
    if not hit and abs(bb[0]-408)<20 and abs(bb[1]-244)<20 and abs(bb[2]-889)<20: hit=['A6'] # drawn without its badge
    small=im.resize((480,270),Image.NEAREST);R=[p for p in small.getdata() if p[3]>20];n=len(R)
    pink=sum(p[0]>p[2]+40 and p[0]>200 for p in R)/n;grey=sum(max(p[:3])-min(p[:3])<14 and p[0]<215 for p in R)/n;blue=sum(p[2]>p[0]+12 for p in R)/n
    return dict(d,k='run',id=hit,pink=round(pink,2),grey=round(grey,2),blue=round(blue,2),s='closed' if pink>.4 else 'standby' if grey>.4 else 'ungroomed' if blue>.4 else '?')
def geto(cache):
    p=get('https://www.getokogen.com/winter/01trail/operation.cgi').decode('utf-8','replace');seen={};files=[]
    for f in re.findall(r'documents/m_ski/course/([\w.-]+\.(?:gif|png|jpg))',p):
        if f not in files: files.append(f)
    if len(files)<3: raise ValueError(('images',files))
    for f in files:
        seen[f]=cache.get(f) or look(get('https://www.getokogen.com/documents/m_ski/course/'+f))
    cache.clear();cache.update(seen);V=list(seen.values())
    if not any(v['k']=='base' for v in V): raise ValueError('no base')
    L={k:'未運行' for k in ENDS}
    for v in V:
        if v['k']=='lift': L[v['id']]=v['s']
    zh={'L_G1':'第1ゴンドラ','L_G2':'第2ゴンドラ','L_Q':'クワッド','L_P1':'第1ペア','L_P2':'第2ペア'}
    run=[zh[k] for k in zh if L[k]=='運行中'];hold=[zh[k] for k in zh if L[k]=='暫停運行']
    x=('運行：'+'、'.join(run) if run else '目前沒有纜車在運行')+'。'
    if hold: x+='暫停：'+'、'.join(hold)+'。'
    S={i:v['s'] for v in V if v['k']=='run' for i in v['id']}
    if S and '?' not in S.values():
        op=[c+('（沒壓雪）' if S.get(c)=='ungroomed' else '') for c in LAB if S.get(c) in(None,'ungroomed')]
        x+='開放雪道：'+('、'.join(op) if op else '無')+'。'
    return dict(at=STAMP,text=x+'官網沒公布積雪厚度。',lifts=L)

if __name__=='__main__':
    old=json.load(open(sys.argv[1]));cache=json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else {}
    out=dict(old['r']);log={}
    for k,f in dict(appi=appi,tz=tz,geto=lambda:geto(cache)).items():
        try: out[k]=f();log[k]='ok'
        except Exception as e: log[k]=repr(e)[:900]
    print(json.dumps(log,ensure_ascii=False))
    os.makedirs('out',exist_ok=True)
    json.dump(dict(read=STAMP,log=log,dbg=DBG,r=out),open('out/status.json','w'),ensure_ascii=False,indent=1)
    json.dump(cache,open('out/geto-images.json','w'),ensure_ascii=False,indent=1)
