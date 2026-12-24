"""회전 금지를 roads.json 의 turn 에 넣는다. 원자료의 도로 조각 번호를, 합쳐서 줄인 우리 도로 번호로 바꾼다."""
from common import *
import pickle,math,base64,numpy as np,shapely,collections as C,pyarrow.parquet as pq
from scipy.spatial import cKDTree
T=pq.read_table('turn.parquet').to_pandas()
S=pq.read_table('seg.parquet',columns=['id','geometry','connectors']).to_pandas().set_index('id')
W=pickle.load(open('W.pkl','rb'));P=out_path('roads.json');R=jload(P);assert len(W)==R['ne'],'W.pkl 과 roads.json 이 다른 판이다. pack 부터 다시'
M=lambda p:np.asarray(p)*[math.cos(math.radians(36.5))*111320,111320]      # 도 → m
b=base64.b64decode(R['edges']);i=0
def u():
    global i;v=0;k=1
    while 1:
        c=b[i];i+=1;v+=(c&127)*k;k*=128
        if c<128:return v
def z():v=u();return -(v+1)//2 if v%2 else v//2
s=0;ED=[];A=C.defaultdict(list);co={}
for n,w in enumerate(W):
    s+=u();v=s+z();f=u();u();u();u();u();ED.append((s,v,f));assert w[0]==s
    co[s]=w[6][0];co[v]=w[6][-1];A[s].append((n,1));A[v].append((n,-1))
ks=list(co);KD=cKDTree(M([co[k] for k in ks]));geo={};seg={}
cum=lambda xy:np.r_[0,np.cumsum(np.hypot(*np.diff(xy,axis=0).T))]
def at(xy,d):
    s=cum(xy);d=min(d,s[-1]);return np.array([np.interp(d,s,xy[:,0]),np.interp(d,s,xy[:,1])])
def wm(n):
    if n not in geo:geo[n]=M(W[n][6])
    return geo[n]
def G(k):
    if k not in seg:seg[k]=M(shapely.get_coordinates(shapely.from_wkb(S.at[k,'geometry']))),{x['connector_id']:x['at'] for x in S.at[k,'connectors']}
    return seg[k]
def piece(k,a,fwd):
    """연결점에서 한쪽으로 뻗는 도로 모양"""
    xy=G(k)[0];s=cum(xy);t=a*s[-1];r=np.vstack([at(xy,t),xy[s>t+.01] if fwd else xy[s<t-.01][::-1]]);return r if len(r)>1 else None
def edge(nd,xy):
    """교차점 nd 에서 xy 와 같은 쪽으로 뻗는 우리 도로"""
    q=[]
    for n,d in A[nd]:
        g=wm(n) if d>0 else wm(n)[::-1];L=min(12,cum(xy)[-1],cum(g)[-1]);q.append((np.hypot(*(at(xy,L)-at(g,L))),n,d))
    q=min(q);return q if q[0]<1.5 else None
st=C.Counter();out=set()
for r in T.itertuples():
    for x in r.prohibited_transitions:
        w=x['when'] or {};q=x['sequence'];md=w.get('mode')
        if any(w.get(k) is not None for k in('during','vehicle','using','recognized')):st['시간·차종 조건(뺌)']+=1;continue
        if md is not None and not set(md)&{'car','motor_vehicle','vehicle'}:st['승용차 아님']+=1;continue
        if len(q)!=1:st['여러 도로를 거침(뺌)']+=1;continue
        c,to=q[0]['connector_id'],q[0]['segment_id']
        if r.id not in S.index or to not in S.index:st['골목길']+=1;continue
        if r.id==to:st['유턴']+=1;continue
        if c not in G(r.id)[1] or c not in G(to)[1]:st['못 맞춤']+=1;continue
        a=piece(r.id,G(r.id)[1][c],w.get('heading')=='backward');o=piece(to,G(to)[1][c],x['final_heading']=='forward')
        if a is None or o is None:st['못 맞춤']+=1;continue
        d,k=KD.query(a[0])
        if d>1.5:st['갈림길 아님']+=1;continue
        e,g=edge(ks[k],a),edge(ks[k],o)
        if not e or not g:st['못 맞춤']+=1;continue
        inn=e[1]*2+(e[2]>0);ou=g[1]*2+(g[2]<0);ok=lambda a:ED[a>>1][2]&(32 if a&1 else 16)
        if not ok(inn) or not ok(ou):st['일방통행으로 이미 막힘']+=1;continue
        if inn>>1==ou>>1:st['유턴']+=1;continue
        st['적용']+=1;out.add((int(inn),int(ou)))
B=Buf();p=0
for a,c in sorted(out):B.u(a-p);B.z(c-a);p=a
R['turn']=B.out();print(dict(st));print('회전 금지',len(out),'roads.json',jdump(R,P));assert len(out)>4000,'회전 금지가 너무 적다. 원자료 형식이 바뀌었는지 확인할 것'
