"""Read each resort's public status page once and write out/status.json.
A resort that can't be read or parsed keeps its previous entry, with its old time."""
import sys,os,re,unicodedata,json,html,io,datetime as dt,urllib.request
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

def merge(parts):
    # parts: [(segment label, 'open'|'ungroomed'|'closed')] of one run -> [state, detail]
    on=[(n,q) for n,q in parts if q in('open','ungroomed')]
    if not on: return ['closed','']
    raw='沒壓雪' if all(q=='ungroomed' for _,q in on) else ''
    if len(on)==len(parts): return ['open',raw]
    return ['part','只開'+'、'.join(n for n,_ in on if n)+('，'+raw if raw else '')]
APPI=[('ハヤブサ','hay'),('オオタカ','ota'),('カケス','kake'),('カッコウ','kakk'),('キツツキ','kit'),('ヤマバト','yama'),('カルガモ','karu'),('白樺','shira'),('イヌワシ','inu'),('ヤマガラ','gara'),('セキレイ','sek'),('ザイラーロング','sl'),('第1ザイラーA','s1a'),('第1ザイラーB','s1b'),('第1ザイラーC','s1c'),('第2ザイラーA','s2a'),('第2ザイラーB','s2b'),('第2ザイラーC','s2c'),('セカンド第1','se1'),('セカンド第2','se2'),('セカンド第3','se3')]
def appi():
    B=get('https://www.appi.co.jp/snow-mountain-resort/info/');RAW=re.sub(r'(?s)<!--.*?-->','',B.decode('utf-8','replace'));T=tokens(B);J='\n'.join(T)
    names={'安比ゴンドラ':'L_G','セントラルクワッド':'L_CQ','セントラル第2リフト':'L_C2','セントラル第5リフト':'L_C5','ザイラークワッド':'L_SQ','ビスタクワッド':'L_VQ'}
    q=RAW[RAW.rindex('LIFT OPERATION'):];leg=dict(re.findall(r'<li><span class="([\w-]+)">[^<]*</span>\s*([^<\s]+)',q));L={};H={}
    for li in re.findall(r'(?s)<li>\s*(<div>.*?)</li>',q[:q.index('lift-status')]):
        n=tokens(li.encode());k=names.get(n[0]) if n else None
        if not k: continue
        H[k]=next((t for t in n if re.search(r'\d:\d\d',t)),None);c=re.search(r'<span class="([\w-]+)"',li)
        L[k]=(mark(leg.get(c[1],'')) or '請看官網') if c else '時刻 '+H[k] if H[k] else '未運行'
    if len(L)<5: raise ValueError(('lifts',L,leg,q[:500]))
    if L.get('L_G') in('運行中','預定運行') and re.search(r'安比ゴンドラ[^\n]{0,12}\n?[^\n]{0,12}(観光|遊覧)[^\n]{0,8}(運行中|営業中)',J): L['L_G']='只載觀光，不能帶雪具'
    zh={'L_G':'安比ゴンドラ','L_CQ':'セントラルクワッド','L_C2':'セントラル第2','L_C5':'セントラル第5','L_SQ':'ザイラークワッド','L_VQ':'ビスタクワッド'}
    run=[zh[k]+(f'（{H[k]}）' if H[k] else '') for k in L if L[k]=='運行中'];plan=[zh[k] for k in L if L[k]=='預定運行']
    x=('運行：'+'、'.join(run) if run else '目前沒有載滑雪客的纜車在運行')+'。'
    if plan: x+='預定運行：'+'、'.join(plan)+'。'
    if L.get('L_G','').startswith('只載'): x+=f"安比ゴンドラ只載觀光客（{H['L_G']}），不能帶雪具。"
    g=next(i for i,t in enumerate(T) if 'コースオープン' in t);seg={};G=T[g+1:g+300]
    for i,t in enumerate(G):
        t=re.sub(r'\s+','',unicodedata.normalize('NFKC',t));hit=next((x for x in APPI if t.startswith(x[0])),None)
        if not hit or '連絡' in t or len(t)>20: continue
        w=next((u for u in G[i+1:i+5] if re.fullmatch('[〇○◯●△×✕]',u)),None)
        if w: seg.setdefault(hit[1],[]).append((t[len(hit[0]):].strip('()（）'),'closed' if w in '×✕' else 'open'))
    R={k:merge(v) for k,v in seg.items()}
    if len(R)<10: raise ValueError(('runs',R,G[:40]))
    x+=f"開放雪道 {sum(v[0]!='closed' for v in R.values())} 條。"
    m=re.search(r'(\d+)月(\d+)日\s*(\d+):(\d\d)\s*更新',J);dep=re.search(r'積雪\n(\d+)\s*\n?cm',J)
    r=dict(at=stamp(*m.groups()) if m else STAMP,text=x,lifts=L,runs=R)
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
    C={'白樺コース':'shira','水沢コース':'mizu','かもしかコース':'kamo','かもしかジュニアコース':'jr','国体コース（上部）':'koku 上部','国体コース（下部）':'koku 下部','ユートピアコース':'uto','駒ケ岳第2コース':'k2','駒ケ岳第3コース':'k3','ぎんれい第2コース':'g2','ぎんれいパラダイス':'para','水沢チャンピオンコース':'champ','黒森山コース':'kuro','かもしか林間コース':'rin'}
    seg={}
    for n,k in C.items():
        w=after(T,n)
        if w is None: continue
        no=re.search('不可|準備|クローズ|CLOSE|閉鎖|[×✕✖]',w);yes=re.search('滑走可|圧雪|オープン|OPEN|[○〇◯●]',w)
        if not no and not yes: print('unknown course word:',n,w);continue
        k,_,part=k.partition(' ');seg.setdefault(k,[]).append((part,'closed' if no else 'ungroomed' if re.search('非圧雪|未圧雪',w) else 'open'))
    R={k:merge(v) for k,v in seg.items()};n=sum(v[0]!='closed' for v in R.values())
    if n: x+=f'開放雪道 {n} 條。'
    m=re.search(r'(\d+)/(\d+)[^\d]{0,8}(\d+):(\d\d)\s*更新',J);dep=re.search(r'積雪\s*(\d+)\s*cm',J)
    r=dict(at=stamp(*m.groups()) if m else STAMP,text=x,lifts=L,runs=R)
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
    seg={}
    for v in V:
        if v['k']=='run':
            for i in v['id']: seg.setdefault(i,[]).append(v['s'])
    R={}
    for c in LAB: # no overlay = the base picture's plain white, "groomed, open" in its legend
        q=seg.get(c,['open'])
        if '?' not in q: R[c.lower()]=['closed',''] if any(z in('closed','standby') for z in q) else ['open','沒壓雪' if 'ungroomed' in q else '']
    x+=f"開放雪道 {sum(v[0]!='closed' for v in R.values())} 條。"
    if NOW.hour<8: x+='這是早上 8 點前讀的，官網可能還是前一天的狀況。'
    return dict(at=STAMP,text=x+'官網沒公布積雪厚度。',lifts=L,runs=R)

