"""4단계: 터널 이름 채우기. 손으로 정한 이름 → 구간 이름 → 가까운 장소 이름 → 반대 방향 터널 이름 순."""
import numpy as np,shapely,pyarrow.parquet as pq,collections as C,pickle
from common import *
s=pq.read_table('seg.parquet',columns=['names','road_flags','geometry']).to_pandas()
d=jload(out_path('roads.json'));T=d['tun']
E,n,TN=pickle.load(open('raw.pkl','rb'));G=C.defaultdict(list)
for e in E:
    if not isinstance(e[4],bool):G[e[4]].append(shapely.LineString(e[9]))
assert len(TN)==len(T)
# 원자료에 터널 이름이 없어 손으로 정한 것: 이름, 경도, 위도, 길이
FIX=[('사패산터널',127.0043,37.7222,3960),('수락산터널',127.0586,37.6914,2918),('불암산터널',127.1056,37.6706,1635)]
for nme,x,y,l in FIX:
    k=[t for t in T if abs(t[2]-x)<.003 and abs(t[3]-y)<.003 and abs(t[1]-l)<max(40,l*.05)]
    for t in k:t[0]=nme
    if len(k)!=2:print('확인 필요: ',nme,'양방향 2개가 아니라',len(k),'개')
ids=sorted(G);geo=[shapely.union_all(G[i]) for i in ids];tr=shapely.STRtree(geo)
R=C.defaultdict(C.Counter)
for n,f,gb in zip(s.names,s.road_flags,s.geometry):
    if n is None or f is None or n['rules'] is None or not('is_tunnel' in str(f) or 'is_covered' in str(f)):continue
    g=None
    for r in n['rules']:
        v=r['value'].strip()
        if not re.search('터널|지하|굴',v) or not re.search('[가-힣]',v):continue
        b=r['between'];b=(0,1) if b is None else b
        g=g or shapely.from_wkb(gb)
        for q in(.5,.25,.75):
            p=g.interpolate(b[0]+(b[1]-b[0])*q,normalized=True);j=tr.query_nearest(p,max_distance=.00003)
            for z in j:R[ids[z]][v]+=(b[1]-b[0])*g.length
nr=0
for i,c in R.items():
    v=c.most_common(1)[0][0]
    if not re.search('터널$|지하차도$|지하도로$',T[i-1][0]):T[i-1][0]=v;nr+=1
print('구간이름',nr)
#  장소·시설 이름에서 가까운 터널 찾기
src=[]
for f,cf in(('pl.parquet',1),('inf.parquet',0)):
    p=pq.read_table(f).to_pandas()
    for x,g in zip(p.names,shapely.from_wkb(p.geometry.values)):
        v=x['primary'].strip()
        if re.fullmatch(r'[가-힣0-9 ]{1,12}(터널|지하차도)',v) and not re.search('와인|커피|별빛|이끼|맥주|생태|빛|벚꽃|나무|은행|메타',v):src.append((v.replace(' ',''),g.centroid))
out=C.defaultdict(C.Counter)
for v,g in src:
    for j in tr.query(g.buffer(.0035)):
        dd=geo[j].distance(g)*100000;t=T[ids[j]-1]
        if dd<120 and not re.search('터널|지하',t[0]):out[ids[j]][v]+=1/(dd+20)
for i,v in out.items():
    if len(v)==1 and T[i-1][1]>=300:
        nm=next(iter(v));print(T[i-1][0],T[i-1][1],'→',nm,end=' / ');T[i-1][0]=nm
# 반대 방향 터널로 이름 옮기기
XY=np.array([[t[2]*88000,t[3]*111320] for t in T]);k=0
for i,t in enumerate(T):
    if re.search('터널$|지하차도$|지하도로$',t[0]):continue
    q=np.where(np.hypot(*(XY-XY[i]).T)<max(150,t[1]*.3))[0]
    z={T[j][0] for j in q if re.search('터널$|지하차도$|지하도로$',T[j][0]) and abs(T[j][1]-t[1])<max(40,t[1]*.08)}
    if len(z)==1:t[0]=z.pop();k+=1
print('\n반대방향',k,'이름 있는 터널',sum(bool(re.search('터널|지하',t[0])) for t in T),'/',len(T))
# 원자료에 이름이 없어 전에 손으로 넣은 이름은 번호로 이어받는다(번호는 ids.py 가 맞춰 두었다)
OLD=jload(os.path.join(REPO,'roads.json'))['tun'];named=lambda n:bool(re.search('터널$|지하차도$|지하도로$',n or ''));k=0
for t,o in zip(T,OLD):
    if named(o[0]) and not named(t[0]):t[0]=o[0];k+=1
print('전에 정한 이름 이어받음',k)
jdump(d,out_path('roads.json'))

big=[t for t in T if t[1]>=1000];print('1km+',len(big),'이름있음',sum(bool(re.search('터널|지하',t[0])) for t in big));print('500+',sum(t[1]>=500 for t in T),sum(bool(re.search('터널|지하',t[0])) for t in T if t[1]>=500))
print([ (t[0],t[1],d['cty'][t[4]]) for t in sorted(big,key=lambda t:-t[1])[:40:2]]);print([(t[0],t[1]) for t in big if not re.search('터널|지하',t[0])][:30])
