"""7단계: 빠진 시·군·구청을 시설·정류장 이름에서 찾아 넣는다."""
import shapely,pyarrow.parquet as pq,pyarrow.compute as pc,collections as C
from common import *
pl=jload(out_path('places.json'));cty=jload(out_path('roads.json'))['cty']
N={p[0].replace(' ','') for p in pl}
reg={p[3]:p for p in pl if p[4]==0}
miss={}
for i,c in enumerate(cty):
    b=c.split()[-1]
    if b[-1] in '시군구' and not any(n.endswith(b+'청') for n in N):miss[b+'청']=i
def rows(f):
    t=pq.read_table(f,columns=['names','geometry']);n=pc.struct_field(t['names'],'primary')
    t=t.append_column('n',n);t=t.filter(pc.match_substring_regex(pc.fill_null(n,''),'청'))
    for a,g in zip(t['n'].to_pylist(),t['geometry'].to_pylist()):
        c=shapely.from_wkb(g).centroid;yield a,c.x,c.y
got=C.defaultdict(list)
for f in ('pl.parquet','lu.parquet','inf.parquet'):
    try:
        for a,x,y in rows(f):
            k=a.replace(' ','')
            for m,i in miss.items():
                if k in(m,re.sub('[군구]청$','청',m)) or re.fullmatch('.{0,8}'+m+'(본관|본청|청사|앞|역|정류장|민원실|\\(.*\\)|본관동)?',k):
                    r=reg.get(i)
                    if r and abs(r[1]-x)<.35 and abs(r[2]-y)<.3:got[m].append((k!=m,len(k),a,x,y,f))
    except Exception as e:print(f,e)
R=pq.read_table('infw.parquet').to_pylist()
for r in R:
    a=(r['names'] or {}).get('primary') or ''
    if '청' in a:
        k=re.sub(r'\(.*?\)','',a).replace(' ','')
        for m,i in miss.items():
            g=reg.get(i)
            if k in(m,m+'앞',m+'정문',m+'입구',m+'역') and g and abs(g[1]-r['bbox']['xmin'])<.35 and abs(g[2]-r['bbox']['ymin'])<.3:got[m].append((2,len(k),a,r['bbox']['xmin'],r['bbox']['ymin'],'정류장'))
for m,i in miss.items():
    if got[m]:
        z=min(got[m]);pl.append([m,round(z[3],4),round(z[4],4),i,2]);print(m,z[2],z[5],end=' | ')
print('\n남음',[m for m in miss if not got[m]])
ldump(pl,out_path('places.json'))