def row(T,name,stop):
    """value cells that follow a label in a two-column table"""
    i=next((i for i,t in enumerate(T) if t==name),None)
    if i is None: return None
    v=[]
    for t in T[i+1:i+4]:
        if t in stop: break
        v.append(t)
    return ' '.join(v)
def norm(b): return [re.sub(r'\s+',' ',unicodedata.normalize('NFKC',t)) for t in tokens(b)]
def course(w):
    if w is None or w=='': return None
    c=re.match('[〇○◯◎●△▲×✕✖X]',w)
    if not c: return None
    if c[0] in '×✕✖X': return ['closed','']
    p=re.search('(上部|中部|下部|一部)',w)
    if c[0] in '△▲': return ['part','只開'+p[1].replace('一部','一部分')] if p else ['closed','']
    return ['part','只開'+p[1].replace('一部','一部分')] if p else ['open','沒壓雪' if '非圧雪' in w else '']
def say(zh,L,H):
    run=[zh[k]+(f'（{H[k]}）' if H.get(k) else '') for k in L if L[k]=='運行中'];plan=[zh[k]+(f'（{H[k]}）' if H.get(k) else '') for k in L if L[k]=='預定運行'];wait=[zh[k] for k in L if L[k]=='準備中']
    x='運行：'+'、'.join(run)+'。' if run else '' if plan else '目前沒有纜車在運行。'
    if plan: x+='預定運行：'+'、'.join(plan)+'。'
    if wait: x+='準備中：'+'、'.join(wait)+'。'
    return x
