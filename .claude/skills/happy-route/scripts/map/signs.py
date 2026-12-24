"""8단계: 고속도로 번호·이름 표지와 IC·JC 이름(signs.json)."""
from common import *
import pyarrow.parquet as pq,pyarrow.compute as pc,shapely,collections as C,re,json,pickle,numpy as np
from shapely import STRtree
t=pq.read_table('seg.parquet');t=t.filter(pc.is_in(t['class'],value_set=__import__('pyarrow').array(['motorway','trunk'])))
ko=lambda s:bool(s and re.search('[가-힣]',s) and not re.search('[ぁ-んァ-ヶ一-龥Α-ω]',s))
P=[];Ln=[];Lk=[];nameof=C.defaultdict(C.Counter)
for r in t.to_pylist():
    ks=[z for z in r['routes'] or [] if z.get('network')=='KR:expressway' and (z.get('ref') or '').isdigit()]
    n=(r['names'] or {}).get('primary');n=(n or '').split(';')[0]
    sub=r['subclass'] in('link','ramp')
    if not ks and not ko(n):continue
    g=shapely.from_wkb(r['geometry']) if isinstance(r['geometry'],bytes) else r['geometry']
    hw=bool(ks) and r['class']=='motorway'
    if hw or r['class']=='motorway' or re.search('대로$|자유로|강변북로|순환로|간선도로|고속화도로',n):Ln.append(g);Lk.append(hw)
    if sub or r['class']!='motorway':continue
    ref=''
    if ks:ref=min(ks,key=lambda z:(('지선' in (n or ''))!=('지선' in (z.get('name') or '')),int(z['ref'])))['ref'] if len(ks)>1 else ks[0]['ref']
    if ref and not re.search('고속도로',n) or not ko(n):n=''
    if not ref and (not n or re.search('IC|JC|램프|교$|\\d',n)):continue
    n=re.sub(r'\s*\(.*\)','',n).replace(' ','');L=max(1,round(g.length/.01))
    for i in range(L):
        p=g.interpolate((i+.5)/L,normalized=True);P.append((ref,n,p.x,p.y));nameof[ref][n]+=1
print(len(P),{k:v.most_common(3) for k,v in nameof.items() if k})
print(nameof[''].most_common(60))
inv=C.defaultdict(C.Counter)
for k,v in nameof.items():
    if k:
        for a,c in v.items():
            if a:inv[a][k]+=c
def fixr(q):
    c=inv.get(q[1])
    if not q[0] and c:q=(c.most_common(1)[0][0],)+q[1:]
    return q
P=[fixr(q) for q in P if '평양' not in q[1]]
only={k:next(a for a in v if a) for k,v in nameof.items() if k and sum(1 for a,c in v.items() if a and c>5)==1}
out=[];names=[''];ni={'':0}
for g in (.32,.16,.08,.04,.02,.01):
    cell=set((r or n,int(x/g),int(y/g)) for r,n,x,y in out)
    for q in P:
        k=(q[0] or q[1],int(q[2]/g),int(q[3]/g))
        if k in cell:continue
        cell.add(k);out.append(q)
S=[]
for r,n,x,y in out:
    if not n and r:n=only.get(r,'')
    if n not in ni:ni[n]=len(names);names.append(n)
    S+=[int(r or 0),ni[n],round(x*1e4),round(y*1e4)]
# IC·JC
J=[(r['names']['primary'],round(r['bbox']['xmin'],4),round(r['bbox']['ymin'],4)) for r in pq.read_table('infw.parquet').to_pylist() if r['class']=='motorway_junction' and r['names'] and re.search('[가-힣]',r['names']['primary'])];T=STRtree(Ln);Lk=np.array(Lk);G=C.defaultdict(list);skip=C.Counter()
for n,x,y in J:
    n=re.sub(r'\s*\(.*?\)','',n.split(';')[0].split('·')[0]).strip().replace(' ','')
    ix=T.query(shapely.Point(x,y),predicate='dwithin',distance=.0012)
    if not len(ix) or re.search('교차로|휴게소|사거리|삼거리|지하차도|졸음|방향$',n):skip[n]+=1;continue
    hw=Lk[ix].any()
    b=re.sub('(분기점|JCT|JC|나들목|IC|램프)$','',n);k=2 if re.search('(분기점|JCT|JC)$',n) else 1
    if not b:continue
    if k==2:lab=b+'JC'
    elif b!=n:lab=b+'IC' if not n.endswith('램프') else n
    elif re.search('하이패스$',n):lab=n+'IC'
    elif re.search('북단|남단|입구|대교|터널|시청|구청|역$|요금소|TG$',n):lab=n
    else:lab=n+'IC' if hw else n
    G[lab].append((x,y,(2 if k==2 else 1) if hw else 0))
O=[]
for lab,ps in G.items():
    while ps:
        a=ps[0];c=[p for p in ps if abs(p[0]-a[0])<.05 and abs(p[1]-a[1])<.04];ps=[p for p in ps if p not in c]
        O.append([lab,round(sum(p[0] for p in c)/len(c),4),round(sum(p[1] for p in c)/len(c),4),max(p[2] for p in c)])
O.sort(key=lambda o:-o[3]);print(len(O),C.Counter(o[3] for o in O),len(S)//4)
jdump({'n':names,'s':S,'j':O},out_path('signs.json'))
