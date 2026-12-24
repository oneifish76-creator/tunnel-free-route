"""13단계: 크게 볼 때 쓰는 상세 지도 d/<x>_<y>.bin.  tiles.py 0~3 (동서 4구역)
0.1도 칸마다 골목·진입로를 포함한 도로와 물 영역을 담는다."""
from common import *
import pickle,shapely,sys,os,collections as C,numpy as np,pyarrow.parquet as pq,re
k=int(sys.argv[1]);X=[1255,1269,1272,1282,1311][k:k+2];lo,hi=X[0]/10,X[1]/10
G=[];M=[] # 선, (종류, 이름)
E,_,TN=pickle.load(open('raw.pkl','rb'));grp=C.defaultdict(list)
for e in E:
    c=e[9]
    if c[:,0].max()<lo or c[:,0].min()>=hi:continue
    f,b=e[5];p=c if f else c[::-1]
    G.append(shapely.LineString(p));M.append((e[2]|bool(e[3])<<3|(f!=b)<<4|bool(e[4])<<5,e[8][0]))
have={(int(x),int(y)) for g in G for x,y in [np.floor(shapely.get_coordinates(g)[0]*10+1e-9)]}
del E
# 승용차가 못 가는 큰길·진입로도 가는 선으로
t=pq.read_table('seg.parquet',columns=['geometry','access_restrictions','names']);g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False));b=shapely.bounds(g);ii=np.where((b[:,2]>=lo)&(b[:,0]<hi))[0]
def denied(r):
    for x in r or []:
        w=x['when'] or {}
        if x['access_type']=='denied' and not w.get('during') and not w.get('heading') and w.get('vehicle') is None and w.get('using') is None and w.get('recognized') is None and (w.get('mode') is None or set(w['mode'])&{'car','motor_vehicle','vehicle'}):return True
for j,r in zip(ii,t.take(ii)['access_restrictions'].to_pylist()):
    if denied(r):G.append(g[j]);M.append((6,''))
s=pq.read_table('st.parquet',columns=['geometry','names','class']);nm=dict(zip(s['geometry'].to_pylist(),[(n or {}).get('primary') or '' for n in s['names'].to_pylist()]));del s
for z in range(4):
    t=pq.read_table(f'mn{z}.parquet',columns=['geometry','class']);w=t['geometry'].to_pylist();g=shapely.from_wkb(w);b=shapely.bounds(g)
    for j in np.where((b[:,2]>=lo)&(b[:,0]<hi))[0]:G.append(g[j]);M.append((6 if t['class'][j].as_py() in('service','unknown') else 5,nm.get(w[j],'')))
del nm
G=shapely.simplify(np.array(G,dtype=object),.000025);b=shapely.bounds(G)
T=C.defaultdict(list);bx=np.floor(b*10+1e-9).astype(int)
for i,(x0,y0,x1,y1) in enumerate(bx):
    for x in range(max(x0,X[0]),min(x1,X[1]-1)+1):
        for y in range(y0,y1+1):
            if (x,y) not in have and not any((x+a,y+c) in have for a in(-1,0,1) for c in(-1,0,1)):continue
            q=G[i] if x0==x1 and y0==y1 else shapely.clip_by_rect(G[i],x/10,y/10,(x+1)/10,(y+1)/10)
            for p in shapely.get_parts(q):
                if p.geom_type=='LineString' and p.length>1e-5:T[x,y].append((M[i],p))
W=C.defaultdict(list);t=pq.read_table('water.parquet',columns=['geometry','class']);cl=t['class'].to_pylist();g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False));b=shapely.bounds(g)
for j in np.where((b[:,2]>=lo)&(b[:,0]<hi)&(shapely.get_dimensions(g)==2))[0]:
    if cl[j] in('ditch','drain') or g[j].area<3e-7:continue
    q=shapely.simplify(g[j],.00004);q=q if q.is_valid else q.buffer(0);x0,y0,x1,y1=np.floor(b[j]*10+1e-9).astype(int)
    for x in range(max(x0,X[0]),min(x1,X[1]-1)+1):
        for y in range(y0,y1+1):
            if (x,y) in T:
                for p in shapely.get_parts(shapely.intersection(q,shapely.box(x/10,y/10,(x+1)/10,(y+1)/10))):
                    if p.geom_type=='Polygon' and p.area>1e-9:W[x,y].append(p)
tot=0;mx=0
for (x,y),L in T.items():
    o=bytearray()
    def u(v):
        while v>127:o.append(v&127|128);v>>=7
        o.append(v)
    z=lambda v:u(v<<1 if v>=0 else (-v<<1)-1)
    cn=C.Counter(m[1] for m,_ in L if m[1]);N=[''] + [n for n,_ in cn.most_common()];ix={n:i for i,n in enumerate(N)}
    s='\n'.join(N).encode();u(len(s));o+=s;L.sort(key=lambda z:(-(z[0][0]&7),z[0][0]));u(len(L))
    def pts(c):
        q=np.round((c-[x/10,y/10])*1e5).astype(int);q=q[np.r_[True,(np.diff(q,axis=0)!=0).any(1)]];u(len(q));a=b=0
        for i,j in q.tolist():z(i-a);z(j-b);a,b=i,j
    for m,p in L:o.append(m[0]);u(ix[m[1]]);pts(shapely.get_coordinates(p))
    R=[r for p in W[x,y] for r in [p.exterior,*p.interiors]];u(len(R))
    for r in R:pts(shapely.get_coordinates(r))
    open(f'{OUT}/d/{x}_{y}.bin','wb').write(o);tot+=len(o);mx=max(mx,len(o))
print(k,'칸',len(T),'합계MB',tot/1e6,'최대KB',mx//1000)
