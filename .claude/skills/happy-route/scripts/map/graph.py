"""1단계: 도로 조각을 잇고 터널·지하차도를 묶어 raw.pkl 을 만든다."""
from common import *
import pyarrow.parquet as pq,shapely,numpy as np,math,json,base64,collections as C,time
from shapely import STRtree
A=pq.read_table('area.parquet').to_pandas();A['g']=shapely.from_wkb(A.geometry)
print(A.groupby(['subtype','class']).size())
A['nm']=[n['primary'] for n in A.names]
L=A[A['class']=='land'] if (A['class']=='land').any() else A
reg=L[L.subtype=='region'];cty=L[L.subtype=='county']
land=shapely.union_all(shapely.buffer(shapely.simplify(reg.g.values,.0005),.02))
shapely.prepare(land)
S=pq.read_table('seg.parquet').to_pandas()
S['g']=shapely.from_wkb(S.geometry)
sea=shapely.buffer(land,.12);shapely.prepare(sea);cen=shapely.centroid(S.g.values)
S=S[shapely.contains(land,cen)|(shapely.contains(sea,cen)&(shapely.get_y(cen)<37.5))]
print('KR segs',len(S))
K=math.cos(math.radians(36.5))
def cum(xy):
    k=np.cos(np.radians(xy[:-1,1]))
    d=np.hypot(np.diff(xy[:,0])*k,np.diff(xy[:,1]))*111320
    return np.r_[0,np.cumsum(d)]
def flagcover(r,name,a,b):
    # fraction midpoint test
    if r is None: return False
    m=(a+b)/2
    for x in r:
        if name in x['values']:
            bt=x['between']
            if bt is None or bt[0]<=m<=bt[1]: return True
    return False
DEF=dict(motorway=100,trunk=75,primary=60,secondary=52,tertiary=42);CI=dict(motorway=0,trunk=1,primary=2,secondary=3,tertiary=4)
nid={};E=[] # u,v,cls,link,tun,oneway,len,speed,name,coords
def N(i):
    return nid.setdefault(i,len(nid))
names={'':0};bad=0
def nm(i):
    return names.setdefault(i,len(names))
def turn(xy):
    if len(xy)<3:return 0
    d=np.diff(xy,axis=0)*[K,1];a=np.arctan2(d[:,1],d[:,0]);t=np.abs((np.diff(a)+np.pi)%(2*np.pi)-np.pi);return math.degrees(t.sum())
for r in S.itertuples():
    fw=bw=True
    if r.access_restrictions is not None:
        for x in r.access_restrictions:
            if x['access_type']!='denied':continue
            w=x['when'] or {}
            if w.get('during') or w.get('vehicle') is not None:continue
            md=w.get('mode')
            if md is not None and not set(md)&{'car','motor_vehicle','vehicle'}:continue
            if w.get('using') is not None or w.get('recognized') is not None:continue
            h=w.get('heading')
            if h=='backward':bw=False
            elif h=='forward':fw=False
            else:fw=bw=False
    if not(fw or bw):bad+=1;continue
    xy=shapely.get_coordinates(r.g);c=cum(xy);T=c[-1]
    if T<=0:continue
    cn=sorted((x['at'],x['connector_id']) for x in r.connectors)
    cuts={}
    for at,i in cn:cuts[at]=i
    cuts.setdefault(0.0,r.id+'s');cuts.setdefault(1.0,r.id+'e')
    if r.road_flags is not None:
        for x in r.road_flags:
            if x['between'] is not None and set(x['values'])&{'is_tunnel','is_covered'}:
                for z in x['between']:
                    if not any(abs(z-q)*T<1 for q in cuts):cuts[z]=r.id+str(z)
    ks=sorted(cuts)
    sp=None
    if r.speed_limits is not None:
        v=[x['max_speed']['value'] for x in r.speed_limits if x.get('max_speed')]
        if v:sp=max(v)
    ref='';
    if r.routes is not None:
        for x in r.routes:
            n=(x.get('network') or '')
            if x.get('ref') and ('national' in n or 'expressway' in n or n.startswith('KR')):
                ref=x['ref'].split(';')[0];kind='고속도로' if 'expressway' in n and r[3]=='motorway' else '국도' if 'national' in n else '지방도';ref=kind+' '+ref+'호선' if kind!='고속도로' else '고속도로 '+ref+'호선';break
    prim=(r.names['primary'] if r.names is not None else None) or ''
    cl=r[3];link=r.subclass=='link'
    for a,b in zip(ks,ks[1:]):
        if flagcover(r.road_flags,'is_under_construction',a,b) or flagcover(r.road_flags,'is_abandoned',a,b):continue
        tn=flagcover(r.road_flags,'is_tunnel',a,b);cv=flagcover(r.road_flags,'is_covered',a,b)
        m=(c>a*T+.01)&(c<b*T-.01)
        P=lambda q:[np.interp(q*T,c,xy[:,0]),np.interp(q*T,c,xy[:,1])]
        pts=np.vstack([P(a),xy[m],P(b)])
        lk=link or flagcover(r.road_flags,'is_link',a,b)
        E.append([N(cuts[a]),N(cuts[b]),CI[cl],lk,tn or cv,(fw,bw),(b-a)*T,sp,(prim,ref),pts,turn(pts)])
print('raw edges',len(E),'nodes',len(nid),'denied',bad)
# tunnels: contiguous components
par={}
def find(x):
    while par.setdefault(x,x)!=x:par[x]=par[par[x]];x=par[x]
    return x
te=[e for e in E if e[4]]
for e in te:par[find(e[0])]=find(e[1])
comp=C.defaultdict(list)
for e in te:comp[find(e[0])].append(e)
import heapq
def longest(es):
    g=C.defaultdict(list)
    for e in es:
        if e[5][0]:g[e[0]].append((e[1],e[6]))
        if e[5][1]:g[e[1]].append((e[0],e[6]))
    best=max(e[6] for e in es);ns={x for e in es for x in e[:2]}
    if len(ns)>60:ns=list(ns)[:60]
    for s in ns:
        D={s:0};h=[(0,s)]
        while h:
            d,u=heapq.heappop(h)
            if d>D[u]:continue
            for v,w in g[u]:
                if d+w<D.get(v,1e18):D[v]=d+w;heapq.heappush(h,(d+w,v))
        best=max(best,max(D.values()))
    return best
TN=[]
for k,es in comp.items():
    ln=longest(es);cnt=C.Counter()
    for e in es:cnt[e[8]]+=e[6]
    n=[x for x,_ in cnt.most_common()]
    tn=next((x[0] for x in n if '터널' in x[0] or '지하' in x[0] or '굴' in x[0]),None)
    label=tn or next((x[0] or x[1] for x in n if x[0] or x[1]),'')
    big=max(es,key=lambda e:e[6]);mid=big[9][len(big[9])//2]
    TN.append([label,round(ln),mid[0],mid[1],bool(tn)])
    for e in es:e[4]=len(TN)
print('tunnels',len(TN),sum(t[1]>=500 for t in TN),sum(t[1]>=1000 for t in TN),sum(t[4] for t in TN))
for t in sorted(TN,key=lambda t:-t[1])[:25]:print(t)
import pickle;pickle.dump((E,len(nid),TN),open('raw.pkl','wb'))
