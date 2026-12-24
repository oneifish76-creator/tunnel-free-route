"""6단계: 도로명과 건물번호 기준점(streets.json), 이름이 아파트·단지·청사로 끝나는 장소(places.json)."""
import collections as C
from common import *
from districts import *
cl=lambda s:re.sub(r'\s','',s)
s=pq.read_table('st.parquet').to_pandas();g=shapely.from_wkb(s.geometry.values);m=shapely.line_interpolate_point(g,.5,normalized=True);X=shapely.get_x(m);Y=shapely.get_y(m);k=loc(X,Y)
D=C.defaultdict(list);EN={}
for n,a,b,q in zip(s.names,X,Y,k):
    ko=n['primary'].strip()
    if q<0 or not re.search(r'(로|길)$',ko) or len(ko)>20:continue
    D[ko,q].append((a,b))
    for l,v in (n['common'] or []):
        if l in('en','ko-Latn'):EN[re.sub('[^a-z0-9]','',v.lower()),q]=ko
p=pq.read_table('pl.parquet',columns=['addresses','geometry','names','confidence']).to_pandas()
pg=shapely.from_wkb(p.geometry.values);px=shapely.get_x(pg);py=shapely.get_y(pg);pk=loc(px,py)
A=C.defaultdict(lambda:C.defaultdict(list));bad=0
for ad,a,b,q in zip(p.addresses,px,py,pk):
    if q<0 or ad is None or not len(ad):continue
    f=ad[0]['freeform'] or ''
    z=re.search(r'([가-힣][가-힣0-9]*(?:로|길)(?:\s?\d+번?길)?)\s?(\d+)(?!\d*번?길)(-\d+)?',f)
    if z:r,no=cl(z[1]),int(z[2])
    else:
        z=re.search(r'(\d+)(?:-\d+)?,? ([A-Za-z0-9\- ]+?-(?:ro|gil|daero))\b',f) 
        if not z:continue
        r=EN.get((re.sub('[^a-z0-9]','',z[2].lower()),q));no=int(z[1])
        if not r:continue
    if (r,q) not in D:continue
    v=np.array(D[r,q]);d=np.hypot((v[:,0]-a)*88000,(v[:,1]-b)*111320).min()
    if d>350:bad+=1;continue
    A[r,q][no].append((a,b))
o=[];na=0
for (n,q),v in D.items():
    v=np.array(v);z=v[np.argmin(((v-np.median(v,0))**2).sum(1))];x0,y0=round(float(z[0])*1e4),round(float(z[1])*1e4)
    an=[]
    for no in sorted(A.get((n,q),{})):
        w=np.median(np.array(A[n,q][no]),0);an+=[no,round(w[0]*1e4)-x0,round(w[1]*1e4)-y0]
    # 솎아내기: 번호가 촘촘하면 10번 간격으로
    t=[];last={0:-99,1:-99}
    for i in range(0,len(an),3):
        if an[i]-last[an[i]%2]>=8:t+=an[i:i+3];last[an[i]%2]=an[i]
    na+=len(t)//3;o.append([n,x0/1e4,y0/1e4,int(q),5]+([t] if t else []))
# 새 판에 건물번호가 하나도 없는 길은 지금 공개된 기준점을 이어받는다(손으로 넣은 것 포함). 기준은 길 가운데 좌표
OLD={(z[0],knm_old[z[3]]):z for knm_old in [jload(os.path.join(REPO,'roads.json'))['cty']] for z in jload(os.path.join(REPO,'streets.json')) if len(z)>5};kept=0
for z in o:
    w=OLD.get((z[0],knm[z[3]]))
    if len(z)==5 and w and abs(w[1]-z[1])<.02 and abs(w[2]-z[2])<.02:
        dx,dy=round((w[1]-z[1])*1e4),round((w[2]-z[2])*1e4);t=w[5];z.append([v if i%3==0 else v+(dx if i%3==1 else dy) for i,v in enumerate(t)]);kept+=1
print('건물번호 기준점 이어받음',kept)
ldump(o,out_path('streets.json'))
print('도로',len(o),'번호기준점',na,'제외',bad)
# 아파트 이름이 들어간 장소 추가
P=jload(out_path('places.json'));have={(cl(x[0]),x[3]) for x in P};n0=len(P)
for nm_,a,b,q,cf in zip(p.names,px,py,pk,p.confidence):
    n=nm_['primary'].strip()
    if q>=0 and cf>=.4 and len(n)<=28 and re.search('아파트$|단지$|오피스텔$|시청$|군청$|구청$',n) and (cl(n),q) not in have:have.add((cl(n),q));P.append([n,round(a,4),round(b,4),int(q),2])
ldump(P,out_path('places.json'));print('추가',len(P)-n0)