def am():
    T=norm(get('https://www.qkamura.or.jp/iwate/ski/'));J='\n'.join(T)
    zh={'L_1A':'第1リフトA','L_1B':'第1リフトB','L_2':'第2リフト','L_3':'第3リフト'}
    N={'第1ペアリフトA':'L_1A','第1ペアリフトB':'L_1B','第2ペアリフト':'L_2','第3ペアリフト':'L_3'}
    C={'K(カラマツスロープ)':'kara','FR(双子林間コース)':'rin','SS(白樺スロープ)':'shira','T(トドマツスロープ)':'todo','FK(双子滑降コース)':'fk','M1(ミズナラスロープ上部)':'miz 上段','M2(ミズナラスロープ下部)':'miz 下段','SL(スラロームバーン)':'sl'}
    stop=set(N)|set(C)|{'表示の見方'};L={};H={}
    for i,t in enumerate(T):                                   # labels may carry a note such as (12/26~予定)
        k=next((N[n] for n in N if t.startswith(n)),None)
        if not k or k in L: continue
        w=' '.join(T[i+1:i+3]);s='準備中' if re.match('[△▲]',w) else mark(w[:12])
        if not s: continue
        L[k]=s;h=re.search(r'(\d+:\d\d)\s*[~〜～-]\s*(\d+:\d\d)',w);H[k]=f'{h[1]}–{h[2]}' if h else None
    if len(L)<4: raise ValueError(('lifts',L,[t for t in T if 'リフト' in t][:20]))
    seg={};R={}
    for n,k in C.items():
        c=course(row(T,n,stop))
        if c is None: print('unknown course word:',n,row(T,n,stop));continue
        k,_,part=k.partition(' ')
        if part: seg.setdefault(k,[]).append((part,'closed' if c[0]=='closed' else 'open'))
        else: R[k]=c
    R.update({k:merge(v) for k,v in seg.items()})
    if len(R)<6: raise ValueError(('runs',R))
    x=say(zh,L,H)+f"開放雪道 {sum(v[0]!='closed' for v in R.values())} 條。"
    m=re.search(r'\d{4}年(\d+)月(\d+)日\s*(\d+):(\d\d)\s*更新',J);d=re.search(r'積雪\(山麓\)[^\d]{0,40}(\d+)\s*cm',J);nw=re.search(r'新雪\(昨晩\)[^\d]{0,40}(\d+)\s*cm',J)
    if nw and nw[1]!='0': x+=f'昨晚新雪 {nw[1]} cm。'
    r=dict(at=stamp(*m.groups()) if m else STAMP,text=x,lifts=L,runs=R)
    if d: r['depth']=d[1]+' cm（山麓）'
    return r
def ok():
    T=norm(get('https://www.okunakayamakogen.jp/winter-season/lift-status/'));J='\n'.join(T)
    N={f'第{i}リフト':f'L_{i}' for i in(1,3,4,5,6)};zh={v:k for k,v in N.items()}
    C={'ぶなの木':'bun','つばめ':'tsu','こなゆき':'kon','山彦':'yam','こぐまゲレンデ':'kog','西岳':'nis','はやぶさ':'hay','やまばと':'yb','しらかば':'shi','ビギナー':'big','かもしか':'kam'}
    stop=set(N)|set(C)|{'コース名'};L={};H={}
    m=re.search(r'\d{4}/(\d+)/(\d+)\s*(\d+)時(\d+)分\s*現在',J);at=stamp(m[1],m[2],m[3],f'{int(m[4]):02}') if m else STAMP
    for n,k in N.items():
        w=row(T,n,stop)
        if not w: continue
        h=re.search(r'(\d+):(\d\d)\s*[~〜～-]\s*(\d+:\d\d)',w)
        if h and not re.search('運休|見合|停止',w):             # a row that only lists hours is a lift that runs that day
            H[k]=f'{h[1]}:{h[2]}–{h[3]}';L[k]='預定運行' if at[:10]==STAMP[:10] and STAMP[11:]<f'{int(h[1]):02}:{h[2]}' else '運行中'
        else: L[k]=mark(w) or w[:12]
    if len(L)<4: raise ValueError(('lifts',L,[t for t in T if 'リフト' in t][:20]))
    R={}
    for n,k in C.items():
        c=course(row(T,n,stop))
        if c is None: print('unknown course word:',n,row(T,n,stop))
        else: R[k]=c
    if len(R)<8: raise ValueError(('runs',R))
    x=say(zh,L,H)+f"開放雪道 {sum(v[0]!='closed' for v in R.values())} 條。"
    d=re.search(r'自然積雪\D{0,12}(\d+)\s*cm',J);p=re.search(r'圧雪後\D{0,12}(\d+)\s*cm',J)
    if p: x+=f'壓雪後 {p[1]} cm。'
    r=dict(at=at,text=x,lifts=L,runs=R)
    if d: r['depth']=d[1]+' cm'
    return r

if __name__=='__main__':
    old=json.load(open(sys.argv[1]));cache=json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else {}
    out=dict(old['r']);log={}
    for k,f in dict(appi=appi,tz=tz,geto=lambda:geto(cache),am=am,ok=ok).items():
        try: out[k]=f();log[k]='ok'
        except Exception as e: log[k]=repr(e)[:900]
    print(json.dumps(log,ensure_ascii=False))
    os.makedirs('out',exist_ok=True)
    json.dump(dict(read=STAMP,log=log,r=out),open('out/status.json','w'),ensure_ascii=False,indent=1)
    json.dump(cache,open('out/geto-images.json','w'),ensure_ascii=False,indent=1)
