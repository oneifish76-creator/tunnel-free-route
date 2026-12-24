"""9단계: 숲을 약 200m 정밀도로 단순화(forest.json)."""
import pyarrow.parquet as pq,shapely,json,gzip,numpy as np
from common import *
from shapes import *
g=[shapely.from_wkb(b) for b in pq.read_table('forest.parquet',columns=['geometry'])['geometry'].to_pylist()]
print(len(g))
# 자잘한 틈을 메우고 좁은 조각을 없앤 뒤 단순화 (약 200m)
from concurrent.futures import ThreadPoolExecutor
g=[shapely.simplify(x,.0006) for x in g if x.area*KM>.3];g=[x if x.is_valid else x.buffer(0) for x in g]
t=STRtree(g);cells=[shapely.box(x/2,y/2,x/2+.5,y/2+.5) for x in range(251,262) for y in range(66,78)]
def f(c):
    q=t.query(c)
    if not len(q):return None
    b=c.buffer(.01);u=shapely.union_all([shapely.intersection(g[i],b) for i in q])
    return shapely.intersection(u.buffer(.0012,quad_segs=1).buffer(-.0028,quad_segs=1).buffer(.0016,quad_segs=1),c)
with ThreadPoolExecutor(4) as ex:r=[x for x in ex.map(f,cells) if x is not None]
u=shapely.simplify(shapely.union_all(r),.0016,preserve_topology=True);o=[];ar=0
for p in polys(u):
    c=p.representative_point()
    if p.area*KM<1.2 or out(c.x,c.y):continue
    ar+=p.area*KM;o.append([ring(p.exterior.coords)]+[ring(i.coords) for i in p.interiors if shapely.Polygon(i).area*KM>.8])
s=json.dumps(o,separators=(',',':'));open('forest.json','w').write(s);print(len(o),round(ar),len(s)//1000,len(gzip.compress(s.encode()))//1000)
