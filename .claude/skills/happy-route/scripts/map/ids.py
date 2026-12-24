"""2단계: 터널 번호를 지금 공개된 roads.json 의 번호에 맞춘다.
사용자 브라우저에는 '지나도 됨/꼭 피함' 터널이 번호로 저장돼 있다. 번호가 밀리면 엉뚱한 긴 터널이
'지나도 됨'이 되므로, 같은 터널은 옛 번호를 그대로 쓰고 새 터널은 뒤에 붙인다.
사라진 터널은 자리만 남긴다(어떤 도로도 가리키지 않으므로 경로에는 영향이 없다)."""
import pickle,sys,numpy as np
from common import *
from scipy.spatial import cKDTree
E,n,TN=pickle.load(open('raw.pkl','rb'));old=jload(os.path.join(REPO,'roads.json'))['tun']
xy=lambda a:np.array([[round(t[2],4)*88000,round(t[3],4)*111320] for t in a]);N=cKDTree(xy(TN));P=[]   # 공개 파일도 소수 넷째 자리
clash=lambda a,b:bool(re.search('터널|지하',a or '') and re.search('터널|지하',b or '') and a.replace(' ','')!=b.replace(' ',''))   # 둘 다 제 이름이 있는데 다르다
for i,o in enumerate(old):
    r=max(60,min(o[1]*.35,1500))
    for j in N.query_ball_point(xy([o])[0],r):
        t=TN[j];dl=abs(t[1]-o[1])
        if dl>max(40,o[1]*.12):continue
        d=float(np.hypot(*(xy([o])[0]-xy([t])[0])));P.append((round(d+dl*2+30*clash(t[0],o[0]),1),abs(i-j),i,j))
P.sort();o2n={};used=set()
for c,_,i,j in P:
    if i in o2n or j in used:continue
    o2n[i]=j;used.add(j)
new=[None]*len(old);mp={}
for i,o in enumerate(old):
    if i in o2n:new[i]=TN[o2n[i]];mp[o2n[i]+1]=i+1
    else:new[i]=[o[0],o[1],o[2],o[3],False]
for j,t in enumerate(TN):
    if j not in used:new.append(t);mp[j+1]=len(new)
for e in E:
    if e[4] and not isinstance(e[4],bool):e[4]=mp[e[4]]
pickle.dump((E,n,new),open('raw.pkl','wb'))
lost=[i for i in range(len(old)) if i not in o2n]
print('옛 터널',len(old),'이어진 것',len(o2n),'사라짐',len(lost),'새로 생김',len(TN)-len(used),'번호 바뀜 없음' if all(a==b for a,b in mp.items()) else '번호를 다시 맞춤')
print('사라진 1km 이상 (이름·길이가 크게 바뀌었을 수 있으니 확인):',[old[i][:4] for i in lost if old[i][1]>=1000])
print('새 1km 이상:',[t[:4] for j,t in enumerate(TN) if j not in used and t[1]>=1000])
