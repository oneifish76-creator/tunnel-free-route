"""12단계: 11단계 결과 넷을 합쳐 roads.json 의 anc 에 넣는다."""
from common import *
import pickle,json,base64
W=pickle.load(open('W.pkl','rb'));A={}
for k in range(4):A|=pickle.load(open(f'anc{k}.pkl','rb'))
b=bytearray()
def u(v):
    while v>127:b.append(v&127|128);v>>=7
    b.append(v)
z=lambda v:u(v<<1 if v>=0 else (-v<<1)-1)
q=lambda p:(round(p[0]*1e5),round(p[1]*1e5));p=0;n=0
for e in sorted(A):
    f,x,y,c,o,h=A[e]
    if c<20:continue
    w=W[e]
    if not(w[4][0] and w[4][1]):x+=h[1]*3/.8/111320;y-=h[0]*3/111320   # 일방통행은 진행 방향 오른쪽으로 3m
    a=q(w[6][0]);t=q((x,y));u(e-p);p=e;b.append(int(c));b.append(round(f*127));z(t[0]-a[0]);z(t[1]-a[1]);n+=1
P=out_path('roads.json');d=jload(P);d['anc']=base64.b64encode(bytes(b)).decode()
print('안전한 지점',n,'roads.json',jdump(d,P))
