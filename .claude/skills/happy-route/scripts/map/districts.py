"""시·군·구 경계: knm(이름 목록), loc(좌표들 → 번호), R(시도 경계)."""
import numpy as np,shapely,pyarrow.parquet as pq
from shapely import STRtree
# region/county
A=pq.read_table('area.parquet').to_pandas();A=A[A['class']=='land'];A['g']=shapely.from_wkb(A.geometry);A['nm']=[z['primary'] for z in A.names]
R=A[A.subtype=='region'].reset_index(drop=True);K=A[A.subtype=='county'].reset_index(drop=True)
SH={'특별자치도':'','특별자치시':'','통합특별시':'','특별시':'','광역시':''}
def sh(s):
    m={'충청북도':'충북','충청남도':'충남','경상북도':'경북','경상남도':'경남','경기도':'경기','강원특별자치도':'강원','전북특별자치도':'전북','제주특별자치도':'제주','세종특별자치시':'세종','전남광주통합특별시':'전남광주'}
    return m.get(s) or s.replace('특별시','').replace('광역시','')
kt=STRtree(K.g.values);rt=STRtree(R.g.values)
rp=shapely.point_on_surface(K.g.values);knm=[]
for i,p in enumerate(rp):
    j=rt.query(p,'within');r=sh(R.nm[j[0]]) if len(j) else '';knm.append((r+' '+K.nm[i]).strip() if r!=K.nm[i] else r)
def loc(xs,ys):
    P=shapely.points(xs,ys);out=np.full(len(P),-1);a,b=kt.query(P,'within');out[a]=b
    miss=np.where(out<0)[0]
    if len(miss):
        a,b=kt.query_nearest(P[miss],max_distance=.03,all_matches=False);out[miss[a]]=b
    return out
