"""3단계: 도로망을 줄여 roads.json, 장소를 골라 places.json 을 쓴다. W.pkl 은 뒤 단계용."""
import pickle,numpy as np,math,collections as C,json,base64,shapely
from shapely import STRtree
import pyarrow.parquet as pq
from common import *
E,n,TN=pickle.load(open('raw.pkl','rb'))
DEF=[(100,80),(80,60),(60,45),(55,45),(45,40)]
def tm(e):
    sp=e[7] or DEF[e[2]][e[3]]
    if e[3]:sp=min(sp,60)
    f=.95 if e[2]==0 else .88 if e[2]==1 else .75 if e[2]==2 else .75
    v=sp*f
    if not e[3] and e[2]>0:
        k=e[10]/max(e[6]/1000,.15)
        v=min(v,70 if k<250 else 52 if k<500 else 42 if k<900 else 32 if k<1600 else 25)
    return e[6]/(v/3.6)
# largest comps handled in browser; contract
W=[]
adj=C.defaultdict(list)
for i,e in enumerate(E):
    if e[0]==e[1]:continue
    j=len(W);nmk=e[8]
    W.append([e[0],e[1],e[2],e[3],e[4] if not isinstance(e[4],bool) else 0,e[5],e[6],tm(e),{nmk:e[6]},[e[9]]])
    adj[e[0]].append(j);adj[e[1]].append(j)
print(len(W))
def rev(w):
    w[0],w[1]=w[1],w[0];w[5]=(w[5][1],w[5][0]);w[9]=[p[::-1] for p in w[9][::-1]]
alive=[True]*len(W)
for x in list(adj):
    a=adj[x]
    if len(a)!=2 or a[0]==a[1]:continue
    i,j=a;A,B=W[i],W[j]
    if A[2]!=B[2] or A[3]!=B[3] or A[4]!=B[4]:continue
    if len({A[0],A[1],B[0],B[1]})<3:continue
    if A[1]!=x:rev(A)
    if B[0]!=x:rev(B)
    if A[5]!=B[5]:continue
    if A[6]+B[6]>6000 and not A[4]:continue
    y=B[1]
    A[1]=y;A[6]+=B[6];A[7]+=B[7];A[9]+=B[9]
    for k,v in B[8].items():A[8][k]=A[8].get(k,0)+v
    alive[j]=False;adj[x]=[];adj[y]=[i if q==j else q for q in adj[y]]
W=[w for w,a in zip(W,alive) if a]
# drop small components
par={}
def fd(x):
    while par.setdefault(x,x)!=x:par[x]=par[par[x]];x=par[x]
    return x
for w in W:par[fd(w[0])]=fd(w[1])
cc=C.Counter(fd(w[0]) for w in W);W=[w for w in W if cc[fd(w[0])]>=60]
print('contracted',len(W),[c for _,c in cc.most_common(6)])
co={}
for w in W:
    co[w[0]]=w[9][0][0];co[w[1]]=w[9][-1][-1]
q=q5
def mort(p):
    x=int((p[0]-124)*8000);y=int((p[1]-33)*8000);r=0
    for i in range(17):r|=((x>>i)&1)<<(2*i)|((y>>i)&1)<<(2*i+1)
    return r
order=sorted(co,key=lambda k:mort(co[k]));ix={k:i for i,k in enumerate(order)}
for w in W:
    if (not w[5][0]) or (w[5][1] and ix[w[0]]>ix[w[1]]):rev(w)
W.sort(key=lambda w:(ix[w[0]],ix[w[1]]))
def names(d):
    a=C.Counter();b=C.Counter()
    for (p,r),l in d.items():a[p]+=l;b[r]+=l
    p=a.most_common(1)[0][0];r=b.most_common(1)[0][0]
    if r.startswith('고속도로') and '고속' in p: r=''
    return (p+' ('+r+')') if p and r and r not in p else p or r
nc=C.Counter();wn=[names(w[8]) for w in W]
nc.update(wn);nl=['']+[k for k,_ in nc.most_common() if k];ni={k:i for i,k in enumerate(nl)}
nb=Buf();px=py=0
for k in order:
    x,y=q(co[k]);nb.z(x-px);nb.z(y-py);px,py=x,y
