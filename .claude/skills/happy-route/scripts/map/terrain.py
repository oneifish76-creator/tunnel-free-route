"""10단계: 숲·강·호수·산 이름(terrain.json)."""
from common import *
from shapes import *
F=jload('forest.json')
W=[];LN=C.defaultdict(list);lab=[];area=C.defaultdict(list)
nm=lambda r:re.sub(r'\s*\(.*\)','',(r['names'] or {}).get('primary') or '')
for r in pq.read_table('water.parquet').to_pylist():
    if r['class'] in('ditch','drain','basin','wastewater','water_storage','tidal_channel'):continue
    g=shapely.from_wkb(r['geometry']);n=nm(r);c=g.representative_point()
    if out(c.x,c.y):continue
    if g.geom_type.endswith('Polygon'):
        if g.area*KM<.12:continue
        for p in polys(simp(g,.0006)):
            if p.area*KM>=.08:W.append([ring(p.exterior.coords)]+[ring(i.coords) for i in p.interiors if shapely.Polygon(i).area*KM>.08])
        if re.search('[가-힣]',n) and re.search('(호|지|댐)$',n) and g.area*KM>=1:area[n].append((g.area*KM,c.x,c.y))
    elif re.search('[가-힣]',n) and r['class'] in('river','canal'):
        LN[n].append(g)
R=[]
for n,gs in LN.items():
    ls=[l for g in gs for l in ([g] if g.geom_type=='LineString' else g.geoms)]
    u=shapely.union_all(ls);m=u if u.geom_type=='LineString' else linemerge(u);ms=[m] if m.geom_type=='LineString' else list(m.geoms);tot=sum(l.length for l in ms)*100
    # 이름이 같은 다른 하천이 섞이므로 이어진 덩어리 길이로 판단
    b=shapely.union_all([l.buffer(.01) for l in ms])
    for q in polys(b):
        k=[l for l in ms if q.intersects(l)];t=sum(l.length for l in k)*100
        if t<18:continue
        tier=0 if t>=100 or n in('한강','임진강','북한강','남한강') else 1 if t>=40 else 2
        for l in k:
            if l.length*100<1.5:continue
            R.append([tier,ring(simp(l,.0009).coords)])
        step=[.16,.11,.09][tier]
        for l in k:
            z=l.length;c=max(1,int(z/step))
            if z*100<6:continue
            for i in range(c):
                p=l.interpolate((i+.5)/c,normalized=True);lab.append([n,round(p.x*S),round(p.y*S),tier])
lab.sort(key=lambda z:z[3])
L=[]
for n,a in area.items():
    a.sort(reverse=True);L.append([n,round(a[0][1]*S),round(a[0][2]*S),round(sum(z[0] for z in a),1)])
P=[];
for r in pq.read_table('land.parquet').to_pylist():
    n=nm(r);e=r['elevation'] or 0
    if r['class']not in('peak','volcano') or not re.search('[가-힣]',n) or e<150:continue
    g=shapely.from_wkb(r['geometry']);
    if out(g.x,g.y):continue
    n={('천왕봉',1):'지리산 천왕봉',('대청봉',1):'설악산 대청봉',('백운대',1):'북한산 백운대'}.get((n,int(e>800 and (n!='천왕봉' or e>1900))),n)
    P.append((e+(350 if re.search('[산악]( |$)',n) else 0),n,g.x,g.y,int(e)))
P.sort(key=lambda z:-z[0]);O=[]
for i,(s,n,x,y,e) in enumerate(P):
    d=min((math.hypot((x-q[2])*.804,y-q[3]) for q in P[:i]),default=9)
    if d<.012:continue
    O.append([n,round(x*S),round(y*S),e,round(min(d,9)*1000)])
d=dict(f=F,w=W,r=R,rl=lab,l=L,p=O);print('terrain',{k:len(v) for k,v in d.items()},jdump(d,out_path('terrain.json')))
