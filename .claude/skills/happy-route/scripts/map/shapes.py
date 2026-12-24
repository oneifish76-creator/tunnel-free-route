"""숲·물 영역을 가볍게 만드는 공통 함수."""
import pyarrow.parquet as pq,shapely,collections as C,re,json,math
from shapely.ops import linemerge
from shapely import STRtree
S=1e4
def simp(g,t):return shapely.simplify(g,t,preserve_topology=True)
def ring(c):
    o=[];px=py=0
    for i,(x,y) in enumerate(c):
        a,b=round(x*S),round(y*S)
        if i and a==px and b==py:continue
        o+=[a-px,b-py];px,py=a,b
    return o
def polys(g):return [g] if g.geom_type=='Polygon' else [p for p in getattr(g,'geoms',[]) if p.geom_type=='Polygon']
def out(x,y):return (x>128.95 and y<34.75) or x>131 or x<125.5 or y>38.75   # 일본 쪽 제외
KM=98.5*111.3*.9*1.0
