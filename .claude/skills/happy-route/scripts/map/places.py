"""5단계: 토지 이용 자료의 아파트 단지·학교·병원 이름을 places.json 에 더한다."""
from common import *
from districts import *
assert knm==jload(out_path('roads.json'))['cty']
ko=re.compile('[가-힣]')
P=[p for p in jload(out_path('places.json')) if p[4]!=2 or not p[0].endswith('\u200b')]
have={(p[0].replace(' ',''),p[3]) for p in P}
l=pq.read_table('lu.parquet').to_pandas();l=l[l['class'].isin(['residential','school','university','college','hospital'])]
c=shapely.centroid(shapely.from_wkb(l.geometry.values));x=shapely.get_x(c);y=shapely.get_y(c);k=loc(x,y);n0=len(P)
for n,a,b,q in zip(l.names,x,y,k):
    n=n['primary'].strip()
    if q<0 or not ko.search(n) or len(n)>28 or (n.replace(' ',''),q) in have:continue
    have.add((n.replace(' ',''),q));P.append([n,round(a,4),round(b,4),int(q),2])
ldump(P,out_path('places.json'));print('장소',len(P)-n0,'더함 →',len(P))
