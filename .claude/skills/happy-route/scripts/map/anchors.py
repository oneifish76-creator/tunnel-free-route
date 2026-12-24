"""11단계: 도로마다 다른 모든 길에서 가장 먼 지점을 찾는다.  anchors.py 0~3 (동서 4구역)
경유지를 옆 진입로·나란한 길과 가까운 곳에 두면 내비가 큰길을 나갔다가 다시 타므로 꼭 필요하다."""
from common import *
import pickle,numpy as np,shapely,sys,math,pyarrow.parquet as pq
from shapely import STRtree
k=int(sys.argv[1]);X=[125,126.95,127.45,128.5,132];KX=.8;M=111320
W=pickle.load(open('W.pkl','rb'));sc=lambda p:p*[KX*M,M]
x0=np.array([w[6][0,0] for w in W]);lo,hi=X[k],X[k+1]
near=np.where((x0>=lo-.08)&(x0<hi+.08))[0];own=[i for i in near if lo<=x0[i]<hi and not W[i][3] and W[i][5]>=120]
t=pq.read_table('seg.parquet',columns=['geometry','subclass','access_restrictions']);mg=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False));b=shapely.bounds(mg);ii=np.where((b[:,2]>=lo-.08)&(b[:,0]<hi+.08))[0]
mj=shapely.transform(mg[ii],lambda p:p*[KX*M,M]);t=t.take(ii);lk=np.array([x=='link' for x in t['subclass'].to_pylist()])
one=np.array([any(a['access_type']=='denied' and (a['when'] or {}).get('heading')=='backward' for a in r or []) for r in t['access_restrictions'].to_pylist()])
g=[]
for j in range(4):
    t=pq.read_table(f'mn{j}.parquet',columns=['geometry'])['geometry'].to_numpy(zero_copy_only=False);a=shapely.from_wkb(t);b=shapely.bounds(a);g.append(a[(b[:,2]>=lo-.08)&(b[:,0]<hi+.08)])
mn=np.concatenate(g);mn=shapely.transform(mn,lambda p:p*[KX*M,M]);print(k,'간선',len(own),'작은 길',len(mn),flush=True)
P=[];E=[];F=[];H=[]
for i in own:
    c=sc(W[i][6]);s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))];T=s[-1]
    if T<=0:continue
    n=max(3,min(24,int(T/40)));f=np.linspace(0,1,n+2)[1:-1];f=f[(f*T>40)&((1-f)*T>40)]
    if not len(f):continue
    q=f*T;p=np.c_[np.interp(q,s,c[:,0]),np.interp(q,s,c[:,1])];r=np.c_[np.interp(q+4,s,c[:,0]),np.interp(q+4,s,c[:,1])]-np.c_[np.interp(q-4,s,c[:,0]),np.interp(q-4,s,c[:,1])]
    P.append(p);E+=[i]*len(f);F.append(f);H.append(r/np.maximum(np.hypot(*r.T),1e-6)[:,None])
P=np.vstack(P);E=np.array(E);F=np.concatenate(F);H=np.vstack(H);pt=shapely.points(P);R=60
con=np.full(len(P),float(R));opp=np.full(len(P),float(R))
a,b=STRtree(mn).query(pt,'dwithin',R);np.minimum.at(con,a,shapely.distance(pt[a],mn[b]))
a,b=STRtree(mj).query(pt,'dwithin',R);ds_=shapely.distance(pt[a],mj[b]);m=ds_>.7;a,b,ds_=a[m],b[m],ds_[m]
# 반대편 차로: 둘 다 일방통행이고 방향이 거꾸로
z=shapely.line_locate_point(mj[b],pt[a]);u=shapely.get_coordinates(shapely.line_interpolate_point(mj[b],z+4))-shapely.get_coordinates(shapely.line_interpolate_point(mj[b],np.maximum(z-4,0)));u/=np.maximum(np.hypot(*u.T),1e-6)[:,None]
eo=np.array([not(W[i][4][0] and W[i][4][1]) for i in E])
op=one[b]&~lk[b]&eo[a]&((u*H[a]).sum(1)<-.9)
np.minimum.at(con,a[~op],ds_[~op]);np.minimum.at(opp,a[op],ds_[op])
val=con+.35*np.minimum(opp,30)-8*np.abs(F-.5);out={}
o=np.lexsort((-val,E));
for i in o:
    e=E[i]
    if e in out:continue
    out[e]=(float(F[i]),P[i,0]/KX/M,P[i,1]/M,float(con[i]),float(opp[i]),H[i].tolist())
pickle.dump(out,open(f'anc{k}.pkl','wb'));c=np.array([v[3] for v in out.values()]);print(k,len(out),'25m이상',(c>=25).sum(),'35m이상',(c>=35).sum())