eb=Buf();gb=Buf();pu=0;npt=0
for w,s in zip(W,wn):
    u,v=ix[w[0]],ix[w[1]];eb.u(u-pu);pu=u;eb.z(v-u)
    eb.u(w[2]|w[3]<<3|w[5][0]<<4|w[5][1]<<5);eb.u(w[4]);eb.u(max(1,round(w[6])));eb.u(max(1,round(w[7]*10)));eb.u(ni[s])
# 도로 모양: 너무 거칠면 크게 볼 때 상세 지도와 어긋난다. 약 4m
LS=shapely.simplify(np.array([shapely.LineString(np.vstack(w[9])) for w in W],dtype=object),.00004)
for w,ls in zip(W,LS):
    c=shapely.get_coordinates(ls)[1:-1];gb.u(len(c));npt+=len(c);x0,y0=q(co[w[0]])
    for p in c:
        x,y=q(p);gb.z(x-x0);gb.z(y-y0);x0,y0=x,y
pickle.dump([(ix[w[0]],w[2],w[3],w[4],w[5],w[6],np.vstack(w[9])) for w in W],open('W.pkl','wb'))
from districts import *
tk=loc([t[2] for t in TN],[t[3] for t in TN])
tun=[]
for t,k in zip(TN,tk):
    nme=t[0]
    if abs(t[1]-10966)<20 and abs(t[2]-128.4623)<.02:nme='인제양양터널'
    if abs(t[1]-6845)<100 and 126.4<t[2]<126.55 and 36.2<t[3]<36.5:nme='보령해저터널'
    tun.append([nme,t[1],round(t[2],4),round(t[3],4),int(k)])
land=[]
for g in shapely.simplify(R.g.values,.0015):
    for p in shapely.get_parts(g):
        if p.area>3e-5:land.append([v for z in np.round(np.asarray(p.exterior.coords),3).tolist() for v in z])
jdump(dict(nn=len(order),ne=len(W),nodes=nb.out(),edges=eb.out(),geom=gb.out(),names=nl,tun=tun,cty=knm,land=land),out_path('roads.json'))
print(len(order),len(W),npt,len(nl),len(land))
# places
D=pq.read_table('div.parquet').to_pandas();D['p']=shapely.from_wkb(D.geometry)
pl=[]
for r in D.itertuples():
    if r.subtype in('country',):continue
    n=r.names['primary']
    if not any('가'<=c<='힣' for c in n):continue
    pl.append((n,r.p.x,r.p.y,0 if r.subtype in('region','county') else 1,1.0))
KEEP={'train_station':2,'airport':2,'government_office':3,'hotel':3,'resort':3,'beach':3,'mountain':3,'amusement_park':3,'park':3,'museum':3,'historic_site':4,'buddhist_place_of_worship':4,'golf_course':3,'hospital':3,'college_university':3,'campground':4,'shopping_mall':3,'stadium_arena':3,'condominium':4,'lake':3,'lodging':4,'public_transit_facility_or_service':3,'travel_and_transportation':4,'farmers_market':4,'cultural_center':4,'aquarium':3,'zoo':3,'recreational_trail_or_path':4,'monument':4,'bed_and_breakfast':4,'private_lodging':4,'department_store':3,'geographic_entities':4,'garden':4,'ferry_service':3,'island':3,'botanical_garden':3,'national_park':3,'community_center':4,'event_venue':4,'theatre_venue':4,'library':4,'art_gallery':4}
P=pq.read_table('pl.parquet').to_pandas()
P=P[P.basic_category.isin(list(KEEP))&(P.confidence>=.55)]
P['p']=shapely.from_wkb(P.geometry)
for r in P.itertuples():
    n=r.names['primary'].strip()
    if r.addresses is None or not len(r.addresses) or r.addresses[0]['country']!='KR':continue
    if not any('가'<=c<='힣' for c in n) or len(n)>24:continue
    pl.append((n,r.p.x,r.p.y,KEEP[r.basic_category],r.confidence))
k=loc([p[1] for p in pl],[p[2] for p in pl]);seen={};out=[]
for p,c in sorted(zip(pl,k),key=lambda z:(z[0][3],-z[0][4])):
    if c<0:continue
    key=(p[0].replace(' ',''),c)
    if key in seen:continue
    seen[key]=1;out.append([p[0],round(p[1],4),round(p[2],4),int(c),p[3]])
ldump(out,out_path('places.json'))
print('places',len(out))
